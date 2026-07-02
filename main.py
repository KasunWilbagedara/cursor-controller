import cv2
import sys
import config
from hand_tracker import HandTracker
from mouse_controller import MouseController
from gestures import GestureRecognizer

def main():
    # Initialize Video Capture (0 defaults to primary webcam)
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("CRITICAL ERROR: Webcam device unavailable.")
        sys.exit()

    # Try setting the camera resolution
    cap.set(3, config.CAM_W)
    cap.set(4, config.CAM_H)

    # Read the actual camera resolution that was negotiated
    actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if actual_w > 0: config.CAM_W = actual_w
    if actual_h > 0: config.CAM_H = actual_h

    tracker = HandTracker()
    mouse = MouseController()
    recognizer = GestureRecognizer()

    print("\n=======================================================")
    print("🚀 ADVANCED AI VIRTUAL MOUSE PIPELINE ACTIVE")
    print("👉 Focus the video window and press 'q' or close the window to stop.")
    print(f"👉 Current Capture Resolution: {config.CAM_W}x{config.CAM_H}")
    print("=======================================================\n")

    hud_title = "Advanced AI Virtual Mouse HUD"

    while cap.isOpened():
        success, frame = cap.read()
        
        # SAFEGUARD 1: If frame drops or reads empty, skip processing safely and avoid CPU thrashing
        if not success or frame is None:
            print("Warning: Dropped video frame detected. Retrying...")
            cv2.waitKey(100)  # Sleep briefly to give the device time to recover
            continue

        try:
            # Mirror the frame horizontally for intuitive interaction
            frame = cv2.flip(frame, 1)
            
            # Process frame through MediaPipe ML layer
            results = tracker.find_hands(frame)
            
            # SAFEGUARD 2: Enforce strict existence check on ML pipeline data
            if results is None:
                mouse.stop_drag()
                # Even if results are None, we still want to show the video frame
                cv2.putText(frame, "System State: Processing error...", (15, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                cv2.imshow(hud_title, frame)
                continue
                
            lm_list = tracker.get_landmarks(frame, results)

            if lm_list and len(lm_list) > 0:
                fingers = tracker.fingers_up(lm_list)
                current_action = recognizer.process_gestures(lm_list, fingers, mouse)
                cv2.putText(frame, f"System State: {current_action}", (15, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            else:
                mouse.stop_drag()
                cv2.putText(frame, "System State: Searching for Hand...", (15, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

            # Render HUD display
            cv2.imshow(hud_title, frame)
            
        except Exception as e:
            # SAFEGUARD 3: Prevent unhandled runtime glitches from freezing the camera capture device
            print(f"Non-fatal pipeline frame anomaly bypassed: {e}")
            mouse.stop_drag()

        # Check if the user closed the window by clicking the 'X' button
        # cv2.getWindowProperty returns -1 if the window is closed/not visible
        try:
            if cv2.getWindowProperty(hud_title, cv2.WND_PROP_VISIBLE) < 1:
                print("HUD window closed by user.")
                break
        except Exception:
            # Under some environments or OpenCV builds, getWindowProperty might throw an error if window is closed
            print("HUD window closed by user.")
            break

        # Shutdown switch via keyboard 'q' hook
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # Clean termination sequence
    mouse.stop_drag()
    cap.release()
    cv2.destroyAllWindows()
    print("\nSystem closed out safely.")

if __name__ == "__main__":
    main()