from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_and_workout_lifecycle():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert "squat" in res.json()["exercises"]

    create = client.post("/api/workouts", json={
        "exercise": "squat",
        "duration_seconds": 90,
        "total_reps": 15,
        "incomplete_reps": 1,
        "avg_posture_score": 88.5,
        "avg_rep_duration": 2.4,
        "avg_rom": 82.0,
        "recurring_errors": ["Go deeper."],
    })
    assert create.status_code == 200
    workout_id = create.json()["id"]

    analytics = client.get("/api/analytics")
    assert analytics.status_code == 200
    assert analytics.json()["total_reps"] >= 15

    csv_res = client.get("/api/export/csv")
    assert csv_res.status_code == 200
    assert "squat" in csv_res.text

    del_res = client.delete(f"/api/workouts/{workout_id}")
    assert del_res.status_code == 200
