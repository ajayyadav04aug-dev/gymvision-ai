import time
from collections import deque
from typing import Dict, Any, Tuple
import cv2
import mediapipe as mp
import numpy as np

from app.pose.geometry import LandmarkSmoother, extract_key_angles

SKELETON_CONNECTIONS = [
    (11, 12), (11, 23), (12, 24), (23, 24),
    (11, 13), (13, 15), (15, 17), (15, 19),
    (12, 14), (14, 16), (16, 18), (16, 20),
    (23, 25), (25, 27), (27, 29), (27, 31),
    (24, 26), (26, 28), (28, 30), (28, 32),
    (0, 11), (0, 12),
]

MAJOR_JOINTS = [0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]


class PoseVisionTracker:
    def __init__(self, show_trails: bool = True, show_bbox: bool = True):
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            smooth_landmarks=True,
            enable_segmentation=True,
            smooth_segmentation=True,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.6,
        )
        self.smoother = LandmarkSmoother(alpha=0.45)
        self.show_trails = show_trails
        self.show_bbox = show_bbox
        self.trail_history: deque = deque(maxlen=10)
        self._last_ts = time.perf_counter()
        self._fps = 0.0
        self._frame_count = 0

    def close(self) -> None:
        self.pose.close()

    def _status_bgr(self, status: str) -> Tuple[int, int, int]:
        if status == "red":
            return (70, 60, 255)
        if status == "yellow":
            return (0, 215, 255)
        return (120, 255, 50)

    def process_frame(self, frame_bgr: np.ndarray, posture_status: str = "green") -> Dict[str, Any]:
        now = time.perf_counter()
        dt = max(now - self._last_ts, 1e-4)
        self._fps = 0.85 * self._fps + 0.15 * (1.0 / dt)
        self._last_ts = now
        self._frame_count += 1

        h, w = frame_bgr.shape[:2]
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        results = self.pose.process(rgb)
        rgb.flags.writeable = True

        annotated = frame_bgr.copy()
        if not results.pose_landmarks:
            self.smoother.reset()
            self._draw_hud(annotated, self._fps, 0.0, False)
            return {
                "detected": False,
                "landmarks": None,
                "angles": {},
                "confidence": 0.0,
                "fps": round(self._fps, 1),
                "annotated_frame": annotated,
            }

        raw = np.array(
            [[lm.x, lm.y, lm.z, lm.visibility] for lm in results.pose_landmarks.landmark],
            dtype=np.float32,
        )
        smoothed = self.smoother.smooth(raw)
        confidence = float(np.mean(smoothed[MAJOR_JOINTS, 3]))
        angles = extract_key_angles(smoothed)

        primary_color = self._status_bgr(posture_status)
        cyan_color = (255, 240, 0)

        if results.segmentation_mask is not None:
            self._draw_segmentation_contour(annotated, results.segmentation_mask, primary_color)

        if self.show_trails:
            self._update_and_draw_trails(annotated, smoothed, w, h, cyan_color)

        if self.show_bbox:
            self._draw_bounding_box(annotated, smoothed, w, h, primary_color, confidence)

        self._draw_skeleton(annotated, smoothed, w, h, primary_color, cyan_color)
        self._draw_hud(annotated, self._fps, confidence, True)

        return {
            "detected": True,
            "landmarks": smoothed,
            "angles": angles,
            "confidence": round(confidence, 3),
            "fps": round(self._fps, 1),
            "annotated_frame": annotated,
            "landmark_list": [
                {
                    "id": idx,
                    "x": round(float(smoothed[idx, 0]), 4),
                    "y": round(float(smoothed[idx, 1]), 4),
                    "z": round(float(smoothed[idx, 2]), 4),
                    "visibility": round(float(smoothed[idx, 3]), 3),
                }
                for idx in MAJOR_JOINTS
            ],
        }

    def _draw_segmentation_contour(self, frame: np.ndarray, mask: np.ndarray, color: Tuple[int, int, int]) -> None:
        h, w = frame.shape[:2]
        binary = (mask > 0.55).astype(np.uint8) * 255
        if binary.shape[:2] != (h, w):
            binary = cv2.resize(binary, (w, h), interpolation=cv2.INTER_NEAREST)

        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)

        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return

        largest = max(contours, key=cv2.contourArea)
        if cv2.contourArea(largest) < (h * w * 0.01):
            return

        overlay = frame.copy()
        cv2.drawContours(overlay, [largest], -1, color, thickness=cv2.FILLED)
        cv2.addWeighted(overlay, 0.08, frame, 0.92, 0, frame)

        pulse = 4 + int(2.5 * np.sin(self._frame_count * 0.25))
        glow_layer = np.zeros_like(frame)
        cv2.drawContours(glow_layer, [largest], -1, color, thickness=pulse + 4, lineType=cv2.LINE_AA)
        glow_layer = cv2.GaussianBlur(glow_layer, (15, 15), 0)
        cv2.addWeighted(frame, 1.0, glow_layer, 0.65, 0, frame)

        cv2.drawContours(frame, [largest], -1, color, thickness=2, lineType=cv2.LINE_AA)

    def _update_and_draw_trails(self, frame: np.ndarray, lm: np.ndarray, w: int, h: int, color: Tuple[int, int, int]) -> None:
        tracked = [15, 16, 23, 24, 25, 26]
        pts = {}
        for idx in tracked:
            if lm[idx, 3] > 0.5:
                pts[idx] = (int(lm[idx, 0] * w), int(lm[idx, 1] * h))
        self.trail_history.append(pts)

        history = list(self.trail_history)
        for i in range(1, len(history)):
            alpha = i / len(history)
            for idx in tracked:
                if idx in history[i - 1] and idx in history[i]:
                    thickness = max(1, int(3 * alpha))
                    cv2.line(frame, history[i - 1][idx], history[i][idx], color, thickness, cv2.LINE_AA)

    def _draw_bounding_box(self, frame: np.ndarray, lm: np.ndarray, w: int, h: int, color: Tuple[int, int, int], confidence: float) -> None:
        visible = lm[lm[:, 3] > 0.4]
        if len(visible) == 0:
            return
        xs = np.clip(visible[:, 0] * w, 0, w - 1)
        ys = np.clip(visible[:, 1] * h, 0, h - 1)
        pad = 16
        x1, y1 = max(0, int(xs.min()) - pad), max(0, int(ys.min()) - pad)
        x2, y2 = min(w - 1, int(xs.max()) + pad), min(h - 1, int(ys.max()) + pad)

        corner = 18
        for (px, py, dx, dy) in [(x1, y1, 1, 1), (x2, y1, -1, 1), (x1, y2, 1, -1), (x2, y2, -1, -1)]:
            cv2.line(frame, (px, py), (px + dx * corner, py), color, 2, cv2.LINE_AA)
            cv2.line(frame, (px, py), (px, py + dy * corner), color, 2, cv2.LINE_AA)

        label = f"PERSON {int(confidence * 100)}%"
        cv2.putText(frame, label, (x1, max(18, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)

    def _draw_skeleton(self, frame: np.ndarray, lm: np.ndarray, w: int, h: int, line_color: Tuple[int, int, int], joint_color: Tuple[int, int, int]) -> None:
        for start_idx, end_idx in SKELETON_CONNECTIONS:
            if lm[start_idx, 3] > 0.45 and lm[end_idx, 3] > 0.45:
                p1 = (int(lm[start_idx, 0] * w), int(lm[start_idx, 1] * h))
                p2 = (int(lm[end_idx, 0] * w), int(lm[end_idx, 1] * h))
                cv2.line(frame, p1, p2, line_color, 3, cv2.LINE_AA)

        for idx in MAJOR_JOINTS:
            if lm[idx, 3] > 0.45:
                cx, cy = int(lm[idx, 0] * w), int(lm[idx, 1] * h)
                cv2.circle(frame, (cx, cy), 8, line_color, 1, cv2.LINE_AA)
                cv2.circle(frame, (cx, cy), 4, joint_color, -1, cv2.LINE_AA)

    def _draw_hud(self, frame: np.ndarray, fps: float, confidence: float, detected: bool) -> None:
        overlay = frame.copy()
        cv2.rectangle(overlay, (10, 10), (225, 62), (12, 16, 24), -1)
        cv2.addWeighted(overlay, 0.72, frame, 0.28, 0, frame)
        status_text = "TRACKING" if detected else "NO BODY"
        status_color = (120, 255, 50) if detected else (70, 60, 255)
        cv2.putText(frame, f"FPS: {fps:.1f} | {status_text}", (18, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.5, status_color, 1, cv2.LINE_AA)
        cv2.putText(frame, f"CONF: {confidence * 100:.0f}%", (18, 52), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (220, 235, 255), 1, cv2.LINE_AA)
