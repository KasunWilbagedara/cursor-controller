import pyautogui
import math
import config
from collections import deque

pyautogui.FAILSAFE = False
pyautogui.PAUSE    = 0

# ── Smoothing constants ────────────────────────────────────────────
_HISTORY  = 10    # weighted-average window (more = smoother, slight lag)
_MIN_MOVE = 1.5   # px – don't move OS cursor for sub-pixel jitter


class MouseController:
    def __init__(self):
        self._hx         = deque(maxlen=_HISTORY)
        self._hy         = deque(maxlen=_HISTORY)
        self.curr_x      = 0.0
        self.curr_y      = 0.0
        self.is_dragging = False

    # ── coordinate mapping ────────────────────────────────────────
    def _to_screen(self, cx: float, cy: float):
        cx = max(config.MARGIN_X, min(config.CAM_W - config.MARGIN_X, cx))
        cy = max(config.MARGIN_Y, min(config.CAM_H - config.MARGIN_Y, cy))
        aw = config.CAM_W - 2 * config.MARGIN_X
        ah = config.CAM_H - 2 * config.MARGIN_Y
        sx = ((cx - config.MARGIN_X) / aw) * config.SCREEN_W
        sy = ((cy - config.MARGIN_Y) / ah) * config.SCREEN_H
        return sx, sy

    # ── smoothed movement ─────────────────────────────────────────
    def move_cursor(self, cx: float, cy: float):
        """
        Two-stage smoothing pipeline:
          Stage 1 — Weighted moving average over _HISTORY frames.
                    Newest gets weight _HISTORY, oldest gets weight 1.
                    Kills per-frame landmark jitter from MediaPipe.
          Stage 2 — Exponential moving average (EMA) toward that target.
                    Controls lag vs responsiveness (tuned by SMOOTHING slider).
        History is NEVER cleared on gesture changes so there are no jumps.
        """
        sx, sy = self._to_screen(cx, cy)

        self._hx.append(sx)
        self._hy.append(sy)

        n       = len(self._hx)
        # Linear weights [1, 2, … n] — recent frames count more
        w_sum   = n * (n + 1) // 2
        target_x = sum((i + 1) * x for i, x in enumerate(self._hx)) / w_sum
        target_y = sum((i + 1) * y for i, y in enumerate(self._hy)) / w_sum

        # EMA alpha: SMOOTHING=5 → α≈0.20 | SMOOTHING=12 → α≈0.083
        alpha = 1.0 / max(1.0, config.SMOOTHING)

        # Mild acceleration for large movements only (cap at 2× to avoid jumps)
        dist = math.hypot(target_x - self.curr_x, target_y - self.curr_y)
        if dist > 30:
            alpha = min(alpha * min(config.ACCELERATION_MULTIPLIER, 2.0), 1.0)

        self.curr_x += (target_x - self.curr_x) * alpha
        self.curr_y += (target_y - self.curr_y) * alpha

        self.curr_x = max(0.0, min(float(config.SCREEN_W - 1), self.curr_x))
        self.curr_y = max(0.0, min(float(config.SCREEN_H  - 1), self.curr_y))

        # Sub-pixel dead-zone: skip moveTo if change is too tiny
        if dist >= _MIN_MOVE:
            pyautogui.moveTo(int(self.curr_x), int(self.curr_y))

    # ── actions ───────────────────────────────────────────────────
    def click(self, button: str = "left"):
        pyautogui.click(button=button)

    def start_drag(self):
        if not self.is_dragging:
            pyautogui.mouseDown()
            self.is_dragging = True

    def stop_drag(self):
        if self.is_dragging:
            pyautogui.mouseUp()
            self.is_dragging = False

    def scroll(self, amount: float):
        ticks = int(amount)
        if ticks != 0:
            pyautogui.scroll(ticks)