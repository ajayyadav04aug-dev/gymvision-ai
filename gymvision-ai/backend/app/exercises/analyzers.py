import time
from typing import Dict, List, Optional, Type
import numpy as np

from app.exercises.base import BaseExerciseAnalyzer, ExerciseFeedback
from app.pose.geometry import pick_best_side, calculate_angle


class SquatAnalyzer(BaseExerciseAnalyzer):
    name = "squat"

    def update(self, lm: np.ndarray, angles: Dict[str, float], now: Optional[float] = None) -> ExerciseFeedback:
        ts = now if now is not None else time.perf_counter()
        side = pick_best_side(lm, (23, 25, 27), (24, 26, 28))
        knee = angles[f"{side}_knee"]
        hip = angles[f"{side}_hip"]
        torso_tilt = angles["torso_tilt"]

        feedback: List[str] = []
        score = 100.0
        last_dur = 0.0

        if torso_tilt > 38:
            score -= 25
            msg = "Keep your back straight."
            feedback.append(msg)
            self._record_error(msg)

        knee_dist = abs(lm[25, 0] - lm[26, 0])
        ankle_dist = abs(lm[27, 0] - lm[28, 0])
        if ankle_dist > 0.08 and knee_dist < ankle_dist * 0.72 and knee < 145:
            score -= 20
            msg = "Push your knees outward in line with your toes."
            feedback.append(msg)
            self._record_error(msg)

        if self.phase == "ready":
            if knee < 155:
                self.phase = "descending"
                self.rep_start_ts = ts
                self.current_min_angle = knee
        elif self.phase == "descending":
            self.current_min_angle = min(self.current_min_angle, knee)
            if knee <= 100:
                self.phase = "bottom"
            elif knee > 162:
                self.incomplete_reps += 1
                self.phase = "ready"
                self.rep_start_ts = None
                score -= 20
                msg = "Go deeper."
                feedback.append(msg)
                self._record_error(msg)
        elif self.phase == "bottom":
            self.current_min_angle = min(self.current_min_angle, knee)
            if knee > 115:
                self.phase = "ascending"
        elif self.phase == "ascending":
            if knee >= 162:
                rom = max(0.0, 175.0 - self.current_min_angle)
                last_dur = self._complete_rep(rom, ts)
                self.phase = "ready"
                feedback.insert(0, "Rep completed!")

        if self.phase in ("descending", "bottom") and knee > 105 and hip > 115:
            feedback.append("Go deeper.")
            score -= 10

        rom = max(0.0, 175.0 - self.current_min_angle) if self.current_min_angle < 175 else 0.0
        return self._build_response(score, feedback, rom, last_dur)


class PushupAnalyzer(BaseExerciseAnalyzer):
    name = "pushup"

    def update(self, lm: np.ndarray, angles: Dict[str, float], now: Optional[float] = None) -> ExerciseFeedback:
        ts = now if now is not None else time.perf_counter()
        side = pick_best_side(lm, (11, 13, 15, 23, 27), (12, 14, 16, 24, 28))
        elbow = angles[f"{side}_elbow"]
        s_idx, h_idx, a_idx = (11, 23, 27) if side == "left" else (12, 24, 28)
        body_align = calculate_angle((lm[s_idx, 0], lm[s_idx, 1]), (lm[h_idx, 0], lm[h_idx, 1]), (lm[a_idx, 0], lm[a_idx, 1]))

        feedback: List[str] = []
        score = 100.0
        last_dur = 0.0

        if body_align < 155:
            score -= 30
            msg = "Keep your body in a straight line."
            feedback.append(msg)
            self._record_error(msg)

        if self.phase == "ready":
            if elbow < 150:
                self.phase = "lowering"
                self.rep_start_ts = ts
                self.current_min_angle = elbow
        elif self.phase == "lowering":
            self.current_min_angle = min(self.current_min_angle, elbow)
            if elbow <= 92:
                self.phase = "bottom"
            elif elbow > 160:
                self.incomplete_reps += 1
                self.phase = "ready"
                self.rep_start_ts = None
                score -= 20
                msg = "Complete the full range of motion."
                feedback.append(msg)
                self._record_error(msg)
        elif self.phase == "bottom":
            self.current_min_angle = min(self.current_min_angle, elbow)
            if elbow > 110:
                self.phase = "pushing"
        elif self.phase == "pushing":
            if elbow >= 160:
                rom = max(0.0, 175.0 - self.current_min_angle)
                last_dur = self._complete_rep(rom, ts)
                self.phase = "ready"
                feedback.insert(0, "Rep completed!")

        rom = max(0.0, 175.0 - self.current_min_angle) if self.current_min_angle < 175 else 0.0
        return self._build_response(score, feedback, rom, last_dur)


