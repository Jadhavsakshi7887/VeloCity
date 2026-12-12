
import cv2
import torch
import numpy as np
import queue
import threading
import time

from ultralytics import YOLO
from api_client import send_vehicle_event


# =====================================================
# CONFIGURATION
# =====================================================

DEVICE = 0 if torch.cuda.is_available() else "cpu"

RTSP_URL = "rtsp://localhost:8554/traffic"
CAMERA_ID = "camera_1"

FRAME_WIDTH = 1280
FRAME_HEIGHT = 720

LINE_ORIENTATION = "horizontal"
LINE_POS = int(FRAME_HEIGHT * 0.90)

LINE_NAME = "Line_1"

LINE_DEADBAND = 5

CONFIDENCE = 0.25
IMAGE_SIZE = 640

MIN_FRAMES_SEEN = 2
STALE_TRACK_SECONDS = 30

MAX_RECONNECT_ATTEMPTS = 10

SHOW_WINDOW = True

EVENT_QUEUE_SIZE = 1000

VEHICLE_CLASSES = {
    2: "Car",
    3: "Motorcycle",
    5: "Bus",
    7: "Truck"
}


# =====================================================
# DIRECTION SETTINGS
# =====================================================

if LINE_ORIENTATION == "horizontal":
    DIR_LOW_TO_HIGH = "Down"
    DIR_HIGH_TO_LOW = "Up"
    LINE_MAX = FRAME_HEIGHT

elif LINE_ORIENTATION == "vertical":
    DIR_LOW_TO_HIGH = "Right"
    DIR_HIGH_TO_LOW = "Left"
    LINE_MAX = FRAME_WIDTH

else:
    raise ValueError("Invalid LINE_ORIENTATION")


# =====================================================
# DEVICE INFORMATION
# =====================================================

print("=" * 50)
print("VELOCITY - VEHICLE COUNTING")
print("=" * 50)

if DEVICE == 0:
    print("GPU:", torch.cuda.get_device_name(0))
else:
    print("Using CPU")


# =====================================================
# LOAD YOLO MODEL
# =====================================================

print("Loading YOLO11n...")

model = YOLO("yolo11n.pt")


# =====================================================
# BYTETRACK CONFIGURATION
# =====================================================

TRACKER_CFG = "bytetrack_custom.yaml"

with open(TRACKER_CFG, "w") as f:
    f.write(
        "tracker_type: bytetrack\n"
        "track_high_thresh: 0.25\n"
        "track_low_thresh: 0.10\n"
        "new_track_thresh: 0.30\n"
        "track_buffer: 90\n"
        "match_thresh: 0.80\n"
        "fuse_score: True\n"
    )


# =====================================================
# COUNTING VARIABLES
# =====================================================

# Last confirmed side of the counting line for each ID.
previous_sides = {}

# Frames each ID has been detected.
frames_seen = {}

# Last detection time.
last_seen = {}

# IDs already counted.
counted_ids = set()

# Direction assigned to each vehicle.
counted_directions = {}

vehicle_counts = {
    "Car": 0,
    "Motorcycle": 0,
    "Bus": 0,
    "Truck": 0
}

direction_counts = {
    DIR_LOW_TO_HIGH: 0,
    DIR_HIGH_TO_LOW: 0
}

total_crossings = 0


# =====================================================
# VEHICLE COLOUR DETECTION
# =====================================================

