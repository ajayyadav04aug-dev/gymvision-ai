# GymVision AI — Real-Time Gym Exercise Tracking & Posture Analysis

Full-stack AI fitness platform using MediaPipe Pose + Person Segmentation, FastAPI WebSockets, React + TypeScript + Tailwind CSS, and SQLite.

## Quick Start (Windows 10/11)

### Backend
```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend
```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser, allow camera access, and click **Start Workout**.

## Deploy Online (Mobile-Ready HTTPS)
1. Deploy `backend/` on **Render** (Docker runtime).
2. Deploy `frontend/` on **Vercel** (Vite framework) with `VITE_API_URL` and `VITE_WS_URL` pointing to your Render URL.
