/// <reference types="vite/client" />

import { AnalyticsSummary, UserProfile, WorkoutSession } from "../types";

export const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";
export const WS_BASE =
  import.meta.env.VITE_WS_URL || API_BASE.replace(/^http/, "ws");

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) throw new Error(`API error ${res.status}: ${await res.text()}`);
  return res.json();
}

export const api = {
  getAnalytics: () => request<AnalyticsSummary>("/api/analytics"),
  getWorkouts: () => request<WorkoutSession[]>("/api/workouts"),
  saveWorkout: (payload: {
    exercise: string;
    duration_seconds: number;
    total_reps: number;
    incomplete_reps: number;
    avg_posture_score: number;
    avg_rep_duration: number;
    avg_rom: number;
    recurring_errors: string[];
  }) =>
    request<WorkoutSession>("/api/workouts", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  deleteWorkout: (id: number) =>
    request(`/api/workouts/${id}`, { method: "DELETE" }),
  getProfile: () => request<UserProfile>("/api/profile"),
  updateProfile: (profile: UserProfile) =>
    request<UserProfile>("/api/profile", {
      method: "PUT",
      body: JSON.stringify(profile),
    }),
  exportCsvUrl: `${API_BASE}/api/export/csv`,
  exportJsonUrl: `${API_BASE}/api/export/json`,
};
