import pyautogui
import math
import config

# Disable PyAutoGUI fail-safe corner crash protocol to prevent sudden script crashes
pyautogui.FAILSAFE = False

# Set PyAutoGUI delay to 0 for instantaneous response times (essential for fluid mouse movement)
pyautogui.PAUSE = 0

class MouseController:
    def __init__(self):
        # Tracking history variables required for mathematical smoothing (Lerp)
        self.prev_x, self.prev_y = 0, 0
        self.curr_x, self.curr_y = 0, 0
        
        # Operational state flag
        self.is_dragging = False

    def move_cursor(self, cx, cy):
        """
        Translates camera frame pixels to monitor screen coordinates 
        using a Lerp formula and dynamic velocity acceleration curves.
        """
        # 1. Map the webcam coordinates proportionally to your monitor size with comfortable margins.
        # Clamp camera coordinates to the active zone margin first
        clamped_x = max(config.MARGIN_X, min(config.CAM_W - config.MARGIN_X, cx))
        clamped_y = max(config.MARGIN_Y, min(config.CAM_H - config.MARGIN_Y, cy))
        
        # Linearly map the active zone to the full screen resolution
        active_w = config.CAM_W - (2 * config.MARGIN_X)
        active_h = config.CAM_H - (2 * config.MARGIN_Y)
        
        screen_x = ((clamped_x - config.MARGIN_X) / active_w) * config.SCREEN_W
        screen_y = ((clamped_y - config.MARGIN_Y) / active_h) * config.SCREEN_H

        # 2. Calculate the physical distance moved since the last frame (Velocity)
        velocity = math.hypot(screen_x - self.prev_x, screen_y - self.prev_y)
        
        # 3. Determine if the hand is moving fast enough to trigger acceleration boost
        if velocity > 15:  # Movement threshold in pixels
            travel_multiplier = config.ACCELERATION_MULTIPLIER
        else:
            travel_multiplier = 1.0  # Precision targeting mode

        # 4. Apply Linear Interpolation to the STEP DELTA (screen_x - prev_x) with velocity scaling
        # (This avoids the rubber-banding / overshooting bug in absolute scaling)
        self.curr_x = self.prev_x + ((screen_x - self.prev_x) * travel_multiplier) / config.SMOOTHING
        self.curr_y = self.prev_y + ((screen_y - self.prev_y) * travel_multiplier) / config.SMOOTHING

        # 5. Constrain coordinates safely inside physical hardware display boundaries
        self.curr_x = max(0, min(config.SCREEN_W - 1, self.curr_x))
        self.curr_y = max(0, min(config.SCREEN_H - 1, self.curr_y))

        # 6. Command the OS hardware cursor to move
        pyautogui.moveTo(int(self.curr_x), int(self.curr_y))

        # 7. Update history for the next frame processing loop
        self.prev_x, self.prev_y = self.curr_x, self.curr_y

    def click(self, button_type="left"):
        pyautogui.click(button=button_type)

    def start_drag(self):
        if not self.is_dragging:
            pyautogui.mouseDown()
            self.is_dragging = True

    def stop_drag(self):
        if self.is_dragging:
            pyautogui.mouseUp()
            self.is_dragging = False

    def scroll(self, direction):
        if direction == "up":
            pyautogui.scroll(120)
        elif direction == "down":
            pyautogui.scroll(-120)