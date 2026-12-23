import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional
import numpy as np


@dataclass
class ExerciseFeedback:
    exercise: str
    reps: int
    incomplete_reps: int
    phase: str
    posture_score: float
    posture_status: str
    feedback_messages: List[str]
    rom_degrees: float
    last_rep_duration: float
    avg_rep_duration: float
    hold_seconds: float = 0.0
    recurring_errors: Dict[str, int] = field(default_factory=dict)


class BaseExerciseAnalyzer(ABC):
    name: str = "generic"

    def __init__(self) -> None:
        self.reps: int = 0
        self.incomplete_reps: int = 0
        self.phase: str = "ready"
        self.rep_start_ts: Optional[float] = None
        self.rep_durations: List[float] = []
        self.rep_roms: List[float] = []
        self.posture_scores: List[float] = []
        self.error_counts: Dict[str, int] = {}
        self.current_min_angle: float = 180.0
        self.current_max_angle: float = 0.0
        self.hold_seconds: float = 0.0

    def reset(self) -> None:
        self.__init__()

    def _record_error(self, msg: str) -> None:
        self.error_counts[msg] = self.error_counts.get(msg, 0) + 1

    def _complete_rep(self, rom: float, now: Optional[float] = None) -> float:
        ts = now if now is not None else time.perf_counter()
        duration = round(ts - self.rep_start_ts, 2) if self.rep_start_ts else 0.0
        if duration > 0.2:
            self.rep_durations.append(duration)
        self.rep_roms.append(round(rom, 1))
        self.reps += 1
        self.rep_start_ts = None
        return duration

    def _build_response(self, posture_score: float, feedback: List[str], rom: float, last_rep_duration: float = 0.0) -> ExerciseFeedback:
        clamped = max(0.0, min(100.0, round(posture_score, 1)))
        self.posture_scores.append(clamped)
        status = "green" if clamped >= 80 else ("yellow" if clamped >= 60 else "red")
        avg_dur = round(sum(self.rep_durations) / len(self.rep_durations), 2) if self.rep_durations else 0.0

        return ExerciseFeedback(
            exercise=self.name,
            reps=self.reps,
            incomplete_reps=self.incomplete_reps,
            phase=self.phase,
            posture_score=clamped,
            posture_status=status,
            feedback_messages=feedback or ["Good posture!"],
            rom_degrees=round(rom, 1),
            last_rep_duration=last_rep_duration,
            avg_rep_duration=avg_dur,
            hold_seconds=round(self.hold_seconds, 1),
            recurring_errors=dict(self.error_counts),
        )

    @abstractmethod
    def update(self, lm: np.ndarray, angles: Dict[str, float], now: Optional[float] = None) -> ExerciseFeedback:
        raise NotImplementedError
