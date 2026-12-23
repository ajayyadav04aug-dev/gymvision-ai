import numpy as np
from app.pose.geometry import calculate_angle, LandmarkSmoother
from app.exercises.analyzers import SquatAnalyzer, PushupAnalyzer, PlankAnalyzer


def _blank_landmarks() -> np.ndarray:
    lm = np.zeros((33, 4), dtype=np.float32)
    lm[:, 3] = 0.95
    return lm


def test_calculate_angle_right_angle():
    angle = calculate_angle((0, 1), (0, 0), (1, 0))
    assert abs(angle - 90.0) < 0.01


def test_landmark_smoother_reduces_jitter():
    smoother = LandmarkSmoother(alpha=0.5)
    a = np.zeros((33, 4), dtype=np.float32)
    b = np.ones((33, 4), dtype=np.float32)
    smoother.smooth(a)
    out = smoother.smooth(b)
    assert np.allclose(out[:, :3], 0.5)


def test_squat_state_machine_counts_complete_rep():
    analyzer = SquatAnalyzer()
    lm = _blank_landmarks()
    sequence = [170, 140, 95, 125, 168]
    t = 0.0
    for knee in sequence:
        t += 0.4
        angles = {"left_knee": knee, "right_knee": knee, "left_hip": knee, "right_hip": knee, "torso_tilt": 15.0}
        fb = analyzer.update(lm, angles, now=t)
    assert fb.reps == 1
    assert fb.incomplete_reps == 0


def test_squat_detects_incomplete_rep():
    analyzer = SquatAnalyzer()
    lm = _blank_landmarks()
    for i, knee in enumerate([170, 135, 168]):
        angles = {"left_knee": knee, "right_knee": knee, "left_hip": 130, "right_hip": 130, "torso_tilt": 15.0}
        fb = analyzer.update(lm, angles, now=float(i))
    assert fb.reps == 0
    assert fb.incomplete_reps == 1


def test_pushup_flags_hip_sag():
    analyzer = PushupAnalyzer()
    lm = _blank_landmarks()
    lm[11, :2] = [0.2, 0.4]
    lm[23, :2] = [0.5, 0.7]
    lm[27, :2] = [0.8, 0.4]
    fb = analyzer.update(lm, {"left_elbow": 150, "right_elbow": 150}, now=1.0)
    assert fb.posture_score < 80


def test_plank_accumulates_hold_time():
    analyzer = PlankAnalyzer()
    lm = _blank_landmarks()
    lm[11, :2] = [0.2, 0.5]
    lm[23, :2] = [0.5, 0.5]
    lm[27, :2] = [0.8, 0.5]
    analyzer.update(lm, {}, now=1.0)
    fb = analyzer.update(lm, {}, now=12.0)
    assert fb.hold_seconds >= 10.0
    assert fb.reps == 1