def get_vehicle_color(frame, box):

    h, w = frame.shape[:2]

    x1, y1, x2, y2 = box

    x1 = max(0, x1)
    y1 = max(0, y1)
    x2 = min(w, x2)
    y2 = min(h, y2)

    bw = x2 - x1
    bh = y2 - y1

    if bw < 12 or bh < 12:
        return None

    crop = frame[
        y1 + bh // 4:y2 - bh // 4,
        x1 + bw // 4:x2 - bw // 4
    ]

    if crop.size == 0:
        return None

    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)

    pixels = hsv.reshape(-1, 3)

    hue = pixels[:, 0]
    saturation = pixels[:, 1]
    value = pixels[:, 2]

    achromatic = (saturation < 40) | (value < 50)

    if achromatic.mean() > 0.5:

        median_value = np.median(value)

        if median_value < 70:
            return "Black"

        if median_value > 180:
            return "White"

        return "Gray"

    hue = hue[~achromatic]

    if len(hue) == 0:
        return None

    buckets = {
        "Red": np.count_nonzero((hue < 10) | (hue >= 170)),
        "Orange": np.count_nonzero((hue >= 10) & (hue < 22)),
        "Yellow": np.count_nonzero((hue >= 22) & (hue < 35)),
        "Green": np.count_nonzero((hue >= 35) & (hue < 85)),
        "Blue": np.count_nonzero((hue >= 85) & (hue < 130)),
        "Purple": np.count_nonzero((hue >= 130) & (hue < 170))
    }

    return max(buckets, key=buckets.get)


# =====================================================
# RTSP CONNECTION
# =====================================================

def open_stream():

    cap = cv2.VideoCapture(
        RTSP_URL,
        cv2.CAP_FFMPEG
    )

    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    return cap


def reconnect():

    for attempt in range(1, MAX_RECONNECT_ATTEMPTS + 1):

        print(
            f"Reconnecting to RTSP "
            f"({attempt}/{MAX_RECONNECT_ATTEMPTS})..."
        )

        time.sleep(2)

        new_cap = open_stream()

        if new_cap.isOpened():

            print("RTSP reconnected successfully.")

            return new_cap

        new_cap.release()

    return None


# =====================================================
# CROSSING DETECTION
# =====================================================

def get_vehicle_side(position):

    if position < LINE_POS - LINE_DEADBAND:
        return -1

    if position > LINE_POS + LINE_DEADBAND:
        return 1

    return 0


def detect_crossing(previous_side, current_side):

    if previous_side == -1 and current_side == 1:
        return DIR_LOW_TO_HIGH

    if previous_side == 1 and current_side == -1:
        return DIR_HIGH_TO_LOW

    return None


# =====================================================
# DATABASE EVENT QUEUE
# =====================================================

event_queue = queue.Queue(maxsize=EVENT_QUEUE_SIZE)


def event_worker():

    while True:

        event = event_queue.get()

        try:

            if event is None:
                return

            success = send_vehicle_event(**event)

            if success:
                print("SUCCESS: Event saved in PostgreSQL.")
            else:
                print("WARNING: Database event failed.")

        except Exception as error:

            print("Database communication error:", error)

        finally:

            event_queue.task_done()


# =====================================================
# CONNECT TO RTSP
# =====================================================

cap = open_stream()

if not cap.isOpened():

    print("ERROR: Cannot connect to MediaMTX.")

    cap.release()

    raise SystemExit(1)


worker_thread = threading.Thread(
    target=event_worker,
    daemon=True
)

worker_thread.start()

print("=" * 50)
print("Connected to MediaMTX!")
print("Vehicle counting started.")
print("=" * 50)

print("CONTROLS:")
print("W = Move horizontal line up")
print("S = Move horizontal line down")
print("A = Move vertical line left")
print("D = Move vertical line right")
print("Q = Quit")


# =====================================================
# MAIN PROCESSING LOOP
# =====================================================

