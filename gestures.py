import math
import config

class GestureRecognizer:
    def __init__(self):
        # Frame counters to act as click safety buffers (debouncing)
        self.left_click_buffer = 0
        self.right_click_buffer = 0

    def calculate_distance(self, p1, p2):
        """Calculates the straight-line physical distance between two joints."""
        # Euclidean formula: sqrt((x2 - x1)^2 + (y2 - y1)^2)
        return math.hypot(p2[1] - p1[1], p2[2] - p1[2])

    def process_gestures(self, lm_list, fingers, mouse):
        if len(lm_list) == 0:
            return "No Hand Detected"

        # Count down our safety frames so clicks don't spam instantly
        if self.left_click_buffer > 0: self.left_click_buffer -= 1
        if self.right_click_buffer > 0: self.right_click_buffer -= 1

        # Extract the coordinate positions of the primary tips we need
        thumb_tip  = lm_list[4]
        index_tip  = lm_list[8]
        middle_tip = lm_list[12]

        # -------------------------------------------------------------
        # STATE 1: CURSOR MOVEMENT (Only Index Finger Is Raised)
        # -------------------------------------------------------------
        if fingers == [0, 1, 0, 0, 0]:
            mouse.stop_drag()
            # Send the index finger position to our physics engine
            mouse.move_cursor(index_tip[1], index_tip[2])
            return "Moving Cursor"

        # -------------------------------------------------------------
        # STATE 2: DRAG & DROP PREPARATION (Fist Mode - All Folded)
        # -------------------------------------------------------------
        elif fingers == [0, 0, 0, 0, 0]:
            # Use your palm center (wrist point 0) to control movement while dragging
            mouse.move_cursor(lm_list[0][1], lm_list[0][2])
            return "Fist Detected (Ready to Drag)"

        return "Idle State"