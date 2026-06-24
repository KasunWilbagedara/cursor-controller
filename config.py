import pyautogui

# ==========================================
# 📺 DISPLAY & HARDWARE RESOLUTIONS
# ==========================================
# Dynamically reads your actual monitor screen limits (e.g., 1920x1080)
SCREEN_W, SCREEN_H = pyautogui.size()

# The capture resolution dimensions for your webcam feed
# 640x480 is the optimal aspect ratio for fast machine learning processing
CAM_W, CAM_H = 640, 480


# ==========================================
# 📐 PHYSICS, SMOOTHING & ACCELERATION
# ==========================================
# Linear Interpolation (Lerp) smoothing factor.
# Higher value = fluid movement & less jitter, but adds a tiny tracking delay.
# Lower value = raw, fast, snappy cursor responses.
SMOOTHING = 5

# Velocity acceleration threshold (for Day 4 precision scaling)
ACCELERATION_MULTIPLIER = 1.5


# ==========================================
# 🧠 AI & GESTURE SYSTEM THRESHOLDS
# ==========================================
# Minimum confidence required for MediaPipe to consider a hand tracked
CONFIDENCE = 0.7

# Euclidean pixel distance thresholds to activate a "pinch/click" action
CLICK_THRESHOLD = 35
RIGHT_CLICK_THRESHOLD = 40

# Temporal Debounce Buffer (Prevents click spamming across video frames)
DEBOUNCE_FRAMES = 3