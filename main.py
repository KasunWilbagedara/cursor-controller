'''import cv2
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
    main()'''

import cv2
import mediapipe as mp
import pyautogui 
import time
import math
from util import get_angle,get_distance

#initilize mediapipe hands
mp_hands=mp.solution.hands
mp_drawing=mp.solutions.drawing_utils
hands=mp_hands.Hands(max_num_hands=1,min_detection_confidence=0.7)
screen_w,screen_h=pyautogui.size()
print("\n hand mouse control.")
prev_screen_y=0,0

#start webcam
cap=cv2.VideoCapture(0)

#gesture time controls
click_start_time=none
click_time=[]
click_cooldown=0.5
scroll_mode=False
freeze_cursor=False
screenshot_cooldown=2

screen_w,screen_h=pyautogui.size()
print(/"n hand mouse controls")
prev_screen_x,prev_screen_y=0,0

last_screenshot_time=0











if not cap.isopened():
    print("CRITICAL ERROR: Webcam device unavailable.")
    exit()

while True:
    ret,frame=cap.read()
    if not ret:
        print("cant recive frame")
        break
    frame=cv2.flip(frame,1)
    rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
    results=hands.process(rgb)
    if result.multi_hand_landmarks:
        for hand_landmarks in result.multi_landmarks:
            mp_drawing.draw_landmarks(frame,hand_landmarks,mp_hands.HAND_CONNECTIONS)

            #get finger tip
            thumb_tip=hand_landmarks.landmark[4]
            index_tip=hand_landmarks.landmark[8]
            middle_tip=hand_landmarks.landmark[12]
            ring_tip=hand_landmarks.landmark[16]
            pinky_tip=hand_landmarks.landmark[20]

            fingecs[
                1 if hand_landmarks.landmark[tip].y<hand_landmarks.landmarks[tip*2].y else 0
                for tip in [8,12,16,20]

            ]
    #distance between index and thumb
    dist=math.hypot(thumb_tip.x-index_tip,x, thumb_tip.y- index_tip.y)  
    if dist<0.06:
        if not freeze_cursor:
            freeze_cursor=True
            click_times.append(time.time())
            
            #double click check
            if len(click_times)>=2 and click_times[-1]-click_times[-2]<0.04:
             pyautogui.doubleClick()  
             cv2.putText(frame,"Double Click",(10,50),cv2.FONT_HERSHEY_SIMPLEX , 1, (0,255,255),2)
             click_times=[]  

            else:
                pyautogui.click()
                cv2.putText(frame,"Single Click",(10,50),cv2.FONT_HERSHEY_SIMPLEX , 1,(0,255,255),2)

        else:
            if freeze_cursor:

            freeze_cursor=False
        #move cursor by index_finger
        if not freeze_cursor:
            screen_x=int(index_tip.x*screen_w)
            screen_y=int(index_tip.y*screen_h)
            pyautogui.moveTo(screen_x,screen_y,duration=0.05)
            prev_screen_x,prev_screen_y=screen_x,screen_y

        #scroll mode
        if sum(fingers)==4:
            scroll_mode=True
        
        else:
            scroll_mode=False
        
        #scroll actions
        if index.tip.y<0.4:
            pyautogui.scroll(60)
            cv2.putText(frame,"Scroll up",(10,90),cv2.FONT_HERSHEY_SIMPLEX,1(0,255,0),2)
        
        elif index_tip.y>0.6:
            pyautogui.scroll(-60)
            cv2.putText(frame,"scroll down",(10,90),cv2.FONT_HERSHEY_SIMPLEX,1,(0,0,255),2)
    
#screenshot
        if sum(fingers)==0:
            current_time=time.time()
            if current_time-last_screenshot_time>screenshot_cooldown:
                pyautogui.screenshot("screenshot_{int(current_time)}.png")
                cv2.putText(frame,"Screnshot Taken!",(10,130),cv2.FONT_HERSHEY_SIMPLEX,1(255,255,0),2)
                last_screenshot_time=current_timecv2.imshow("live video",frame)
    if cv2.waitKey(1) == ord("q"):
        break
    cap.release()
    cv2.destoyAllWindows()