class BicepCurlAnalyzer(BaseExerciseAnalyzer):
    name = "bicep_curl"

    def update(self, lm: np.ndarray, angles: Dict[str, float], now: Optional[float] = None) -> ExerciseFeedback:
        ts = now if now is not None else time.perf_counter()
        side = pick_best_side(lm, (11, 13, 15), (12, 14, 16))
        elbow = angles[f"{side}_elbow"]
        shoulder = angles[f"{side}_shoulder"]

        feedback: List[str] = []
        score = 100.0
        last_dur = 0.0

        if shoulder > 35:
            score -= 25
            msg = "Avoid moving your elbows."
            feedback.append(msg)
            self._record_error(msg)

        if self.phase == "ready":
            if elbow < 140:
                self.phase = "curling"
                self.rep_start_ts = ts
                self.current_min_angle = elbow
        elif self.phase == "curling":
            self.current_min_angle = min(self.current_min_angle, elbow)
            if elbow <= 52:
                self.phase = "peak"
            elif elbow > 155:
                self.incomplete_reps += 1
                self.phase = "ready"
                self.rep_start_ts = None
                score -= 20
                msg = "Complete the full range of motion."
                feedback.append(msg)
                self._record_error(msg)
        elif self.phase == "peak":
            self.current_min_angle = min(self.current_min_angle, elbow)
            if elbow > 70:
                self.phase = "lowering"
        elif self.phase == "lowering":
            if elbow >= 152:
                rom = max(0.0, 165.0 - self.current_min_angle)
                last_dur = self._complete_rep(rom, ts)
                self.phase = "ready"
                feedback.insert(0, "Rep completed!")

        rom = max(0.0, 165.0 - self.current_min_angle) if self.current_min_angle < 165 else 0.0
        return self._build_response(score, feedback, rom, last_dur)


class ShoulderPressAnalyzer(BaseExerciseAnalyzer):
    name = "shoulder_press"

    def update(self, lm: np.ndarray, angles: Dict[str, float], now: Optional[float] = None) -> ExerciseFeedback:
        ts = now if now is not None else time.perf_counter()
        side = pick_best_side(lm, (11, 13, 15), (12, 14, 16))
        elbow = angles[f"{side}_elbow"]
        shoulder = angles[f"{side}_shoulder"]
        torso_tilt = angles["torso_tilt"]

        feedback: List[str] = []
        score = 100.0
        last_dur = 0.0

        if torso_tilt > 22:
            score -= 25
            msg = "Keep your back straight."
            feedback.append(msg)
            self._record_error(msg)

        if self.phase == "ready":
            if elbow > 110 and shoulder > 95:
                self.phase = "pressing"
                self.rep_start_ts = ts
                self.current_max_angle = elbow
        elif self.phase == "pressing":
            self.current_max_angle = max(self.current_max_angle, elbow)
            if elbow >= 160 and shoulder >= 145:
                self.phase = "lockout"
            elif elbow < 95:
                self.incomplete_reps += 1
                self.phase = "ready"
                self.rep_start_ts = None
                score -= 20
                msg = "Press all the way overhead."
                feedback.append(msg)
                self._record_error(msg)
        elif self.phase == "lockout":
            if elbow < 140:
                self.phase = "lowering"
        elif self.phase == "lowering":
            if elbow <= 95:
                rom = max(0.0, self.current_max_angle - 85.0)
                last_dur = self._complete_rep(rom, ts)
                self.phase = "ready"
                feedback.insert(0, "Rep completed!")

        return self._build_response(score, feedback, max(0.0, self.current_max_angle - 85.0), last_dur)


