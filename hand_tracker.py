import cv2
import numpy as np
import config
import os
import urllib.request

# Direct absolute imports to completely sidestep package attribute layout bugs
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

class HandTracker:
    def __init__(self):
        self.tip_ids = [4, 8, 12, 16, 20]
        self.hand_label = "Left"
        self.landmarker = None
        self.mediapipe_available = False
        
        # Define model file path
        self.model_path = "hand_landmarker.task"
        
        # Auto-download the hand landmarker model if missing
        if not os.path.exists(self.model_path):
            print("Downloading hand_landmarker.task model file...")
            try:
                url = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
                urllib.request.urlretrieve(url, self.model_path)
                print("Download completed successfully.")
            except Exception as e:
                print(f"Error downloading hand_landmarker.task: {e}")
                return

        try:
            options = mp_vision.HandLandmarkerOptions(
                base_options=mp_python.BaseOptions(model_asset_path=self.model_path),
                running_mode=mp_vision.RunningMode.IMAGE,
                num_hands=1,
            )
            self.landmarker = mp_vision.HandLandmarker.create_from_options(options)
            self.mediapipe_available = True
        except Exception as e:
            print(f"Warning: MediaPipe hand landmarker could not be initialized ({e}). Hand tracking will be disabled.")

    def _enhance_frame(self, frame):
        """Enhances the brightness and contrast using CLAHE to improve detection in low light/backlit scenes."""
        # Convert BGR to LAB color space
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        
        # Apply Contrast Limited Adaptive Histogram Equalization (CLAHE) on L (Lightness) channel
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l_eq = clahe.apply(l)
        
        # Merge back and convert to RGB (MediaPipe expects RGB)
        lab_eq = cv2.merge((l_eq, a, b))
        rgb_enhanced = cv2.cvtColor(lab_eq, cv2.COLOR_LAB2RGB)
        return rgb_enhanced

    def find_hands(self, frame):
        """Processes the frame using MediaPipe and returns detection results."""
        if not self.mediapipe_available or self.landmarker is None:
            return None
            
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp_vision.Image(image_format=mp_vision.ImageFormat.SRGB, data=np.asarray(rgb_frame))
        return self.landmarker.detect(image)

    def get_landmarks(self, frame, results):
        """Extracts landmark coordinates and updates hand label classification."""
        lm_list = []
        self.hand_label = "Left"

        if not results or not getattr(results, "hand_landmarks", None):
            return lm_list

        h, w, _ = frame.shape
        for idx, hand_lms in enumerate(results.hand_landmarks):
            # Try automatic drawing first, fallback to manual if it fails
            try:
                mp_vision.drawing_utils.draw_landmarks(
                    frame,
                    hand_lms,
                    mp_vision.HandLandmarksConnections.HAND_CONNECTIONS
                )
            except Exception as e:
                for lm in hand_lms:
                    cx, cy = int(lm.x * w), int(lm.y * h)
                    cv2.circle(frame, (cx, cy), 5, (0, 255, 0), cv2.FILLED)
            
            # Populate landmark coordinates (id, cx, cy)
            for id, lm in enumerate(hand_lms):
                cx, cy = int(lm.x * w), int(lm.y * h)
                lm_list.append([id, cx, cy])

            if results.handedness and idx < len(results.handedness):
                self.hand_label = results.handedness[idx][0].category_name

        return lm_list

    def fingers_up(self, lm_list):
        """Determines which fingers are raised (1) or folded (0)."""
        fingers = []
        if len(lm_list) == 0:
            return [0, 0, 0, 0, 0]

        # Evaluate Thumb
        # "Left" hand label in MediaPipe (physical Right hand due to mirrored camera frame)
        # points the thumb to the right (x increases).
        # "Right" hand label in MediaPipe (physical Left hand) points the thumb to the left (x decreases).
        if self.hand_label == "Left":
            if lm_list[self.tip_ids[0]][1] > lm_list[self.tip_ids[0] - 1][1]:
                fingers.append(1)
            else:
                fingers.append(0)
        else:
            if lm_list[self.tip_ids[0]][1] < lm_list[self.tip_ids[0] - 1][1]:
                fingers.append(1)
            else:
                fingers.append(0)

        # Evaluate remaining 4 fingers (Index, Middle, Ring, Pinky)
        for id in range(1, 5):
            if lm_list[self.tip_ids[id]][2] < lm_list[self.tip_ids[id] - 2][2]:
                fingers.append(1)
            else:
                fingers.append(0)

        return fingers