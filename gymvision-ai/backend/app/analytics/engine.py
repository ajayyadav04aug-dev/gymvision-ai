import csv
import io
import json
from collections import defaultdict
from datetime import datetime, timedelta
from typing import List, Dict, Any

from app.database.db import WorkoutSession

EXERCISE_METS: Dict[str, float] = {
    "squat": 5.5,
    "pushup": 6.0,
    "bicep_curl": 3.5,
    "shoulder_press": 4.5,
    "lateral_raise": 3.5,
    "lunges": 5.5,
    "jumping_jacks": 8.0,
    "plank": 4.0,
    "deadlift": 6.0,
}


def estimate_calories(exercise: str, duration_seconds: float, weight_kg: float) -> float:
    met = EXERCISE_METS.get(exercise.lower(), 4.5)
    hours = max(duration_seconds, 0.0) / 3600.0
    return round(met * max(weight_kg, 40.0) * hours, 1)


def classify_intensity(exercise: str, reps: int, duration_seconds: float) -> str:
    if duration_seconds <= 1:
        return "Low"
    rpm = (reps / duration_seconds) * 60.0
    if exercise == "jumping_jacks" or rpm >= 22:
        return "High"
    if rpm >= 10:
        return "Moderate"
    return "Low"


def generate_workout_summary(exercise: str, reps: int, incomplete: int, posture_score: float, recurring_errors: List[str]) -> str:
    label = exercise.replace("_", " ").title()
    parts = [f"Completed {reps} {label} reps with an average heuristic posture score of {posture_score:.0f}/100."]
    if incomplete > 0:
        parts.append(f"Detected {incomplete} incomplete repetition(s) — focus on controlled full range of motion.")
    if recurring_errors:
        parts.append(f"Primary form cue to focus on next session: {recurring_errors[0]}")
    else:
        parts.append("Consistent movement mechanics throughout the set.")
    return " ".join(parts)


def build_analytics_summary(sessions: List[WorkoutSession]) -> Dict[str, Any]:
    total_workouts = len(sessions)
    total_duration_sec = sum(s.duration_seconds for s in sessions)
    total_reps = sum(s.total_reps for s in sessions)
    total_incomplete = sum(s.incomplete_reps for s in sessions)
    total_cals = round(sum(s.estimated_calories for s in sessions), 1)

    avg_posture = round(sum(s.avg_posture_score for s in sessions) / total_workouts, 1) if total_workouts else 0.0
    avg_rep_dur = round(sum(s.avg_rep_duration for s in sessions) / total_workouts, 2) if total_workouts else 0.0
    denom = total_reps + total_incomplete
    avg_accuracy = round((total_reps / denom) * 100.0, 1) if denom > 0 else 100.0

    prs: Dict[str, int] = {}
    dist: Dict[str, int] = defaultdict(int)
    daily_dur: Dict[str, float] = defaultdict(float)
    daily_reps: Dict[str, int] = defaultdict(int)
    error_freq: Dict[str, int] = defaultdict(int)
    active_dates = set()

    for s in sessions:
        ex = s.exercise
        prs[ex] = max(prs.get(ex, 0), s.total_reps)
        dist[ex] += s.total_reps
        day_key = s.started_at.strftime("%Y-%m-%d")
        active_dates.add(s.started_at.date())
        daily_dur[day_key] += round(s.duration_seconds / 60.0, 1)
        daily_reps[day_key] += s.total_reps
        try:
            for err in json.loads(s.recurring_errors_json or "[]"):
                error_freq[err] += 1
        except json.JSONDecodeError:
            pass

    streak = 0
    cursor = datetime.utcnow().date()
    while cursor in active_dates:
        streak += 1
        cursor -= timedelta(days=1)

    posture_over_time = [
        {"date": s.started_at.strftime("%m-%d %H:%M"), "score": round(s.avg_posture_score, 1), "exercise": s.exercise}
        for s in sorted(sessions, key=lambda x: x.started_at)[-15:]
    ]

    insights: List[str] = []
    if not sessions:
        insights.append("Complete your first live workout to unlock personalized form insights.")
    else:
        if avg_posture >= 85:
            insights.append("Strong movement consistency — consider progressing difficulty or adding tempo pauses.")
        else:
            insights.append("Prioritize controlled tempo over speed to raise your average posture score above 85.")
        if error_freq:
            top_err = max(error_freq.items(), key=lambda x: x[1])[0]
            insights.append(f'Most frequent heuristic posture cue: "{top_err}"')

    return {
        "total_workouts": total_workouts,
        "total_duration_minutes": round(total_duration_sec / 60.0, 1),
        "total_reps": total_reps,
        "estimated_total_calories": total_cals,
        "avg_posture_score": avg_posture,
        "avg_accuracy": avg_accuracy,
        "avg_rep_duration": avg_rep_dur,
        "current_streak_days": streak,
        "personal_records": prs,
        "daily_duration": [{"date": k, "minutes": round(v, 1)} for k, v in sorted(daily_dur.items())[-7:]],
        "weekly_reps": [{"date": k, "reps": v} for k, v in sorted(daily_reps.items())[-7:]],
        "exercise_distribution": [{"name": k.replace("_", " ").title(), "value": v} for k, v in dist.items()],
        "posture_over_time": posture_over_time,
        "ai_insights": insights,
    }


def export_sessions_csv(sessions: List[WorkoutSession]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "id", "exercise", "started_at", "duration_seconds", "total_reps",
        "incomplete_reps", "avg_posture_score", "avg_rep_duration",
        "estimated_calories", "intensity", "ai_summary",
    ])
    for s in sessions:
        writer.writerow([
            s.id, s.exercise, s.started_at.isoformat(), s.duration_seconds,
            s.total_reps, s.incomplete_reps, s.avg_posture_score,
            s.avg_rep_duration, s.estimated_calories, s.intensity, s.ai_summary,
        ])
    return buf.getvalue()
