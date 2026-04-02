# -*- coding: utf-8 -*-
"""
Hand AI Control - Ultimate Precision Version (Zero-Lag Threaded)
Multi-threaded Camera | OneEuro Filter | Adaptive Gain | Premium HUD
"""
import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
import math
import numpy as np
import time
import ctypes
from collections import deque
import threading

# -------------------------------------------------------------------
#  WINDOWS API  --  Zero-latency mouse control
# -------------------------------------------------------------------
user32 = ctypes.windll.user32

MOUSEEVENTF_LEFTDOWN  = 0x0002
MOUSEEVENTF_LEFTUP    = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP   = 0x0010
MOUSEEVENTF_WHEEL     = 0x0800

def move_mouse(x, y):
    user32.SetCursorPos(int(x), int(y))

def mouse_scroll(delta):
    user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, int(delta), 0)

# -------------------------------------------------------------------
#  ASYNCHRONOUS MOUSE ACTIONS (Zero-Lag UI)
# -------------------------------------------------------------------
# We queue mouse clicks to avoid time.sleep() hanging the main camera loop
click_queue = deque()

def mouse_worker():
    while True:
        if click_queue:
            action = click_queue.popleft()
            if action == 'click':
                user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
                user32.mouse_event(MOUSEEVENTF_LEFTUP,   0, 0, 0, 0)
            elif action == 'rclick':
                user32.mouse_event(MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
                user32.mouse_event(MOUSEEVENTF_RIGHTUP,   0, 0, 0, 0)
            elif action == 'double':
                user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
                user32.mouse_event(MOUSEEVENTF_LEFTUP,   0, 0, 0, 0)
                time.sleep(0.08) # Professional timing
                user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
                user32.mouse_event(MOUSEEVENTF_LEFTUP,   0, 0, 0, 0)
        time.sleep(0.01)

threading.Thread(target=mouse_worker, daemon=True).start()

def queue_click(): click_queue.append('click')
def queue_rclick(): click_queue.append('rclick')
def queue_double_click(): click_queue.append('double')

def mouse_down():
    user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)

def mouse_up():
    user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)

# -------------------------------------------------------------------
#  THREADED CAMERA STREAM (Zero-Block IO)
# -------------------------------------------------------------------
class CameraStream:
    def __init__(self, src=0, width=640, height=480):
        self.stream = cv2.VideoCapture(src, cv2.CAP_DSHOW)
        self.stream.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.stream.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        # Request highest frame rate from HW
        self.stream.set(cv2.CAP_PROP_FPS, 60)
        self.stream.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        self.grabbed, self.frame = self.stream.read()
        self.new_frame = True
        self.stopped = False

    def start(self):
        threading.Thread(target=self.update, args=(), daemon=True).start()
        return self

    def update(self):
        while not self.stopped:
            # Continuously fetch the newest frame to avoid buffer lag
            self.grabbed, self.frame = self.stream.read()
            self.new_frame = True

    def read(self):
        if self.new_frame:
            self.new_frame = False
            return self.grabbed, self.frame
        return False, None

    def stop(self):
        self.stopped = True
        time.sleep(0.1)
        self.stream.release()

# -------------------------------------------------------------------
#  ONE-EURO FILTER  --  Dynamic smoothing for human movement
# -------------------------------------------------------------------
class LowPassFilter:
    def __init__(self, alpha):
        self.alpha = alpha
        self.y = None

    def __call__(self, x):
        if self.y is None:
            self.y = x
        else:
            self.y = self.alpha * x + (1.0 - self.alpha) * self.y
        return self.y

class OneEuroFilter:
    def __init__(self, min_cutoff=1.0, beta=0.015, d_cutoff=1.0):
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self.x_filter = LowPassFilter(0)
        self.dx_filter = LowPassFilter(0)
        self.last_time = None

    def __call__(self, x, t=None):
        if t is None: t = time.time()
        if self.last_time is None:
            self.last_time = t
            self.x_filter.y = x
            return x

        dt = t - self.last_time
        if dt <= 0: return self.x_filter.y

        dx = (x - self.x_filter.y) / dt if self.x_filter.y is not None else 0
        edx = self.dx_filter(dx)
        cutoff = self.min_cutoff + self.beta * abs(edx)
        alpha = 1.0 / (1.0 + 1.0 / (2 * math.pi * dt * cutoff))
        self.x_filter.alpha = alpha
        
        self.last_time = t
        return self.x_filter(x)

