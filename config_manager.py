import json
import os
import config

CONFIG_FILE = "user_config.json"

DEFAULT_SETTINGS = {
    "cam_index": 0,
    "cam_w": 640,
    "cam_h": 480,
    "margin_x": 80,
    "margin_y": 60,
    "smoothing": 5.0,
    "acceleration_multiplier": 1.5,
    "confidence": 0.4,
    "click_threshold": 35.0,
    "right_click_threshold": 40.0,
    "debounce_frames": 3,
    "show_preview": True,
    "enable_tracking": True
}

def load_settings():
    """Loads settings from JSON file and updates config.py module variables in memory."""
    settings = DEFAULT_SETTINGS.copy()
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                loaded = json.load(f)
                settings.update(loaded)
        except Exception as e:
            print(f"Error loading config: {e}")

    # Apply loaded settings to config.py variables
    config.CAM_W = int(settings.get("cam_w", 640))
    config.CAM_H = int(settings.get("cam_h", 480))
    config.MARGIN_X = int(settings.get("margin_x", 80))
    config.MARGIN_Y = int(settings.get("margin_y", 60))
    config.SMOOTHING = float(settings.get("smoothing", 5.0))
    config.ACCELERATION_MULTIPLIER = float(settings.get("acceleration_multiplier", 1.5))
    config.CONFIDENCE = float(settings.get("confidence", 0.4))
    config.CLICK_THRESHOLD = float(settings.get("click_threshold", 35.0))
    config.RIGHT_CLICK_THRESHOLD = float(settings.get("right_click_threshold", 40.0))
    config.DEBOUNCE_FRAMES = int(settings.get("debounce_frames", 3))
    
    # Store settings that aren't in config.py but are useful for UI
    config.CAM_INDEX = int(settings.get("cam_index", 0))
    config.SHOW_PREVIEW = bool(settings.get("show_preview", True))
    config.ENABLE_TRACKING = bool(settings.get("enable_tracking", True))

    return settings

def save_settings(settings):
    """Saves settings to JSON file and applies them to config.py."""
    # Write to file
    try:
        with open(CONFIG_FILE, "w") as f:
            json.dump(settings, f, indent=4)
    except Exception as e:
        print(f"Error saving config: {e}")

    # Update in memory
    config.CAM_INDEX = int(settings.get("cam_index", 0))
    config.CAM_W = int(settings.get("cam_w", 640))
    config.CAM_H = int(settings.get("cam_h", 480))
    config.MARGIN_X = int(settings.get("margin_x", 80))
    config.MARGIN_Y = int(settings.get("margin_y", 60))
    config.SMOOTHING = float(settings.get("smoothing", 5.0))
    config.ACCELERATION_MULTIPLIER = float(settings.get("acceleration_multiplier", 1.5))
    config.CONFIDENCE = float(settings.get("confidence", 0.4))
    config.CLICK_THRESHOLD = float(settings.get("click_threshold", 35.0))
    config.RIGHT_CLICK_THRESHOLD = float(settings.get("right_click_threshold", 40.0))
    config.DEBOUNCE_FRAMES = int(settings.get("debounce_frames", 3))
    config.SHOW_PREVIEW = bool(settings.get("show_preview", True))
    config.ENABLE_TRACKING = bool(settings.get("enable_tracking", True))
