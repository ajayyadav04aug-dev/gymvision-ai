import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, Float, String, DateTime, Text, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./gymvision.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), default="Athlete")
    age = Column(Integer, default=26)
    height_cm = Column(Float, default=175.0)
    weight_kg = Column(Float, default=72.0)
    fitness_goal = Column(String(50), default="Strength Training")
    experience_level = Column(String(30), default="Intermediate")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class WorkoutSession(Base):
    __tablename__ = "workout_sessions"

    id = Column(Integer, primary_key=True, index=True)
    exercise = Column(String(50), index=True, nullable=False)
    started_at = Column(DateTime, default=datetime.utcnow)
    duration_seconds = Column(Float, default=0.0)
    total_reps = Column(Integer, default=0)
    incomplete_reps = Column(Integer, default=0)
    avg_posture_score = Column(Float, default=100.0)
    avg_rep_duration = Column(Float, default=0.0)
    avg_rom = Column(Float, default=0.0)
    estimated_calories = Column(Float, default=0.0)
    intensity = Column(String(20), default="Moderate")
    recurring_errors_json = Column(Text, default="[]")
    ai_summary = Column(Text, default="")

    rep_logs = relationship("RepLog", back_populates="session", cascade="all, delete-orphan")


class RepLog(Base):
    __tablename__ = "rep_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("workout_sessions.id"), nullable=False)
    rep_number = Column(Integer, nullable=False)
    duration_seconds = Column(Float, default=0.0)
    rom_degrees = Column(Float, default=0.0)
    posture_score = Column(Float, default=100.0)
    feedback = Column(String(255), default="")

    session = relationship("WorkoutSession", back_populates="rep_logs")


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(UserProfile).first() is None:
            db.add(UserProfile())
            db.commit()
    finally:
        db.close()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
