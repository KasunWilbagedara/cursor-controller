import cv2
import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtGui import QImage
import config
from mouse_controller import MouseController
from gestures import GestureRecognizer


class TrackingWorker(QThread):
    frame_processed = pyqtSignal(QImage)
    status_message  = pyqtSignal(str)
    error_occurred  = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.running    = False
        self.mouse      = MouseController()
        self.recognizer = GestureRecognizer()

    # ─────────────────────────────────────────────────────────────────
    def run(self):
        self.running = True

        # Heavy imports inside the thread – never on the GUI thread
        from hand_tracker import HandTracker

        self.status_message.emit("Loading AI model…")
        tracker = HandTracker()

        if not tracker.mediapipe_available:
            self.error_occurred.emit(
                "MediaPipe could not initialise.\n"
                "Make sure hand_landmarker.task is present."
            )
            self.running = False
            return

        # ── Open camera ──────────────────────────────────────────────
        self.status_message.emit("Opening camera…")
        cap = cv2.VideoCapture(config.CAM_INDEX, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(config.CAM_INDEX)
        if not cap.isOpened():
            self.error_occurred.emit(
                f"Cannot open webcam (index {config.CAM_INDEX}).\n"
                "Try changing the Webcam Device Index."
            )
            self.running = False
            return

        cap.set(cv2.CAP_PROP_FRAME_WIDTH,  640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        config.CAM_W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        config.CAM_H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        self.status_message.emit("✋ Show your hand to start!")

        last_status = ""
        frame_no    = 0
        fail_streak = 0

        # ── Main capture loop ────────────────────────────────────────
        while self.running:
            ok, frame = cap.read()

            if not ok or frame is None:
                fail_streak += 1
                if fail_streak == 30:
                    self.status_message.emit(
                        "No frames — try a different Webcam Device Index."
                    )
                self.msleep(33)
                continue
            fail_streak = 0
            frame_no   += 1

            # Mirror for natural feel
            frame = cv2.flip(frame, 1)

            # ── Gesture pipeline ─────────────────────────────────────
            status = "Searching for hand…"
            try:
                results = tracker.find_hands(frame)
                lm_list = tracker.get_landmarks(frame, results)  # draws on frame in-place

                if lm_list:
                    fingers = tracker.fingers_up(lm_list)
                    status  = self.recognizer.process_gestures(
                        lm_list, fingers, self.mouse
                    )
                else:
                    self.mouse.stop_drag()

            except Exception as exc:
                status = f"Error: {exc}"
                self.mouse.stop_drag()

            # Emit status only when it changes
            if status != last_status:
                self.status_message.emit(status)
                last_status = status

            # ── Send preview frame to GUI (every frame) ──────────────
            # Key fix: call .copy() so Qt owns the pixel buffer
            # and the numpy array can be safely GC-ed afterward.
            if config.SHOW_PREVIEW:
                try:
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    h, w, ch = rgb.shape
                    q_img = QImage(
                        rgb.data,           # raw buffer pointer
                        w, h,
                        ch * w,             # bytes per line
                        QImage.Format.Format_RGB888
                    ).copy()               # ← Qt makes its own copy instantly
                    self.frame_processed.emit(q_img)
                except Exception as exc:
                    print(f"[preview] {exc}")

        # ── Cleanup ──────────────────────────────────────────────────
        self.mouse.stop_drag()
        cap.release()
        self.status_message.emit("Tracking stopped.")

    # ─────────────────────────────────────────────────────────────────
    def stop(self):
        self.running = False
        self.wait(5000)
