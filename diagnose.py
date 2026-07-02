"""
Quick MediaPipe diagnostic script.
Run: .venv\Scripts\python diagnose.py
"""
import sys, os, cv2, numpy as np

print("=" * 60)
print("AirCursor Diagnostic Tool")
print("=" * 60)

# ---- 1. Camera test ----
print("\n[1] Opening camera 0...")
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
if not cap.isOpened():
    cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("  ERROR: Cannot open camera!")
    sys.exit(1)

print(f"  Camera OK  ({int(cap.get(3))}x{int(cap.get(4))})")
ok, frame = cap.read()
cap.release()

if not ok or frame is None:
    print("  ERROR: Could not read a frame!")
    sys.exit(1)

print(f"  Frame shape: {frame.shape}, dtype: {frame.dtype}")
cv2.imwrite("diag_frame.jpg", frame)
print("  Saved raw frame to diag_frame.jpg")

# ---- 2. Check model file ----
model_path = "hand_landmarker.task"
print(f"\n[2] Checking model file '{model_path}' ...")
if not os.path.exists(model_path):
    print("  ERROR: model file missing! Attempting download...")
    import urllib.request
    try:
        urllib.request.urlretrieve(
            "https://storage.googleapis.com/mediapipe-models/"
            "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
            model_path
        )
        print("  Download OK")
    except Exception as e:
        print(f"  Download FAILED: {e}")
        sys.exit(1)
else:
    size_mb = os.path.getsize(model_path) / (1024*1024)
    print(f"  Model found  ({size_mb:.1f} MB)")

# ---- 3. MediaPipe init ----
print("\n[3] Initialising MediaPipe HandLandmarker ...")
try:
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision as mp_vision
    opts = mp_vision.HandLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=model_path),
        running_mode=mp_vision.RunningMode.IMAGE,
        num_hands=1,
        min_hand_detection_confidence=0.1,
        min_hand_presence_confidence=0.1,
        min_tracking_confidence=0.1,
    )
    landmarker = mp_vision.HandLandmarker.create_from_options(opts)
    print("  Landmarker init OK")
except Exception as e:
    print(f"  ERROR: {e}")
    sys.exit(1)

# ---- 4. Run detection on saved frame ----
print("\n[4] Running detection on captured frame ...")
try:
    rgb = np.ascontiguousarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), dtype=np.uint8)
    mp_img = mp_vision.Image(image_format=mp_vision.ImageFormat.SRGB, data=rgb)
    result = landmarker.detect(mp_img)
    n = len(result.hand_landmarks)
    print(f"  Detected {n} hand(s)")
    if n > 0:
        print(f"  Handedness: {[h[0].category_name for h in result.handedness]}")
        lm0 = result.hand_landmarks[0]
        print(f"  Wrist position: x={lm0[0].x:.3f}, y={lm0[0].y:.3f}")
except Exception as e:
    print(f"  DETECTION ERROR: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ---- 5. Draw and save annotated image ----
print("\n[5] Drawing landmarks and saving annotated image ...")
h, w = frame.shape[:2]
annotated = frame.copy()
CONNECTIONS = [
    (0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),
    (5,9),(9,10),(10,11),(11,12),(9,13),(13,14),(14,15),(15,16),
    (13,17),(17,18),(18,19),(19,20),(0,17),
]
TIP_IDS = {4, 8, 12, 16, 20}
if result.hand_landmarks:
    lms = result.hand_landmarks[0]
    pts = {i: (int(lm.x*w), int(lm.y*h)) for i, lm in enumerate(lms)}
    for (a, b) in CONNECTIONS:
        if a in pts and b in pts:
            cv2.line(annotated, pts[a], pts[b], (0, 200, 200), 2)
    for i, (cx, cy) in pts.items():
        c = (0, 100, 255) if i in TIP_IDS else (0, 255, 100)
        cv2.circle(annotated, (cx, cy), 7 if i in TIP_IDS else 4, c, -1)
cv2.imwrite("diag_annotated.jpg", annotated)
print("  Saved annotated frame to diag_annotated.jpg")

print("\n" + "="*60)
print("Diagnostic complete. Check diag_frame.jpg and diag_annotated.jpg")
print("="*60)