class DualOneEuroFilter:
    def __init__(self, min_cutoff=0.8, beta=0.05):
        self.x_filt = OneEuroFilter(min_cutoff, beta)
        self.y_filt = OneEuroFilter(min_cutoff, beta)

    def apply(self, x, y):
        t = time.time()
        return self.x_filt(x, t), self.y_filt(y, t)

# -------------------------------------------------------------------
#  CONFIGURATION
# -------------------------------------------------------------------
MODEL_PATH   = 'e:/hand ai control/hand_landmarker.task'
CAM_W, CAM_H = 640, 480
DET_W, DET_H = 320, 240

# Active zone margins (Sensitivity tuning)
# Tuned for absolute 1:1 precision mapping
MARGIN_X = 180 # Boosted horizontal sensitivity
MARGIN_Y = 100 # Reduced Y-margin to give more room for "going down" movements
PRECISION_MODE_TRESHOLD = 20 # Snappier transitions
ADAPTIVE_SMOOTHING = True

# MediaPipe confidence (Tuned for high-speed tracking)
MIN_DET_CONF   = 0.65 # Easier initial catch
MIN_PRES_CONF  = 0.65
MIN_TRACK_CONF = 0.55 # Keep tracking even through motion blur or lower frame regions

# Pinch ratios (Forgiving thresholds for PRODUCTION FEEL)
ANCHOR_RATIO = 0.65       # Soft precision
CLICK_RATIO  = 0.38       # Easier clicks
RCLICK_RATIO = 0.42       # Faster right-click

# State stability
GESTURE_STABILITY = 2     # Snappier state switching

# -------------------------------------------------------------------
#  MEDIAPIPE SETUP
# -------------------------------------------------------------------
latest_results = None
latest_ts      = 0

def on_result(result, output_image, timestamp_ms):
    global latest_results, latest_ts
    if timestamp_ms >= latest_ts:
        latest_results = result
        latest_ts      = timestamp_ms

last_mediapipe_ts = 0

base_options = mp_python.BaseOptions(
    model_asset_path=MODEL_PATH,
    delegate=mp_python.BaseOptions.Delegate.GPU # TRY GPU FOR PRODUCTION SPEED
)
options = vision.HandLandmarkerOptions(
    base_options=base_options,
    running_mode=vision.RunningMode.LIVE_STREAM,
    result_callback=on_result,
    num_hands=1,
    min_hand_detection_confidence=MIN_DET_CONF,
    min_hand_presence_confidence=MIN_PRES_CONF,
    min_tracking_confidence=MIN_TRACK_CONF,
)

try:
    detector = vision.HandLandmarker.create_from_options(options)
    print(">> GPU AI Core Initialized.")
except Exception as e:
    # Fallback to CPU if GPU delegate fails
    print(f">> GPU init failed ({e}), using CPU Core...")
    base_options_cpu = mp_python.BaseOptions(
        model_asset_path=MODEL_PATH,
        delegate=mp_python.BaseOptions.Delegate.CPU
    )
    options_cpu = vision.HandLandmarkerOptions(
        base_options=base_options_cpu,
        running_mode=vision.RunningMode.LIVE_STREAM,
        result_callback=on_result,
        num_hands=1,
        min_hand_detection_confidence=MIN_DET_CONF,
        min_hand_presence_confidence=MIN_PRES_CONF,
        min_tracking_confidence=MIN_TRACK_CONF,
    )
    detector = vision.HandLandmarker.create_from_options(options_cpu)

# -------------------------------------------------------------------
#  SYSTEM STATS
# -------------------------------------------------------------------
screen_w = user32.GetSystemMetrics(0)
screen_h = user32.GetSystemMetrics(1)

# Start threaded camera
cap = CameraStream(0, CAM_W, CAM_H).start()
time.sleep(1.0) # Allow camera sensor to warm up