class LateralRaiseAnalyzer(BaseExerciseAnalyzer):
    name = "lateral_raise"

    def update(self, lm: np.ndarray, angles: Dict[str, float], now: Optional[float] = None) -> ExerciseFeedback:
        ts = now if now is not None else time.perf_counter()
        avg_shoulder = (angles["left_shoulder"] + angles["right_shoulder"]) / 2.0
        torso_tilt = angles["torso_tilt"]

        feedback: List[str] = []
        score = 100.0
        last_dur = 0.0

        if torso_tilt > 18:
            score -= 20
            msg = "Avoid swinging your torso."
            feedback.append(msg)
            self._record_error(msg)

        if avg_shoulder > 115:
            score -= 15
            msg = "Stop at shoulder height."
            feedback.append(msg)
            self._record_error(msg)

        if self.phase == "ready":
            if avg_shoulder > 35:
                self.phase = "raising"
                self.rep_start_ts = ts
                self.current_max_angle = avg_shoulder
        elif self.phase == "raising":
            self.current_max_angle = max(self.current_max_angle, avg_shoulder)
            if avg_shoulder >= 78:
                self.phase = "top"
            elif avg_shoulder < 25:
                self.incomplete_reps += 1
                self.phase = "ready"
                self.rep_start_ts = None
                score -= 15
                msg = "Raise arms to shoulder level."
                feedback.append(msg)
                self._record_error(msg)
        elif self.phase == "top":
            if avg_shoulder < 65:
                self.phase = "lowering"
        elif self.phase == "lowering":
            if avg_shoulder <= 28:
                rom = max(0.0, self.current_max_angle - 20.0)
                last_dur = self._complete_rep(rom, ts)
                self.phase = "ready"
                feedback.insert(0, "Rep completed!")

        return self._build_response(score, feedback, max(0.0, self.current_max_angle - 20.0), last_dur)


class LungesAnalyzer(BaseExerciseAnalyzer):
    name = "lunges"

    def update(self, lm: np.ndarray, angles: Dict[str, float], now: Optional[float] = None) -> ExerciseFeedback:
        ts = now if now is not None else time.perf_counter()
        min_knee = min(angles["left_knee"], angles["right_knee"])
        torso_tilt = angles["torso_tilt"]

        feedback: List[str] = []
        score = 100.0
        last_dur = 0.0

        if torso_tilt > 25:
            score -= 25
            msg = "Keep your torso upright."
            feedback.append(msg)
            self._record_error(msg)

        if self.phase == "ready":
            if min_knee < 150:
                self.phase = "descending"
                self.rep_start_ts = ts
                self.current_min_angle = min_knee
        elif self.phase == "descending":
            self.current_min_angle = min(self.current_min_angle, min_knee)
            if min_knee <= 98:
                self.phase = "bottom"
            elif min_knee > 160:
                self.incomplete_reps += 1
                self.phase = "ready"
                self.rep_start_ts = None
                score -= 20
                msg = "Go deeper."
                feedback.append(msg)
                self._record_error(msg)
        elif self.phase == "bottom":
            if min_knee > 115:
                self.phase = "ascending"
        elif self.phase == "ascending":
            if min_knee >= 160:
                rom = max(0.0, 175.0 - self.current_min_angle)
                last_dur = self._complete_rep(rom, ts)
                self.phase = "ready"
                feedback.insert(0, "Rep completed!")

        rom = max(0.0, 175.0 - self.current_min_angle) if self.current_min_angle < 175 else 0.0
        return self._build_response(score, feedback, rom, last_dur)


class JumpingJacksAnalyzer(BaseExerciseAnalyzer):
    name = "jumping_jacks"

    def update(self, lm: np.ndarray, angles: Dict[str, float], now: Optional[float] = None) -> ExerciseFeedback:
        ts = now if now is not None else time.perf_counter()
        avg_shoulder = (angles["left_shoulder"] + angles["right_shoulder"]) / 2.0
        shoulder_width = max(abs(lm[11, 0] - lm[12, 0]), 0.05)
        ankle_width = abs(lm[27, 0] - lm[28, 0])
        stance_ratio = ankle_width / shoulder_width

        feedback: List[str] = []
        score = 100.0
        last_dur = 0.0

        if self.phase == "ready":
            if avg_shoulder > 95 and stance_ratio > 1.25:
                self.phase = "open"
                self.rep_start_ts = ts
                self.current_max_angle = avg_shoulder
        elif self.phase == "open":
            self.current_max_angle = max(self.current_max_angle, avg_shoulder)
            if avg_shoulder < 135:
                score -= 10
                feedback.append("Raise your arms higher overhead.")
            if avg_shoulder < 55 and stance_ratio < 1.1:
                rom = max(0.0, self.current_max_angle - 20.0)
                last_dur = self._complete_rep(rom, ts)
                self.phase = "ready"
                feedback.insert(0, "Rep completed!")

        return self._build_response(score, feedback, max(0.0, self.current_max_angle - 20.0), last_dur)


