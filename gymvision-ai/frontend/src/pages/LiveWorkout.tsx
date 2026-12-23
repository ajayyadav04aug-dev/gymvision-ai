import React, { useEffect, useRef, useState } from "react";
import {
  Camera,
  Play,
  Pause,
  RotateCcw,
  CheckCircle2,
  Maximize2,
  Minimize2,
  Download,
  AlertTriangle,
  Activity,
} from "lucide-react";
import { ExerciseKey, TelemetryFrame } from "../types";
import { api, WS_BASE } from "../services/api";

const EXERCISES: { key: ExerciseKey; label: string }[] = [
  { key: "squat", label: "Squat" },
  { key: "pushup", label: "Push-up" },
  { key: "bicep_curl", label: "Bicep Curl" },
  { key: "shoulder_press", label: "Shoulder Press" },
  { key: "lateral_raise", label: "Lateral Raise" },
  { key: "lunges", label: "Lunges" },
  { key: "jumping_jacks", label: "Jumping Jacks" },
  { key: "plank", label: "Plank" },
  { key: "deadlift", label: "Deadlift" },
];

export const LiveWorkout: React.FC<{ onSaved?: () => void }> = ({ onSaved }) => {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const captureCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const scoreSamples = useRef<number[]>([]);
  const romSamples = useRef<number[]>([]);

  const [exercise, setExercise] = useState<ExerciseKey>("squat");
  const [devices, setDevices] = useState<MediaDeviceInfo[]>([]);
  const [selectedDeviceId, setSelectedDeviceId] = useState<string>("");
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [wsConnected, setWsConnected] = useState(false);
  const [running, setRunning] = useState(false);
  const [paused, setPaused] = useState(false);
  const [elapsedSec, setElapsedSec] = useState(0);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saveBanner, setSaveBanner] = useState<string | null>(null);
  const [telemetry, setTelemetry] = useState<TelemetryFrame | null>(null);

  useEffect(() => {
    navigator.mediaDevices
      ?.enumerateDevices()
      .then((list) => {
        const cams = list.filter((d) => d.kind === "videoinput");
        setDevices(cams);
        if (cams.length > 0 && !selectedDeviceId) setSelectedDeviceId(cams[0].deviceId);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    let stream: MediaStream | null = null;
    const startCamera = async () => {
      try {
        setCameraError(null);
        stream = await navigator.mediaDevices.getUserMedia({
          video: {
            deviceId: selectedDeviceId ? { exact: selectedDeviceId } : undefined,
            width: { ideal: 640 },
            height: { ideal: 480 },
            facingMode: "user",
          },
          audio: false,
        });
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          await videoRef.current.play();
        }
      } catch (err: any) {
        setCameraError(
          err?.name === "NotAllowedError"
            ? "Camera permission denied. Allow webcam access in your browser settings (requires HTTPS or localhost)."
            : `Unable to initialize webcam: ${err?.message || "Unknown error"}`
        );
      }
    };
    startCamera();
    return () => {
      stream?.getTracks().forEach((t) => t.stop());
    };
  }, [selectedDeviceId]);

  useEffect(() => {
    const ws = new WebSocket(`${WS_BASE}/ws/workout`);
    wsRef.current = ws;

    ws.onopen = () => {
      setWsConnected(true);
      ws.send(JSON.stringify({ type: "config", exercise, show_trails: true, show_bbox: true }));
    };
    ws.onclose = () => setWsConnected(false);
    ws.onerror = () => setWsConnected(false);
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === "telemetry") {
        setTelemetry(data);
        if (data.detected && data.posture_score > 0) {
          scoreSamples.current.push(data.posture_score);
          if (data.rom_degrees > 0) romSamples.current.push(data.rom_degrees);
        }
      }
    };
    return () => ws.close();
  }, []);

  useEffect(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "config", exercise, show_trails: true, show_bbox: true }));
    }
  }, [exercise]);

  useEffect(() => {
    if (!running || paused) return;
    const id = window.setInterval(() => setElapsedSec((s) => s + 1), 1000);
    return () => clearInterval(id);
  }, [running, paused]);

  useEffect(() => {
    const interval = window.setInterval(() => {
      if (!running || paused || !videoRef.current || !captureCanvasRef.current) return;
      if (wsRef.current?.readyState !== WebSocket.OPEN) return;
      const video = videoRef.current;
      if (video.readyState < 2) return;

      const canvas = captureCanvasRef.current;
      canvas.width = 640;
      canvas.height = 480;
      const ctx = canvas.getContext("2d");
      if (!ctx) return;
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
      const image = canvas.toDataURL("image/jpeg", 0.65);
      wsRef.current.send(JSON.stringify({ type: "frame", image }));
    }, 66);
    return () => clearInterval(interval);
  }, [running, paused]);

  const handleReset = () => {
    setElapsedSec(0);
    scoreSamples.current = [];
    romSamples.current = [];
    setSaveBanner(null);
    wsRef.current?.send(JSON.stringify({ type: "reset" }));
  };

  const handleFinish = async () => {
    setRunning(false);
    setPaused(false);
    if (!telemetry) return;
    setSaving(true);
    try {
      const avgScore =
        scoreSamples.current.length > 0
          ? scoreSamples.current.reduce((a, b) => a + b, 0) / scoreSamples.current.length
          : telemetry.posture_score || 100;
      const avgRom =
        romSamples.current.length > 0
          ? romSamples.current.reduce((a, b) => a + b, 0) / romSamples.current.length
          : telemetry.rom_degrees || 0;
      const topErrors = Object.entries(telemetry.recurring_errors || {})
        .sort((a, b) => b[1] - a[1])
        .slice(0, 3)
        .map(([k]) => k);

      await api.saveWorkout({
        exercise,
        duration_seconds: Math.max(elapsedSec, 1),
        total_reps: telemetry.reps,
        incomplete_reps: telemetry.incomplete_reps,
        avg_posture_score: Number(avgScore.toFixed(1)),
        avg_rep_duration: telemetry.avg_rep_duration || 0,
        avg_rom: Number(avgRom.toFixed(1)),
        recurring_errors: topErrors,
      });
      setSaveBanner("Workout saved to history & analytics!");
      onSaved?.();
    } catch (e: any) {
      setSaveBanner(`Failed to save workout: ${e.message}`);
    } finally {
      setSaving(false);
    }
  };

  const handleScreenshot = () => {
    if (!telemetry?.annotated_image) return;
    const a = document.createElement("a");
    a.href = telemetry.annotated_image;
    a.download = `gymvision_${exercise}_${Date.now()}.jpg`;
    a.click();
  };

  const toggleFullscreen = () => {
    if (!document.fullscreenElement) {
      containerRef.current?.requestFullscreen();
      setIsFullscreen(true);
    } else {
      document.exitFullscreen();
      setIsFullscreen(false);
    }
  };

  const statusBadge =
    telemetry?.posture_status === "red"
      ? "bg-red-500/20 text-red-400 border-red-500/40"
      : telemetry?.posture_status === "yellow"
      ? "bg-amber-500/20 text-amber-300 border-amber-500/40"
      : "bg-emerald-500/20 text-emerald-300 border-emerald-500/40";

  const formatTime = (sec: number) =>
    `${String(Math.floor(sec / 60)).padStart(2, "0")}:${String(sec % 60).padStart(2, "0")}`;

  return (
    <div ref={containerRef} className="space-y-4">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-8 bg-slate-900/80 border border-slate-800 rounded-2xl p-3 relative overflow-hidden">
          <video ref={videoRef} className="hidden" playsInline muted />
          <canvas ref={captureCanvasRef} className="hidden" />

          {cameraError ? (
            <div className="aspect-video flex flex-col items-center justify-center text-center p-6 bg-slate-950 rounded-xl border border-red-500/30">
              <AlertTriangle className="w-10 h-10 text-red-400 mb-3" />
              <p className="text-red-300 font-medium">{cameraError}</p>
            </div>
          ) : (
            <div className="relative aspect-video bg-slate-950 rounded-xl overflow-hidden flex items-center justify-center">
              {telemetry?.annotated_image ? (
                <img src={telemetry.annotated_image} alt="GymVision AI live tracking" className="w-full h-full object-contain" />
              ) : (
                <div className="text-center text-slate-400 p-6">
                  <Camera className="w-12 h-12 mx-auto mb-3 text-cyan-400 opacity-80" />
                  <p className="font-medium text-slate-200">
                    Press <span className="text-emerald-400">Start Workout</span> to activate real-time skeleton & body contour tracking.
                  </p>
                  <p className="text-xs text-slate-500 mt-1">
                    Video is processed locally in RAM and never uploaded or stored.
                  </p>
                </div>
              )}

              <div className="absolute top-3 right-3 flex items-center gap-2">
                <span className={`px-2.5 py-1 rounded-full text-xs font-mono border ${wsConnected ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30" : "bg-red-500/15 text-red-300 border-red-500/30"}`}>
                  {wsConnected ? "AI ENGINE LIVE" : "BACKEND OFFLINE"}
                </span>
                <button onClick={toggleFullscreen} className="p-1.5 rounded-lg bg-slate-900/80 border border-slate-700 hover:border-cyan-400" title="Toggle Fullscreen">
                  {isFullscreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
                </button>
              </div>
            </div>
          )}
        </div>

        <div className="lg:col-span-4 space-y-3">
          <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 space-y-3">
            <div className="flex items-center justify-between">
              <label className="text-xs uppercase tracking-wider text-slate-400">Exercise</label>
              <span className="font-mono text-cyan-400 text-sm">{formatTime(elapsedSec)}</span>
            </div>
            <select
              value={exercise}
              onChange={(e) => setExercise(e.target.value as ExerciseKey)}
              className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-sm focus:border-cyan-400 outline-none"
            >
              {EXERCISES.map((ex) => (
                <option key={ex.key} value={ex.key}>{ex.label}</option>
              ))}
            </select>

            <div className="grid grid-cols-2 gap-3 pt-1">
              <div className="bg-slate-950 border border-slate-800 rounded-xl p-3">
                <div className="text-xs text-slate-400">Repetitions</div>
                <div className="text-3xl font-bold text-emerald-400 font-mono">{telemetry?.reps ?? 0}</div>
                <div className="text-[11px] text-slate-500">Incomplete: {telemetry?.incomplete_reps ?? 0}</div>
              </div>
              <div className="bg-slate-950 border border-slate-800 rounded-xl p-3">
                <div className="text-xs text-slate-400">Posture Score</div>
                <div className="text-3xl font-bold text-cyan-400 font-mono">{telemetry?.posture_score ?? 100}</div>
                <div className="text-[11px] text-slate-500 uppercase">Phase: {telemetry?.phase ?? "ready"}</div>
              </div>
            </div>
          </div>

          <div className={`border rounded-2xl p-4 ${statusBadge}`}>
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider mb-1">
              <Activity className="w-4 h-4" /> Posture Feedback (Heuristic)
            </div>
            <ul className="text-sm space-y-1">
              {(telemetry?.feedback || ["Ready when you are."]).map((msg, i) => (
                <li key={i}>• {msg}</li>
              ))}
            </ul>
            <p className="text-[10px] opacity-70 mt-2">
              Automated geometric feedback is for general fitness guidance and is not a medical assessment.
            </p>
          </div>

          <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4">
            <div className="text-xs uppercase tracking-wider text-slate-400 mb-2">Live Joint Angles (°)</div>
            <div className="grid grid-cols-3 gap-2 text-xs font-mono">
              {Object.entries(telemetry?.angles || {}).slice(0, 9).map(([k, v]) => (
                <div key={k} className="bg-slate-950 rounded-lg p-2 border border-slate-800">
                  <div className="text-[10px] text-slate-500 truncate">{k.replace("_", " ")}</div>
                  <div className="text-slate-100">{v}°</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          {!running ? (
            <button onClick={() => { setRunning(true); setPaused(false); }} className="flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold text-sm">
              <Play className="w-4 h-4" /> Start Workout
            </button>
          ) : (
            <button onClick={() => setPaused((p) => !p)} className="flex items-center gap-2 px-4 py-2 rounded-xl bg-amber-400 hover:bg-amber-300 text-slate-950 font-semibold text-sm">
              <Pause className="w-4 h-4" /> {paused ? "Resume" : "Pause"}
            </button>
          )}
          <button onClick={handleReset} className="flex items-center gap-2 px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-sm">
            <RotateCcw className="w-4 h-4" /> Reset
          </button>
          <button onClick={handleFinish} disabled={saving} className="flex items-center gap-2 px-4 py-2 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-sm disabled:opacity-50">
            <CheckCircle2 className="w-4 h-4" /> {saving ? "Saving..." : "Finish & Save"}
          </button>
          <button onClick={handleScreenshot} className="flex items-center gap-2 px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-sm">
            <Download className="w-4 h-4" /> Screenshot
          </button>
        </div>

        <div className="flex items-center gap-2">
          <Camera className="w-4 h-4 text-slate-400" />
          <select value={selectedDeviceId} onChange={(e) => setSelectedDeviceId(e.target.value)} className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-1.5 text-xs">
            {devices.length === 0 && <option value="">Default Camera</option>}
            {devices.map((d, i) => (
              <option key={d.deviceId} value={d.deviceId}>{d.label || `Camera ${i + 1}`}</option>
            ))}
          </select>
        </div>
      </div>

      {saveBanner && (
        <div className="p-3 rounded-xl bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-sm">
          {saveBanner}
        </div>
      )}
    </div>
  );
};