# -------------------------------------------------------------------
#  STATE ENGINE
# -------------------------------------------------------------------
# OneEuro Filter Profile: e-Sports zero-latency grade
# min_cutoff: higher == less lag at slow movement
# beta: higher == less lag at fast movement
cursor_filter = DualOneEuroFilter(min_cutoff=1.5, beta=0.08)
is_dragging   = False
gesture_history = deque(maxlen=GESTURE_STABILITY)
current_gesture = "NONE"
prev_time     = time.time()

# Internal smoothing states
current_x, current_y = (screen_w/2, screen_h/2)
target_x, target_y   = (screen_w/2, screen_h/2)
prev_gesture         = "NONE"

anchor_pos    = (0, 0)
is_anchored   = False
last_rclick_t = 0
last_click_t  = 0
last_v_sign_t = 0
scroll_ref_y  = None

# Dwell & Tap Stabilization
dwell_start_t = 0
dwell_pos     = (0, 0)
is_dwelling   = False
DWELL_THRESHOLD = 12  # Tighter tolerance for production precision
DWELL_DURATION  = 0.65 # Faster dwell lock for seamless use

# Click Multi-Tap Logic
last_click_event_t = 0
click_burst_count = 0
DOUBLE_TAP_WINDOW = 0.45 # Max time between taps to detect double-click
click_freeze_pos = None
CLICK_FREEZE_DURATION = 0.35 # Freeze cursor during click to prevent drift
last_freeze_t = 0

# -------------------------------------------------------------------
#  GESTURE CLASSIFICATION
# -------------------------------------------------------------------
def get_finger_states(lms):
    wrist = lms[0]
    # Thumb: tip vs IP joint distance
    t_dist = math.hypot(lms[4].x - wrist.x, lms[4].y - wrist.y)
    t_base = math.hypot(lms[2].x - wrist.x, lms[2].y - wrist.y)
    thumb  = t_dist > t_base * 1.15
    
    # Fingers: tip vs PIP distance
    fingers = []
    for tip, pip in [(8,6), (12,10), (16,14), (20,18)]:
        d_tip = math.hypot(lms[tip].x - wrist.x, lms[tip].y - wrist.y)
        d_pip = math.hypot(lms[pip].x - wrist.x, lms[pip].y - wrist.y)
        fingers.append(d_tip > d_pip * 1.05)
    return [thumb] + fingers

def classify_gesture(lms):
    f = get_finger_states(lms)
    thumb, idx, mid, rng, pky = f
    
    palm_w = math.hypot(lms[5].x - lms[17].x, lms[5].y - lms[17].y)
    if palm_w < 1e-6: return "NONE"

    pinch_im = math.hypot(lms[8].x - lms[12].x, lms[8].y - lms[12].y) / palm_w
    pinch_ti = math.hypot(lms[4].x - lms[8].x,  lms[4].y - lms[8].y) / palm_w

    if thumb and idx and mid and rng and pky: return "RELEASE"
    if not idx and not mid and not rng and not pky: return "DRAG"
    if idx and pky and not mid and not rng: return "SCROLL"
    
    # RCLICK: Index and Middle separate (V) but pinch quickly?
    # Let's keep it consistent: Thumb+Index pinch = CLICK
    # Thumb+Middle pinch = RCLICK
    pinch_ti = math.hypot(lms[4].x - lms[8].x,  lms[4].y - lms[8].y) / palm_w
    pinch_tm = math.hypot(lms[4].x - lms[12].x, lms[4].y - lms[12].y) / palm_w

    if idx and mid and not rng:
        if pinch_ti < CLICK_RATIO: return "CLICK"
        if pinch_tm < RCLICK_RATIO: return "RCLICK"
        return "POINT"
    
    if idx and not mid: return "MOVE"
    return "NONE"

# -------------------------------------------------------------------
#  PREMIUM VISUALS
# -------------------------------------------------------------------
THEME_COLOR = (255, 180, 50) 
UI_BG       = (15, 15, 20)

def draw_glass_rect(img, pt1, pt2, color, alpha=0.65):
    overlay = img.copy()
    cv2.rectangle(overlay, pt1, pt2, color, -1)
    cv2.addWeighted(overlay, alpha, img, 1 - alpha, 0, img)
    cv2.rectangle(img, pt1, pt2, (255, 255, 255), 1, cv2.LINE_AA)