class PlankAnalyzer(BaseExerciseAnalyzer):
    name = "plank"

    def __init__(self) -> None:
        super().__init__()
        self._last_hold_ts: Optional[float] = None

    def update(self, lm: np.ndarray, angles: Dict[str, float], now: Optional[float] = None) -> ExerciseFeedback:
        ts = now if now is not None else time.perf_counter()
        side = pick_best_side(lm, (11, 23, 27), (12, 24, 28))
        s_idx, h_idx, a_idx = (11, 23, 27) if side == "left" else (12, 24, 28)

        align = calculate_angle((lm[s_idx, 0], lm[s_idx, 1]), (lm[h_idx, 0], lm[h_idx, 1]), (lm[a_idx, 0], lm[a_idx, 1]))
        line_mid_y = (lm[s_idx, 1] + lm[a_idx, 1]) / 2.0
        hip_offset = lm[h_idx, 1] - line_mid_y

        feedback: List[str] = []
        score = 100.0

        if align < 160:
            score -= 30
            msg = "Lift your hips — avoid sagging." if hip_offset > 0.03 else "Lower your hips to align with your shoulders."
            feedback.append(msg)
            self._record_error(msg)
            self.phase = "adjusting"
            self._last_hold_ts = None
        else:
            self.phase = "holding"
            if self._last_hold_ts is not None:
                self.hold_seconds += max(0.0, ts - self._last_hold_ts)
            self._last_hold_ts = ts
            self.reps = int(self.hold_seconds // 10)
            feedback.append(f"Solid plank! Hold: {self.hold_seconds:.1f}s")

        return self._build_response(score, feedback, align, 0.0)


class DeadliftAnalyzer(BaseExerciseAnalyzer):
    name = "deadlift"

    def update(self, lm: np.ndarray, angles: Dict[str, float], now: Optional[float] = None) -> ExerciseFeedback:
        ts = now if now is not None else time.perf_counter()
        side = pick_best_side(lm, (11, 23, 25), (12, 24, 26))
        hip = angles[f"{side}_hip"]
        knee = angles[f"{side}_knee"]
        torso_tilt = angles["torso_tilt"]

        feedback: List[str] = []
        score = 100.0
        last_dur = 0.0

        if torso_tilt > 68 and knee > 155:
            score -= 25
            msg = "Keep your back straight and hinge through your hips."
            feedback.append(msg)
            self._record_error(msg)

        if self.phase == "ready":
            if hip < 145:
                self.phase = "hinging"
                self.rep_start_ts = ts
                self.current_min_angle = hip
        elif self.phase == "hinging":
            self.current_min_angle = min(self.current_min_angle, hip)
            if hip <= 100:
                self.phase = "bottom"
            elif hip > 160:
                self.incomplete_reps += 1
                self.phase = "ready"
                self.rep_start_ts = None
                score -= 20
                msg = "Complete the full hip hinge."
                feedback.append(msg)
                self._record_error(msg)
        elif self.phase == "bottom":
            if hip > 120:
                self.phase = "lifting"
        elif self.phase == "lifting":
            if hip >= 162:
                rom = max(0.0, 175.0 - self.current_min_angle)
                last_dur = self._complete_rep(rom, ts)
                self.phase = "ready"
                feedback.insert(0, "Rep completed!")

        rom = max(0.0, 175.0 - self.current_min_angle) if self.current_min_angle < 175 else 0.0
        return self._build_response(score, feedback, rom, last_dur)


EXERCISE_REGISTRY: Dict[str, Type[BaseExerciseAnalyzer]] = {
    "squat": SquatAnalyzer,
    "pushup": PushupAnalyzer,
    "bicep_curl": BicepCurlAnalyzer,
    "shoulder_press": ShoulderPressAnalyzer,
    "lateral_raise": LateralRaiseAnalyzer,
    "lunges": LungesAnalyzer,
    "jumping_jacks": JumpingJacksAnalyzer,
    "plank": PlankAnalyzer,
    "deadlift": DeadliftAnalyzer,
}


def create_analyzer(exercise: str) -> BaseExerciseAnalyzer:
    cls = EXERCISE_REGISTRY.get(exercise.lower(), SquatAnalyzer)
    return cls()
