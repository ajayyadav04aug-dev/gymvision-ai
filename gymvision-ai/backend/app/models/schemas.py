from datetime import datetime
from typing import List, Dict
from pydantic import BaseModel, Field


class UserProfileSchema(BaseModel):
    name: str = "Athlete"
    age: int = Field(default=26, ge=12, le=100)
    height_cm: float = Field(default=175.0, ge=100.0, le=250.0)
    weight_kg: float = Field(default=72.0, ge=30.0, le=250.0)
    fitness_goal: str = "Strength Training"
    experience_level: str = "Intermediate"

    class Config:
        from_attributes = True


class WorkoutCreateSchema(BaseModel):
    exercise: str
    duration_seconds: float = Field(ge=0.0)
    total_reps: int = Field(ge=0)
    incomplete_reps: int = Field(default=0, ge=0)
    avg_posture_score: float = Field(default=100.0, ge=0.0, le=100.0)
    avg_rep_duration: float = Field(default=0.0, ge=0.0)
    avg_rom: float = Field(default=0.0, ge=0.0)
    recurring_errors: List[str] = Field(default_factory=list)


class WorkoutResponseSchema(BaseModel):
    id: int
    exercise: str
    started_at: datetime
    duration_seconds: float
    total_reps: int
    incomplete_reps: int
    avg_posture_score: float
    avg_rep_duration: float
    avg_rom: float
    estimated_calories: float
    intensity: str
    recurring_errors: List[str]
    ai_summary: str


class AnalyticsSummarySchema(BaseModel):
    total_workouts: int
    total_duration_minutes: float
    total_reps: int
    estimated_total_calories: float
    avg_posture_score: float
    avg_accuracy: float
    avg_rep_duration: float
    current_streak_days: int
    personal_records: Dict[str, int]
    daily_duration: List[Dict[str, object]]
    weekly_reps: List[Dict[str, object]]
    exercise_distribution: List[Dict[str, object]]
    posture_over_time: List[Dict[str, object]]
    ai_insights: List[str]
