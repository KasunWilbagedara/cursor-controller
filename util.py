import numpy as np

def get_angle(a, b, c):
    """Calculates the angle abc in degrees."""
    # Using np.arctan2 to properly calculate the relative angle
    radians = np.arctan2(c[1] - b[1], c[0] - b[0]) - np.arctan2(a[1] - b[1], a[0] - b[0])
    angle = np.abs(np.degrees(radians))
    if angle > 180.0:
        angle = 360.0 - angle
    return angle

def get_distance(landmark_list):
    """Calculates the distance between the first two landmarks in a list."""
    if len(landmark_list) >= 2:
        (x1, y1), (x2, y2) = landmark_list[0], landmark_list[1]
        dist = np.hypot(x2 - x1, y2 - y1)
        # Interpolate the distance value (e.g. from 0-1 range to 0-1000 range)
        return np.interp(dist, [0, 1], [0, 1000])
    return 0.0