def draw_skeleton(img, lms, color):
    h, w = img.shape[:2]
    # Connect landmarks
    pairs = [
        (0,1), (1,2), (2,3), (3,4), (0,5), (5,6), (6,7), (7,8),
        (5,9), (9,10), (10,11), (11,12), (9,13), (13,14), (14,15),
        (15,16), (13,17), (17,18), (18,19), (19,20), (0,17)
    ]
    for p1_i, p2_i in pairs:
        p1 = (int(lms[p1_i].x * w), int(lms[p1_i].y * h))
        p2 = (int(lms[p2_i].x * w), int(lms[p2_i].y * h))
        cv2.line(img, p1, p2, color, 1, cv2.LINE_AA)
    
    for i, lm in enumerate(lms):
        cx, cy = int(lm.x * w), int(lm.y * h)
        if i == 8: # Index tip highlight
            cv2.circle(img, (cx, cy), 12, color, 1, cv2.LINE_AA)
            cv2.circle(img, (cx, cy), 2, (255, 255, 255), -1, cv2.LINE_AA)
        else:
            r = 2
            cv2.circle(img, (cx, cy), r, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(img, (cx, cy), r, color, 1, cv2.LINE_AA)

def draw_hud(frame, gesture, fps, dragging, dwelling=False):
    h, w = frame.shape[:2]
    draw_glass_rect(frame, (0, 0), (w, 55), UI_BG, 0.75)
    
    label = gesture if gesture != "NONE" else "---"
    if dwelling: label = f"LOCKED ({label})"
    
    status_col = (50, 255, 150) if dwelling else THEME_COLOR
    cv2.putText(frame, "CONTROL", (20, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (150, 150, 150), 1, cv2.LINE_AA)
    cv2.putText(frame, label, (20, 45), cv2.FONT_HERSHEY_DUPLEX, 0.75, status_col, 2, cv2.LINE_AA)

    perf_x = w - 100
    cv2.putText(frame, f"FPS {int(fps)}", (perf_x, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (220, 220, 220), 2, cv2.LINE_AA)

    draw_glass_rect(frame, (0, h-28), (w, h), UI_BG, 0.85)
    legend = "[1]Move [2-Up]Open [2-Pinch]Click [F]Drag [S]Scroll"
    cv2.putText(frame, legend, (15, h-10), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (180, 180, 180), 1, cv2.LINE_AA)

# -------------------------------------------------------------------
#  MAIN LOOP
# -------------------------------------------------------------------
print(">> Hand AI Control Stream Active...")

while not cap.stopped:
    ret, frame = cap.read()
    if not ret or frame is None:
        time.sleep(0.001) # Prevent CPU spinning
        continue

    frame = cv2.flip(frame, 1)
    fh, fw = frame.shape[:2]
    
    img_rgb = cv2.cvtColor(cv2.resize(frame, (DET_W, DET_H)), cv2.COLOR_BGR2RGB)
    mp_img  = mp.Image(image_format=mp.ImageFormat.SRGB, data=img_rgb)
    
    current_ms = int(time.time() * 1000)
    if current_ms <= last_mediapipe_ts:
        current_ms = last_mediapipe_ts + 1
    last_mediapipe_ts = current_ms
    detector.detect_async(mp_img, current_ms)

    if latest_results and latest_results.hand_landmarks:
        lms = latest_results.hand_landmarks[0]
        
        # Cursor Mapping (Absolute Tracking)
        tx = np.interp(lms[8].x * fw, (MARGIN_X, fw - MARGIN_X), (0, screen_w))
        ty = np.interp(lms[8].y * fh, (MARGIN_Y, fh - MARGIN_Y), (0, screen_h))
        
        # 1. OneEuro Filtering (Raw smoothing eliminates rubber-banding)
        sx_raw, sy_raw = cursor_filter.apply(tx, ty)
        
        # Immediate sync - NO DOUBLE SMOOTHING (Zero-Lag Mode)
        current_x, current_y = sx_raw, sy_raw
        
        sx, sy = np.clip(current_x, 0, screen_w), np.clip(current_y, 0, screen_h)

        # 3. Dwell Stabilization Logic (Hold to Lock)
        dist = math.hypot(sx - dwell_pos[0], sy - dwell_pos[1])
        if dist < DWELL_THRESHOLD:
            if not is_dwelling:
                if dwell_start_t == 0:
                    dwell_start_t = time.time()
                elif time.time() - dwell_start_t > DWELL_DURATION:
                    is_dwelling = True
        else:
            is_dwelling = False
            dwell_start_t = 0
            dwell_pos = (sx, sy)

        # 4. Gesture Logic
        raw_g = classify_gesture(lms)
        gesture_history.append(raw_g)
        if len(set(gesture_history)) == 1:
            prev_gesture = current_gesture
            current_gesture = raw_g

        # 5. Precision Anchor
        palm_w = math.hypot(lms[5].x - lms[17].x, lms[5].y - lms[17].y)
        pinch_ratio = math.hypot(lms[8].x - lms[12].x, lms[8].y - lms[12].y) / palm_w if palm_w > 0 else 1

        if current_gesture == "POINT" and pinch_ratio < ANCHOR_RATIO:
            if not is_anchored:
                anchor_pos = (sx, sy)
                is_anchored = True
            move_x, move_y = anchor_pos
        elif is_dwelling:
            move_x, move_y = dwell_pos
        else:
            is_anchored = False
            move_x, move_y = sx, sy

        # Actions
        current_t = time.time()
        
        # Cursor Stability Override: Freeze if we just clicked
        if click_freeze_pos and (current_t - last_freeze_t < CLICK_FREEZE_DURATION):
            move_x, move_y = click_freeze_pos
        
        if current_gesture in ["MOVE", "POINT"]:
            move_mouse(move_x, move_y)
            
            # V-Sign Edge Trigger: Standard shortcut for folders
            if current_gesture == "POINT" and prev_gesture != "POINT":
                if current_t - last_v_sign_t > 0.8:
                    queue_double_click()
                    last_v_sign_t = current_t
                    # Freeze cursor briefly after double click for folder opening
                    click_freeze_pos = (move_x, move_y)
                    last_freeze_t = current_t
                    gesture_history.clear()
            
            if is_dragging:
                mouse_up()
                is_dragging = False
            scroll_ref_y = None

        elif current_gesture == "CLICK":
            if current_t - last_click_t > 0.15:
                # 1. Start stabilization freeze
                click_freeze_pos = (move_x, move_y)
                last_freeze_t = current_t
                
                # 2. Tap detection logic
                if current_t - last_click_event_t < DOUBLE_TAP_WINDOW:
                    # This is the second tap! Trigger double click
                    queue_double_click()
                    last_click_event_t = 0 # Reset
                else:
                    # Single tap
                    queue_click()
                    last_click_event_t = current_t
                
                last_click_t = current_t
                gesture_history.clear()
            
            # After click, fallback to POINT behavior for cursor holding
            move_mouse(move_x, move_y)
            is_anchored = False

        elif current_gesture == "DRAG":
            if not is_dragging:
                mouse_down()
                is_dragging = True
            move_mouse(sx, sy)

        elif current_gesture == "RELEASE":
            if is_dragging:
                mouse_up()
                is_dragging = False

        elif current_gesture == "RCLICK":
            if current_t - last_rclick_t > 0.4:
                queue_rclick()
                last_rclick_t = current_t
                # Freeze for accuracy
                click_freeze_pos = (move_x, move_y)
                last_freeze_t = current_t
                gesture_history.clear()

        elif current_gesture == "SCROLL":
            curr_y = lms[8].y
            if scroll_ref_y is None: scroll_ref_y = curr_y
            dy = (curr_y - scroll_ref_y)
            if abs(dy) > 0.008:
                mouse_scroll(-dy * 2800) # Boosted scroll gain
                scroll_ref_y = curr_y

        draw_skeleton(frame, lms, THEME_COLOR)
    else:
        if is_dragging:
            mouse_up()
            is_dragging = False
        scroll_ref_y = None

    fps = 1.0 / max((time.time() - prev_time), 1e-6)
    prev_time = time.time()
    draw_hud(frame, current_gesture, fps, is_dragging, is_dwelling)
    
    cv2.imshow("Hand AI Pro", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'): break

cap.stop()
cv2.destroyAllWindows()
detector.close()
