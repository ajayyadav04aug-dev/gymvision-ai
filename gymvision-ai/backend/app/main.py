import base64
import json
import logging
import os
from typing import List

import cv2
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.database.db import init_db, get_db, WorkoutSession, UserProfile
from app.models.schemas import (
    UserProfileSchema,
    WorkoutCreateSchema,
    WorkoutResponseSchema,
    AnalyticsSummarySchema,
)
from app.pose.tracker import PoseVisionTracker
from app.exercises.analyzers import create_analyzer, EXERCISE_REGISTRY
from app.analytics.engine import (
    estimate_calories,
    classify_intensity,
    generate_workout_summary,
    build_analytics_summary,
    export_sessions_csv,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("gymvision")

app = FastAPI(title="GymVision AI API", version="1.0.0")

ALLOWED_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in ALLOWED_ORIGINS] + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    logger.info("GymVision AI database initialized.")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "exercises": list(EXERCISE_REGISTRY.keys())}


@app.get("/api/profile", response_model=UserProfileSchema)
def get_profile(db: Session = Depends(get_db)):
    profile = db.query(UserProfile).first()
    if not profile:
        profile = UserProfile()
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@app.put("/api/profile", response_model=UserProfileSchema)
def update_profile(payload: UserProfileSchema, db: Session = Depends(get_db)):
    profile = db.query(UserProfile).first()
    if not profile:
        profile = UserProfile()
        db.add(profile)
    for k, v in payload.model_dump().items():
        setattr(profile, k, v)
    db.commit()
    db.refresh(profile)
    return profile


