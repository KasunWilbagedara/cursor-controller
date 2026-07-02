import math
import config
from collections import deque, Counter


# ── Gesture stability constants ────────────────────────────────────
# Raw finger detections are noisy. We vote across the last N frames
# so 1-2 glitch frames NEVER change the active gesture.
_STAB_WINDOW = 6   # look at last 6 frames
_STAB_VOTES  = 4   # need at least 4 of 6 frames to agree to switch


class GestureRecognizer:

    def __init__(self):
        # Click debounce timers
        self.left_click_buffer  = 0
        self.right_click_buffer = 0

        # Gesture stability voting buffer
        self._raw_buf       = deque(maxlen=_STAB_WINDOW)
        self._active        = None   # last committed stable gesture

        # Scroll state
        self._scroll_y_buf  = deque(maxlen=6)
        self._scroll_acc    = 0.0

    # ── helpers ──────────────────────────────────────────────────────
    def _dist(self, p1, p2) -> float:
        return math.hypot(p2[1] - p1[1], p2[2] - p1[2])

    def _stable_gesture(self, raw: tuple) -> tuple:
        """
        Majority-vote gesture stability filter.

        Adds `raw` to the rolling window and returns the COMMITTED gesture
        (self._active). The committed gesture changes ONLY when a single
        gesture tuple appears in at least _STAB_VOTES of the last
        _STAB_WINDOW frames.

        Effect:
          • 1-2 glitch frames cannot change the active gesture.
          • A genuine new gesture takes ~4 frames (~130 ms) to commit.
          • Cursor never 'breaks' due to a single misread frame.
        """
        self._raw_buf.append(raw)
        counts = Counter(self._raw_buf)
        best, best_n = counts.most_common(1)[0]
        if best_n >= _STAB_VOTES:
            self._active = best
        # If no gesture has enough votes, keep self._active unchanged
        return self._active

    def _smooth_scroll_y(self, y: float) -> float:
        self._scroll_y_buf.append(y)
        return sum(self._scroll_y_buf) / len(self._scroll_y_buf)

    # ── main dispatcher ──────────────────────────────────────────────
    def process_gestures(self, lm_list: list, fingers: list, mouse) -> str:
        if not lm_list:
            return "No Hand"

        if self.left_click_buffer  > 0: self.left_click_buffer  -= 1
        if self.right_click_buffer > 0: self.right_click_buffer -= 1

        # Key landmarks
        wrist      = lm_list[0]
        thumb_tip  = lm_list[4]
        index_tip  = lm_list[8]
        middle_tip = lm_list[12]

        # ── Apply stability voting ──────────────────────────────────
        raw     = tuple(fingers)
        gesture = self._stable_gesture(raw)

        # If we don't have a stable gesture yet (first few frames) return early
        if gesture is None:
            return "Calibrating…"

        # Leave scroll state clean when leaving scroll mode
        if gesture != (1, 1, 1, 1, 1):
            self._scroll_y_buf.clear()
            self._scroll_acc = 0.0

        # ==============================================================
        # GESTURE MAP
        # NOTE: History is NEVER reset here — mouse.move_cursor() keeps
        #       its own rolling buffer that handles transitions smoothly.
        # ==============================================================

        # 1 ── MOVE CURSOR  ☝  [index only]
        if gesture == (0, 1, 0, 0, 0):
            mouse.stop_drag()
            mouse.move_cursor(index_tip[1], index_tip[2])
            return "Moving Cursor ☝"

        # 2 ── LEFT CLICK  ✌  [index + middle — pinch to click]
        elif gesture == (0, 1, 1, 0, 0):
            mouse.stop_drag()
            mouse.move_cursor(index_tip[1], index_tip[2])
            d = self._dist(index_tip, middle_tip)
            if d < config.CLICK_THRESHOLD:
                if self.left_click_buffer == 0:
                    mouse.click("left")
                    self.left_click_buffer = config.DEBOUNCE_FRAMES
                    return "Left Click ✓"
                return "Left Click Debouncing…"
            return "Left Click Ready ✌"

        # 3 ── RIGHT CLICK  🤘  [thumb + index + middle — thumb-mid pinch]
        elif gesture == (1, 1, 1, 0, 0):
            mouse.stop_drag()
            mouse.move_cursor(index_tip[1], index_tip[2])
            d = self._dist(thumb_tip, middle_tip)
            if d < config.RIGHT_CLICK_THRESHOLD:
                if self.right_click_buffer == 0:
                    mouse.click("right")
                    self.right_click_buffer = config.DEBOUNCE_FRAMES
                    return "Right Click ✓"
                return "Right Click Debouncing…"
            return "Right Click Ready 🤘"

        # 4 ── DRAG & DROP  ✊  [fist — all folded]
        elif gesture == (0, 0, 0, 0, 0):
            mouse.move_cursor(wrist[1], wrist[2])
            mouse.start_drag()
            return "Dragging ✊"

        # 5 ── SMOOTH SCROLL  🖐  [open palm — all 5 up]
        #
        #   Velocity-based on wrist Y movement:
        #     Hand moves UP   (Δy < 0)  →  content scrolls DOWN
        #     Hand moves DOWN (Δy > 0)  →  content scrolls UP
        elif gesture == (1, 1, 1, 1, 1):
            mouse.stop_drag()
            smooth_y = self._smooth_scroll_y(float(wrist[2]))

            if len(self._scroll_y_buf) >= 2:
                prev_y  = list(self._scroll_y_buf)[-2]
                delta_y = smooth_y - prev_y   # negative = hand moving up
                SENSITIVITY = 0.45
                self._scroll_acc += delta_y * SENSITIVITY

                if abs(self._scroll_acc) >= 1.0:
                    ticks = int(self._scroll_acc)
                    mouse.scroll(ticks)
                    self._scroll_acc -= ticks
                    return "⬆ Scroll Up" if ticks > 0 else "⬇ Scroll Down"

            return "Scroll Ready 🖐"

        # ── FALLBACK / IDLE ────────────────────────────────────────
        # Cursor intentionally stays in place — DO NOT call stop_drag here
        # unless we are certain we are not transitioning into drag mode.
        mouse.stop_drag()
        return "Idle"