try:

    while True:

        ret, frame = cap.read()

        if not ret:

            print("RTSP frame unavailable.")

            cap.release()

            cap = reconnect()

            if cap is None:
                print("Unable to reconnect. Stopping.")
                break

            # Reset tracking state after reconnect.
            previous_sides.clear()
            frames_seen.clear()
            last_seen.clear()
            counted_ids.clear()
            counted_directions.clear()

            continue

        frame_start = time.time()

        frame = cv2.resize(
            frame,
            (FRAME_WIDTH, FRAME_HEIGHT)
        )

        clean_frame = frame.copy()

        # =================================================
        # YOLO + BYTETRACK
        # =================================================

        results = model.track(
            frame,
            persist=True,
            tracker=TRACKER_CFG,
            device=DEVICE,
            imgsz=IMAGE_SIZE,
            conf=CONFIDENCE,
            classes=list(VEHICLE_CLASSES.keys()),
            verbose=False
        )

        # =================================================
        # DRAW COUNTING LINE
        # =================================================

        if LINE_ORIENTATION == "horizontal":

            cv2.line(
                frame,
                (0, LINE_POS),
                (FRAME_WIDTH, LINE_POS),
                (0, 0, 255),
                3
            )

            cv2.putText(
                frame,
                f"{LINE_NAME} Y:{LINE_POS}",
                (FRAME_WIDTH - 220, LINE_POS - 12),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (0, 0, 255),
                2
            )

        else:

            cv2.line(
                frame,
                (LINE_POS, 0),
                (LINE_POS, FRAME_HEIGHT),
                (0, 0, 255),
                3
            )

            cv2.putText(
                frame,
                f"{LINE_NAME} X:{LINE_POS}",
                (LINE_POS + 10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (0, 0, 255),
                2
            )

        visible = 0
        tracked = 0

        now = time.time()

        # =================================================
        # PROCESS DETECTIONS
        # =================================================

        for result in results:

            boxes = result.boxes

            if boxes is None or len(boxes) == 0:
                continue

            coordinates = boxes.xyxy.int().cpu().tolist()
            classes = boxes.cls.int().cpu().tolist()
            confidences = boxes.conf.cpu().tolist()

            if boxes.id is not None:

                track_ids = boxes.id.int().cpu().tolist()

            else:

                track_ids = [None] * len(coordinates)

            for box, class_id, confidence, track_id in zip(
                coordinates,
                classes,
                confidences,
                track_ids
            ):

                if class_id not in VEHICLE_CLASSES:
                    continue

                visible += 1

                x1, y1, x2, y2 = box

                vehicle_name = VEHICLE_CLASSES[class_id]

                # Bottom-centre point for horizontal roads.
                # Centre X for vertical roads.

                point_x = (x1 + x2) // 2
                point_y = y2

                if LINE_ORIENTATION == "horizontal":
                    tracking_position = point_y
                else:
                    tracking_position = point_x

                # =================================================
                # DRAW VEHICLE
                # =================================================

                already_counted = (
                    track_id is not None
                    and track_id in counted_ids
                )

                box_color = (
                    (0, 255, 255)
                    if already_counted
                    else (0, 255, 0)
                )

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    box_color,
                    2
                )

                cv2.circle(
                    frame,
                    (point_x, point_y),
                    5,
                    (255, 0, 0),
                    -1
                )

                label = (
                    f"{vehicle_name} {confidence:.2f}"
                )

                if track_id is not None:
                    label += f" ID:{track_id}"

                if already_counted:
                    label += (
                        f" COUNTED:"
                        f"{counted_directions.get(track_id, '')}"
                    )

                cv2.putText(
                    frame,
                    label,
                    (x1, max(y1 - 10, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    box_color,
                    2
                )

                # Cannot count without tracking ID.
                if track_id is None:
                    continue

                tracked += 1

                last_seen[track_id] = now

                frames_seen[track_id] = (
                    frames_seen.get(track_id, 0) + 1
                )

                # =================================================
                # INITIALIZE TRACKING SIDE
                # =================================================

                current_side = get_vehicle_side(
                    tracking_position
                )

                if track_id not in previous_sides:

                    if current_side != 0:
                        previous_sides[track_id] = current_side

                    continue

                old_side = previous_sides[track_id]

                # Keep the last confirmed side while inside
                # the deadband around the counting line.

                if current_side == 0:
                    continue

                # Update confirmed side.
                previous_sides[track_id] = current_side

                if track_id in counted_ids:
                    continue

                if frames_seen[track_id] < MIN_FRAMES_SEEN:
                    continue

                # =================================================
                # DETECT ACTUAL CROSSING
                # =================================================

                direction = detect_crossing(
                    old_side,
                    current_side
                )

                if direction is None:
                    continue

                # =================================================
                # REGISTER VEHICLE
                # =================================================

                counted_ids.add(track_id)

                counted_directions[track_id] = direction

                vehicle_counts[vehicle_name] += 1

                direction_counts[direction] += 1

                total_crossings += 1

                # =================================================
                # DETECT VEHICLE COLOUR
                # =================================================

                vehicle_color = get_vehicle_color(
                    clean_frame,
                    box
                )

                print("\n" + "=" * 45)
                print("VEHICLE CROSSING DETECTED")
                print("Track ID:", track_id)
                print("Vehicle:", vehicle_name)
                print("Direction:", direction)
                print("Color:", vehicle_color)
                print("Total:", total_crossings)
                print("=" * 45)

                # =================================================
                # SEND EVENT TO DATABASE
                # =================================================

                event_data = {
                    "track_id": track_id,
                    "vehicle_type": vehicle_name,
                    "color": vehicle_color,
                    "direction": direction,
                    "crossing_line": LINE_NAME,
                    "camera_id": CAMERA_ID
                }

                try:

                    event_queue.put_nowait(event_data)

                    print("Event added to database queue.")

                except queue.Full:

                    print("WARNING: Database queue is full.")

        # =================================================
        # REMOVE STALE TRACKS
        # =================================================

        stale_ids = [
            tid
            for tid, timestamp in last_seen.items()
            if now - timestamp > STALE_TRACK_SECONDS
        ]

        for tid in stale_ids:

            last_seen.pop(tid, None)
            previous_sides.pop(tid, None)
            frames_seen.pop(tid, None)
            counted_ids.discard(tid)
            counted_directions.pop(tid, None)

        # =================================================
        # DISPLAY LIVE ANALYTICS
        # =================================================

        cv2.putText(
            frame,
            f"Visible Vehicles: {visible}",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.75,
            (0, 0, 255),
            2
        )

        cv2.putText(
            frame,
            f"Tracked Vehicles: {tracked}",
            (20, 75),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 0, 255),
            2
        )

        cv2.putText(
            frame,
            f"Total Crossings: {total_crossings}",
            (20, 110),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.75,
            (0, 0, 255),
            2
        )

        y_offset = 155

        for name, count in vehicle_counts.items():

            cv2.putText(
                frame,
                f"{name}: {count}",
                (20, y_offset),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 0),
                2
            )

            y_offset += 32

        y_offset += 10

        for name, count in direction_counts.items():

            cv2.putText(
                frame,
                f"{name}: {count}",
                (20, y_offset),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2
            )

            y_offset += 32

        fps = 1.0 / max(
            time.time() - frame_start,
            1e-6
        )

        cv2.putText(
            frame,
            f"FPS: {fps:.1f}",
            (20, FRAME_HEIGHT - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 0, 255),
            2
        )

        # =================================================
        # DISPLAY WINDOW
        # =================================================

        if SHOW_WINDOW:

            cv2.imshow(
                "VeloCity - Vehicle Counting",
                frame
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break

            elif LINE_ORIENTATION == "horizontal":

                if key == ord("w"):
                    LINE_POS = max(0, LINE_POS - 10)

                elif key == ord("s"):
                    LINE_POS = min(LINE_MAX, LINE_POS + 10)

            elif LINE_ORIENTATION == "vertical":

                if key == ord("a"):
                    LINE_POS = max(0, LINE_POS - 10)

                elif key == ord("d"):
                    LINE_POS = min(LINE_MAX, LINE_POS + 10)


# =====================================================
# ERROR HANDLING
# =====================================================

except KeyboardInterrupt:

    print("\nInterrupted by user.")

except Exception as error:

    print("\nUnexpected error:", error)

    raise


# =====================================================
# CLEANUP
# =====================================================

finally:

    print("\nStopping vehicle counting...")

    if cap is not None:
        cap.release()

    cv2.destroyAllWindows()

    # Finish pending database requests.
    event_queue.join()

    event_queue.put(None)

    worker_thread.join()

    print("\n========== FINAL RESULTS ==========")

    for name, count in vehicle_counts.items():
        print(f"{name}: {count}")

    print("Direction counts:", direction_counts)

    print("Total crossings:", total_crossings)

    print("Analytics stopped successfully.")
