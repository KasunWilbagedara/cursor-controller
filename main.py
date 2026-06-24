import cv2
import sys
import config
from hand_tracker import HandTracker
from mouse_controller import MouseController
from gestures import GestureRecognizer

def main():
    # 1. Initialize Video Capture (0 defaults to your primary/built-in webcam)
    cap = cv2.VideoCapture(0)
    cap.set(3, config.CAM_W)
    cap.set(4, config.CAM_H)

    if not cap.isOpened():
        print("CRITICAL ERROR: Could not access the webcam device.")
        sys.exit()

    # 2. Instantiate our modular architectural layers
    tracker = HandTracker()
    mouse = MouseController()
    recognizer = GestureRecognizer()

    print("\n=======================================================")
    print("🚀 ADVANCED AI VIRTUAL MOUSE RUNNING INDEPENDENTLY")
    print("👉 Keep your hand visible to the camera feed window.")
    print("👉 To exit safely, focus the video window and press 'q'.")
    print("=======================================================\n")

    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            print("Warning: Dropped video frame detected.")
            continue

        # Mirror the frame horizontally so your movements feel natural on screen
        frame = cv2.flip(frame, 1)

        # 3. Process the frame through our MediaPipe ML layer
        results = tracker.find_hands(frame)
        lm_list = tracker.get_landmarks(frame, results)

        # 4. If hand coordinates exist, execute our gesture state matrix
        if lm_list:
            # Detect finger up/down patterns (e.g., [0, 1, 0, 0, 0])
            fingers = tracker.fingers_up(lm_list)
            
            # Map the finger patterns to real OS hardware mouse events
            current_action = recognizer.process_gestures(lm_list, fingers, mouse)

            # Display the real-time system state onto our visual HUD window
            cv2.putText(frame, f"System State: {current_action}", (15, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        else:
            # If the hand leaves the camera frame, automatically release any drags safely
            mouse.stop_drag()
            cv2.putText(frame, "System State: Searching for Hand...", (15, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

        # 5. Render the fully annotated frame matrix output to your display
        cv2.imshow("Advanced AI Virtual Mouse HUD", frame)

        # Safety Kill-Switch Protocol: Press 'q' while focusing the window to exit
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # Clean termination sequence to free up device resources safely
    mouse.stop_drag()
    cap.release()
    cv2.destroyAllWindows()
    print("\nSystem successfully and safely shut down.")

if __name__ == "__main__":
    main()