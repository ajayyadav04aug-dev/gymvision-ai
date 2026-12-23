export type ExerciseKey =
  | "squat"
  | "pushup"
  | "bicep_curl"
  | "shoulder_press"
  | "lateral_raise"
  | "lunges"
  | "jumping_jacks"
  | "plank"
  | "deadlift";

export interface TelemetryFrame {
  detected: boolean;
  fps: number;
  confidence: number;
  exercise: ExerciseKey;
  reps: number;
  incomplete_reps: number;
  phase: string;
  posture_score: number;
  posture_status: "green" | "yellow" | "red";
  feedback: string[];
  angles: Record<string, number>;
  rom_degrees: number;
  avg_rep_duration: number;
  hold_seconds: number;
  recurring_errors: Record<string, number>;
  annotated_image?: string;
}

export interface WorkoutSession {
  id: number;
  exercise: string;
  started_at: string;
  duration_seconds: number;
  total_reps: number;
  incomplete_reps: number;
  avg_posture_score: number;
  avg_rep_duration: number;
  avg_rom: number;
  estimated_calories: number;
  intensity: string;
  recurring_errors: string[];
  ai_summary: string;
}

export interface AnalyticsSummary {
  total_workouts: number;
  total_duration_minutes: number;
  total_reps: number;
  estimated_total_calories: number;
  avg_posture_score: number;
  avg_accuracy: number;
  avg_rep_duration: number;
  current_streak_days: number;
  personal_records: Record<string, number>;
  daily_duration: { date: string; minutes: number }[];
  weekly_reps: { date: string; reps: number }[];
  exercise_distribution: { name: string; value: number }[];
  posture_over_time: { date: string; score: number; exercise: string }[];
  ai_insights: string[];
}

export interface UserProfile {
  name: string;
  age: number;
  height_cm: number;
  weight_kg: number;
  fitness_goal: string;
  experience_level: string;
}
