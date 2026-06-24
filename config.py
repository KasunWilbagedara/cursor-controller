import pyautogui

# ==========================================
# 📺 DISPLAY & HARDWARE RESOLUTIONS
# ==========================================
try:
    # Dynamically reads your actual monitor screen limits (e.g., 1920x1080)
    SCREEN_W, SCREEN_H = pyautogui.size()
except Exception:
    # Fallback to standard 1080p if resolution query fails
    SCREEN_W, SCREEN_H = 1920, 1080

# The capture resolution dimensions for your webcam feed (will be updated dynamically)
CAM_W, CAM_H = 640, 480

# Active area margin (in pixels) for more comfortable reach
# Defines a bounding box in the camera feed that maps to the full monitor screen.
# This prevents you from having to stretch your arm to the absolute edges of the camera view.
MARGIN_X = 80
MARGIN_Y = 60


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
# Reduced slightly from 0.5 to 0.4 to improve detection under backlighting/low light
CONFIDENCE = 0.4

# Euclidean pixel distance thresholds to activate a "pinch/click" action
CLICK_THRESHOLD = 35
RIGHT_CLICK_THRESHOLD = 40

# Temporal Debounce Buffer (Prevents click spamming across video frames)
DEBOUNCE_FRAMES = 3