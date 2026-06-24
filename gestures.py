import math
import config

class GestureRecognizer:
    def __init__(self):
        # Frame countdown buffers to stabilize actions and prevent click spamming
        self.left_click_buffer = 0
        self.right_click_buffer = 0

    def calculate_distance(self, p1, p2):
        """Calculates the straight-line physical distance between two joints."""
        # Euclidean formula: sqrt((x2 - x1)^2 + (y2 - y1)^2)
        return math.hypot(p2[1] - p1[1], p2[2] - p1[2])

    def process_gestures(self, lm_list, fingers, mouse):
        if len(lm_list) == 0:
            return "No Hand Detected"

        # Count down our safety frames so clicks don't register repeatedly
        if self.left_click_buffer > 0: self.left_click_buffer -= 1
        if self.right_click_buffer > 0: self.right_click_buffer -= 1

        # Extract the coordinate positions of the primary tips we need
        thumb_tip  = lm_list[4]
        index_tip  = lm_list[8]
        middle_tip = lm_list[12]
        ring_tip   = lm_list[16]

        # -------------------------------------------------------------
        # ACTIONS MATRIX MAP
        # -------------------------------------------------------------

        # GESTURE 1: CURSOR MOVEMENT (Only Index Finger Is Raised)
        if fingers == [0, 1, 0, 0, 0]:
            mouse.stop_drag()
            mouse.move_cursor(index_tip[1], index_tip[2])
            return "Moving Cursor"

        # GESTURE 2: LEFT CLICK (Index + Middle Up + Pinched Close)
        elif fingers == [0, 1, 1, 0, 0]:
            mouse.stop_drag()
            mouse.move_cursor(index_tip[1], index_tip[2])
            
            pinch_dist = self.calculate_distance(index_tip, middle_tip)
            if pinch_dist < config.CLICK_THRESHOLD:
                if self.left_click_buffer == 0:
                    mouse.click("left")
                    self.left_click_buffer = config.DEBOUNCE_FRAMES
                    return "Left Click Triggered"
                else:
                    return "Left Click Debouncing"
            return "Left Click Hover"

        # GESTURE 3: RIGHT CLICK (Thumb + Index + Middle Up + Pinched Close)
        elif fingers == [1, 1, 1, 0, 0]:
            mouse.stop_drag()
            mouse.move_cursor(index_tip[1], index_tip[2])
            
            pinch_dist = self.calculate_distance(thumb_tip, middle_tip)
            if pinch_dist < config.RIGHT_CLICK_THRESHOLD:
                if self.right_click_buffer == 0:
                    mouse.click("right")
                    self.right_click_buffer = config.DEBOUNCE_FRAMES
                    return "Right Click Triggered"
                else:
                    return "Right Click Debouncing"
            return "Right Click Hover"

        # GESTURE 4: DRAG & DROP ACTION (Fist Mode - All Folded)
        elif fingers == [0, 0, 0, 0, 0]:
            mouse.move_cursor(lm_list[0][1], lm_list[0][2])
            mouse.start_drag()
            return "Dragging Items"

        # GESTURE 5: VARIABLE PAGE SCROLLING (Index + Middle + Ring Raised)
        elif fingers == [0, 1, 1, 1, 0]:
            mouse.stop_drag()
            
            # Read middle finger tip position relative to camera center height
            # Higher up on the screen means lower Y values
            upper_scroll_boundary = config.CAM_H / 2 - 40
            lower_scroll_boundary = config.CAM_H / 2 + 40

            if middle_tip[2] < upper_scroll_boundary:
                mouse.scroll("up")
                return "Scrolling Up"
            elif middle_tip[2] > lower_scroll_boundary:
                mouse.scroll("down")
                return "Scrolling Down"
            return "Scroll Standby"

        # FALLBACK / DEFAULT STATE: Release drag safely and return idle status
        mouse.stop_drag()
        return "Idle State"