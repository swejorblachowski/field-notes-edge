"""Count proximity flags from a permitted fixed camera or a staged clip."""

import argparse
import json
import os
import time
from math import isfinite
from pathlib import Path

from near_miss import Counter, Track


def grid_cell(x, y, grid):
    return min(grid - 1, int(y * grid)) * grid + min(grid - 1, int(x * grid))


def save_counts(path, grid, counts):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps({"version": 1, "grid": grid, "counts": counts}) + "\n")
    temporary.replace(path)


def read_calibration(path, cv2, np):
    if path is None:
        return None
    settings = json.loads(path.read_text())
    corners = np.asarray(settings["corners"], dtype="float32")
    width = float(settings["width_m"])
    depth = float(settings["depth_m"])
    if (corners.shape != (4, 2) or not np.isfinite(corners).all() or
            not cv2.isContourConvex(corners) or not ((0 <= corners) & (corners <= 1)).all()
            or not all(isfinite(value) and value > 0 for value in (width, depth))
            or cv2.contourArea(corners) < .0001):
        raise ValueError("Need four ordered normalized corners and positive ground dimensions.")
    ground = np.array([[0, 0], [width, 0], [width, depth], [0, depth]], dtype="float32")
    return cv2.getPerspectiveTransform(corners, ground), width, depth


def frame_tracks(boxes, shape, calibration, grid, cv2, np):
    if boxes is None or boxes.id is None:
        return []
    height, width = shape[:2]
    found = []
    for xyxy, kind, track_id in zip(boxes.xyxy.tolist(), boxes.cls.tolist(), boxes.id.tolist()):
        left, _, right, bottom = xyxy
        x = ((left + right) / 2) / width
        y = bottom / height
        if not (0 <= x <= 1 and 0 <= y <= 1):
            continue
        point = (x, y)
        if calibration:
            matrix, ground_width, ground_depth = calibration
            projected = cv2.perspectiveTransform(np.array([[[x, y]]], dtype="float32"), matrix)
            gx, gy = map(float, projected[0, 0])
            if not (0 <= gx <= ground_width and 0 <= gy <= ground_depth):
                continue
            point = (gx, gy)
        found.append(Track(int(track_id), kind == 0, point, grid_cell(x, y, grid)))
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--camera", type=int, help="Computer's built-in webcam index, usually 0")
    source.add_argument("--clip", type=Path, help="An approved local video file")
    geometry = parser.add_mutually_exclusive_group(required=True)
    geometry.add_argument("--calibration", type=Path, help="Known flat rectangle and dimensions")
    geometry.add_argument("--uncalibrated", action="store_true", help="Image-space demo only")
    parser.add_argument("--threshold", type=float, help="Metres if calibrated; normalized otherwise")
    parser.add_argument("--grid", type=int, default=4, choices=range(1, 9))
    parser.add_argument("--weights", type=Path, default=Path("yolo11n.pt"))
    parser.add_argument("--output", type=Path, default=Path("local-counts.json"))
    args = parser.parse_args()
    threshold = args.threshold if args.threshold is not None else (1.8 if args.calibration else .08)
    if not isfinite(threshold) or threshold <= 0:
        parser.error("--threshold must be a positive number")
    if args.clip is not None and not args.clip.is_file():
        parser.error("Choose an existing local video clip")
    if args.output.suffix.lower() != ".json":
        parser.error("--output must be a .json file")
    if args.output.exists() or args.output.with_suffix(args.output.suffix + ".tmp").exists():
        parser.error("Choose a new output filename; existing files are not overwritten")
    if not args.weights.is_file() or args.weights.suffix.lower() != ".pt":
        parser.error("Download trusted YOLO weights first and pass the local .pt path")

    os.environ["YOLO_OFFLINE"] = "true"
    import cv2
    import numpy as np
    from ultralytics import YOLO, settings

    settings.update({"sync": False})
    calibration = read_calibration(args.calibration, cv2, np)
    model = YOLO(str(args.weights.resolve()))
    counter = Counter(args.grid, threshold)
    capture = cv2.VideoCapture(str(args.clip) if args.clip is not None else args.camera)
    if not capture.isOpened():
        capture.release()
        parser.exit(1, "Couldn't open the local camera or clip.\n")
    fps = capture.get(cv2.CAP_PROP_FPS)
    if args.clip is not None and (not isfinite(fps) or fps <= 0):
        capture.release()
        parser.exit(1, "This clip did not supply a valid frame rate.\n")

    frames = 0
    print("Counting proximity flags. Ctrl+C ends capture and exports counts.", flush=True)
    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            stamp = frames / fps if args.clip is not None else time.monotonic()
            result = model.track(frame, persist=True, tracker="bytetrack.yaml",
                                 classes=[0, 2, 3, 5, 7], imgsz=416,
                                 save=False, show=False, verbose=False)[0]
            tracks = frame_tracks(result.boxes, frame.shape, calibration, args.grid, cv2, np)
            counter.update(tracks, stamp)
            frames += 1
    except KeyboardInterrupt:
        pass
    finally:
        capture.release()
    if frames == 0:
        parser.exit(1, "No frames were processed.\n")
    save_counts(args.output, args.grid, counter.counts)
    print(f"{frames} frames processed, {sum(counter.counts)} flags. Counts only: {args.output}")


if __name__ == "__main__":
    main()