@app.post("/api/workouts", response_model=WorkoutResponseSchema)
def save_workout(payload: WorkoutCreateSchema, db: Session = Depends(get_db)):
    profile = db.query(UserProfile).first()
    weight_kg = profile.weight_kg if profile else 72.0
    cals = estimate_calories(payload.exercise, payload.duration_seconds, weight_kg)
    intensity = classify_intensity(payload.exercise, payload.total_reps, payload.duration_seconds)
    summary = generate_workout_summary(
        payload.exercise,
        payload.total_reps,
        payload.incomplete_reps,
        payload.avg_posture_score,
        payload.recurring_errors,
    )

    session = WorkoutSession(
        exercise=payload.exercise,
        duration_seconds=payload.duration_seconds,
        total_reps=payload.total_reps,
        incomplete_reps=payload.incomplete_reps,
        avg_posture_score=payload.avg_posture_score,
        avg_rep_duration=payload.avg_rep_duration,
        avg_rom=payload.avg_rom,
        estimated_calories=cals,
        intensity=intensity,
        recurring_errors_json=json.dumps(payload.recurring_errors),
        ai_summary=summary,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return _serialize_session(session)


@app.get("/api/workouts", response_model=List[WorkoutResponseSchema])
def list_workouts(db: Session = Depends(get_db)):
    sessions = db.query(WorkoutSession).order_by(WorkoutSession.started_at.desc()).all()
    return [_serialize_session(s) for s in sessions]


@app.delete("/api/workouts/{workout_id}")
def delete_workout(workout_id: int, db: Session = Depends(get_db)):
    session = db.query(WorkoutSession).filter(WorkoutSession.id == workout_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Workout not found")
    db.delete(session)
    db.commit()
    return {"deleted": workout_id}


@app.get("/api/analytics", response_model=AnalyticsSummarySchema)
def get_analytics(db: Session = Depends(get_db)):
    sessions = db.query(WorkoutSession).all()
    return build_analytics_summary(sessions)


@app.get("/api/export/csv")
def export_csv(db: Session = Depends(get_db)):
    sessions = db.query(WorkoutSession).order_by(WorkoutSession.started_at.desc()).all()
    csv_text = export_sessions_csv(sessions)
    return PlainTextResponse(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=gymvision_workouts.csv"},
    )


@app.get("/api/export/json")
def export_json(db: Session = Depends(get_db)):
    sessions = db.query(WorkoutSession).order_by(WorkoutSession.started_at.desc()).all()
    return [_serialize_session(s).model_dump(mode="json") for s in sessions]


def _serialize_session(s: WorkoutSession) -> WorkoutResponseSchema:
    return WorkoutResponseSchema(
        id=s.id,
        exercise=s.exercise,
        started_at=s.started_at,
        duration_seconds=s.duration_seconds,
        total_reps=s.total_reps,
        incomplete_reps=s.incomplete_reps,
        avg_posture_score=s.avg_posture_score,
        avg_rep_duration=s.avg_rep_duration,
        avg_rom=s.avg_rom,
        estimated_calories=s.estimated_calories,
        intensity=s.intensity,
        recurring_errors=json.loads(s.recurring_errors_json or "[]"),
        ai_summary=s.ai_summary or "",
    )


@app.websocket("/ws/workout")
async def workout_ws(websocket: WebSocket):
    await websocket.accept()
    tracker = PoseVisionTracker(show_trails=True, show_bbox=True)
    analyzer = create_analyzer("squat")
    last_status = "green"

    try:
        while True:
            raw_msg = await websocket.receive_text()
            msg = json.loads(raw_msg)
            msg_type = msg.get("type", "frame")

            if msg_type == "config":
                ex = msg.get("exercise", "squat")
                analyzer = create_analyzer(ex)
                tracker.show_trails = bool(msg.get("show_trails", True))
                tracker.show_bbox = bool(msg.get("show_bbox", True))
                await websocket.send_text(json.dumps({"type": "config_ack", "exercise": analyzer.name}))
                continue

            if msg_type == "reset":
                analyzer.reset()
                tracker.trail_history.clear()
                await websocket.send_text(json.dumps({"type": "reset_ack"}))
                continue

            if msg_type == "frame":
                b64 = msg.get("image", "")
                if "," in b64:
                    b64 = b64.split(",", 1)[1]
                jpg_bytes = base64.b64decode(b64)
                np_arr = np.frombuffer(jpg_bytes, dtype=np.uint8)
                frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
                if frame is None:
                    continue

                pose_out = tracker.process_frame(frame, posture_status=last_status)
                telemetry = {
                    "type": "telemetry",
                    "detected": pose_out["detected"],
                    "fps": pose_out["fps"],
                    "confidence": pose_out["confidence"],
                    "angles": pose_out["angles"],
                    "landmarks": pose_out.get("landmark_list", []),
                }

                if pose_out["detected"] and pose_out["landmarks"] is not None:
                    fb = analyzer.update(pose_out["landmarks"], pose_out["angles"])
                    last_status = fb.posture_status
                    telemetry.update({
                        "exercise": fb.exercise,
                        "reps": fb.reps,
                        "incomplete_reps": fb.incomplete_reps,
                        "phase": fb.phase,
                        "posture_score": fb.posture_score,
                        "posture_status": fb.posture_status,
                        "feedback": fb.feedback_messages,
                        "rom_degrees": fb.rom_degrees,
                        "avg_rep_duration": fb.avg_rep_duration,
                        "hold_seconds": fb.hold_seconds,
                        "recurring_errors": fb.recurring_errors,
                    })
                else:
                    telemetry.update({
                        "exercise": analyzer.name,
                        "reps": analyzer.reps,
                        "incomplete_reps": analyzer.incomplete_reps,
                        "phase": "no_body_detected",
                        "posture_score": 0,
                        "posture_status": "yellow",
                        "feedback": ["Step back so your full body is visible in frame."],
                        "rom_degrees": 0,
                        "avg_rep_duration": 0,
                        "hold_seconds": analyzer.hold_seconds,
                        "recurring_errors": analyzer.error_counts,
                    })

                ok, enc = cv2.imencode(".jpg", pose_out["annotated_frame"], [int(cv2.IMWRITE_JPEG_QUALITY), 72])
                if ok:
                    telemetry["annotated_image"] = "data:image/jpeg;base64," + base64.b64encode(enc.tobytes()).decode("ascii")

                await websocket.send_text(json.dumps(telemetry))
    except WebSocketDisconnect:
        logger.info("Workout WebSocket disconnected cleanly.")
    except Exception as exc:
        logger.exception("WebSocket processing error: %s", exc)
    finally:
        tracker.close()
