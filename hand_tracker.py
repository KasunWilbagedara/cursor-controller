import cv2
import numpy as np
import os
import urllib.request
import config

import mediapipe                                    # top-level: mediapipe.Image lives here
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

# ── Hand skeleton connections drawn with OpenCV ──────────────────────
_CONNECTIONS = [
    (0,1),(1,2),(2,3),(3,4),
    (0,5),(5,6),(6,7),(7,8),
    (5,9),(9,10),(10,11),(11,12),
    (9,13),(13,14),(14,15),(15,16),
    (13,17),(17,18),(18,19),(19,20),
    (0,17),
]
_LINE_COLOR = (0, 200, 200)
_DOT_COLOR  = (0, 255, 100)
_TIP_COLOR  = (0, 100, 255)
_TIP_IDS    = {4, 8, 12, 16, 20}


class HandTracker:
    def __init__(self):
        self.tip_ids             = [4, 8, 12, 16, 20]
        self.hand_label          = "Left"
        self.landmarker          = None
        self.mediapipe_available = False

        model_path = "hand_landmarker.task"

        if not os.path.exists(model_path):
            print("Downloading hand_landmarker.task …")
            try:
                urllib.request.urlretrieve(
                    "https://storage.googleapis.com/mediapipe-models/"
                    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
                    model_path,
                )
                print("Download complete.")
            except Exception as e:
                print(f"Download failed: {e}")
                return

        try:
            opts = mp_vision.HandLandmarkerOptions(
                base_options=mp_python.BaseOptions(model_asset_path=model_path),
                running_mode=mp_vision.RunningMode.IMAGE,
                num_hands=1,
                min_hand_detection_confidence=0.2,
                min_hand_presence_confidence=0.2,
                min_tracking_confidence=0.2,
            )
            self.landmarker = mp_vision.HandLandmarker.create_from_options(opts)
            self.mediapipe_available = True
            print("HandLandmarker ready.")
        except Exception as e:
            print(f"HandLandmarker init failed: {e}")

    # ──────────────────────────────────────────────────────────────────
    def find_hands(self, frame: np.ndarray):
        """Run MediaPipe on a BGR frame. Returns HandLandmarkerResult or None."""
        if not self.mediapipe_available or self.landmarker is None:
            return None

        # Convert BGR → RGB and make contiguous uint8
        rgb = np.ascontiguousarray(
            cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), dtype=np.uint8
        )

        # *** FIX: mediapipe.Image lives at the TOP-LEVEL mediapipe module ***
        mp_img = mediapipe.Image(
            image_format=mediapipe.ImageFormat.SRGB,
            data=rgb
        )
        return self.landmarker.detect(mp_img)

    # ──────────────────────────────────────────────────────────────────
    def get_landmarks(self, frame: np.ndarray, results) -> list:
        """
        Extract pixel coords, draw skeleton on frame, return
        lm_list = [[id, cx, cy], …] for the first detected hand.
        """
        lm_list = []
        self.hand_label = "Left"

        if results is None:
            return lm_list
        if not getattr(results, "hand_landmarks", None):
            return lm_list

        h, w = frame.shape[:2]

        for idx, hand_lms in enumerate(results.hand_landmarks):
            pts = {}
            for i, lm in enumerate(hand_lms):
                cx = int(lm.x * w)
                cy = int(lm.y * h)
                pts[i] = (cx, cy)
                lm_list.append([i, cx, cy])

            # Draw skeleton lines
            for (a, b) in _CONNECTIONS:
                if a in pts and b in pts:
                    cv2.line(frame, pts[a], pts[b], _LINE_COLOR, 2, cv2.LINE_AA)

            # Draw landmark dots
            for i, (cx, cy) in pts.items():
                color  = _TIP_COLOR if i in _TIP_IDS else _DOT_COLOR
                radius = 7 if i in _TIP_IDS else 4
                cv2.circle(frame, (cx, cy), radius, color, cv2.FILLED)
                cv2.circle(frame, (cx, cy), radius, (255, 255, 255), 1)

            # Handedness
            if results.handedness and idx < len(results.handedness):
                self.hand_label = results.handedness[idx][0].category_name

            break  # only first hand

        return lm_list

    # ──────────────────────────────────────────────────────────────────
    def fingers_up(self, lm_list: list) -> list:
        """Return [Thumb, Index, Middle, Ring, Pinky] 1=up 0=folded."""
        if len(lm_list) < 21:
            return [0, 0, 0, 0, 0]

        fingers = []

        # Thumb (x-axis comparison depends on handedness)
        t_tip  = lm_list[4][1]
        t_prev = lm_list[3][1]
        if self.hand_label == "Left":
            fingers.append(1 if t_tip > t_prev else 0)
        else:
            fingers.append(1 if t_tip < t_prev else 0)

        # 4 fingers (y-axis: tip above second-knuckle = raised)
        for i in range(1, 5):
            tip_id = self.tip_ids[i]
            fingers.append(1 if lm_list[tip_id][2] < lm_list[tip_id - 2][2] else 0)

        return fingers