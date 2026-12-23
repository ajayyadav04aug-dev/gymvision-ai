import math
from typing import Dict, Tuple, Optional
import numpy as np


class LandmarkSmoother:
    """Exponential Moving Average (EMA) filter for 33 MediaPipe landmarks."""

    def __init__(self, alpha: float = 0.45):
        self.alpha = alpha
        self._prev: Optional[np.ndarray] = None

    def reset(self) -> None:
        self._prev = None

    def smooth(self, raw_landmarks: np.ndarray) -> np.ndarray:
        if self._prev is None:
            self._prev = raw_landmarks.copy()
            return raw_landmarks.copy()

        smoothed = self._prev.copy()
        smoothed[:, :3] = self.alpha * raw_landmarks[:, :3] + (1.0 - self.alpha) * self._prev[:, :3]
        smoothed[:, 3] = raw_landmarks[:, 3]
        self._prev = smoothed
        return smoothed


def calculate_angle(a: Tuple[float, float], b: Tuple[float, float], c: Tuple[float, float]) -> float:
    """Calculate the interior angle (0-180 deg) at vertex b formed by points a-b-c."""
    ax, ay = a
    bx, by = b
    cx, cy = c

    ba = np.array([ax - bx, ay - by], dtype=np.float64)
    bc = np.array([cx - bx, cy - by], dtype=np.float64)

    norm_ba = np.linalg.norm(ba)
    norm_bc = np.linalg.norm(bc)
    if norm_ba < 1e-6 or norm_bc < 1e-6:
        return 0.0

    cosine = np.clip(np.dot(ba, bc) / (norm_ba * norm_bc), -1.0, 1.0)
    return float(np.degrees(np.arccos(cosine)))


def calculate_vertical_inclination(top: Tuple[float, float], bottom: Tuple[float, float]) -> float:
    """Angle in degrees between segment (bottom->top) and vertical axis (0 = upright)."""
    dx = top[0] - bottom[0]
    dy = bottom[1] - top[1]
    if abs(dx) < 1e-6 and abs(dy) < 1e-6:
        return 0.0
    angle = abs(math.degrees(math.atan2(abs(dx), max(abs(dy), 1e-6))))
    return float(angle)


def pick_best_side(lm: np.ndarray, left_ids: Tuple[int, ...], right_ids: Tuple[int, ...]) -> str:
    left_vis = float(np.mean([lm[i, 3] for i in left_ids]))
    right_vis = float(np.mean([lm[i, 3] for i in right_ids]))
    return "left" if left_vis >= right_vis else "right"


def has_min_confidence(lm: np.ndarray, indices: Tuple[int, ...], threshold: float = 0.5) -> bool:
    return all(lm[i, 3] >= threshold for i in indices)


def extract_key_angles(lm: np.ndarray) -> Dict[str, float]:
    p = lambda idx: (float(lm[idx, 0]), float(lm[idx, 1]))

    left_knee = calculate_angle(p(23), p(25), p(27))
    right_knee = calculate_angle(p(24), p(26), p(28))
    left_hip = calculate_angle(p(11), p(23), p(25))
    right_hip = calculate_angle(p(12), p(24), p(26))
    left_elbow = calculate_angle(p(11), p(13), p(15))
    right_elbow = calculate_angle(p(12), p(14), p(16))
    left_shoulder = calculate_angle(p(23), p(11), p(13))
    right_shoulder = calculate_angle(p(24), p(12), p(14))

    mid_shoulder = ((lm[11, 0] + lm[12, 0]) / 2.0, (lm[11, 1] + lm[12, 1]) / 2.0)
    mid_hip = ((lm[23, 0] + lm[24, 0]) / 2.0, (lm[23, 1] + lm[24, 1]) / 2.0)
    torso_tilt = calculate_vertical_inclination(mid_shoulder, mid_hip)

    return {
        "left_knee": round(left_knee, 1),
        "right_knee": round(right_knee, 1),
        "left_hip": round(left_hip, 1),
        "right_hip": round(right_hip, 1),
        "left_elbow": round(left_elbow, 1),
        "right_elbow": round(right_elbow, 1),
        "left_shoulder": round(left_shoulder, 1),
        "right_shoulder": round(right_shoulder, 1),
        "torso_tilt": round(torso_tilt, 1),
    }
