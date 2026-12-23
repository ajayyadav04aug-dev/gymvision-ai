import React from "react";
import { Download, Trash2 } from "lucide-react";
import { WorkoutSession } from "../types";
import { api } from "../services/api";

export const WorkoutHistory: React.FC<{
  sessions: WorkoutSession[];
  onRefresh: () => void;
}> = ({ sessions, onRefresh }) => {
  const handleDelete = async (id: number) => {
    await api.deleteWorkout(id);
    onRefresh();
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-semibold">Completed Workouts</h2>
        <div className="flex gap-2">
          <a href={api.exportCsvUrl} className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs">
            <Download className="w-3.5 h-3.5" /> Export CSV
          </a>
          <a href={api.exportJsonUrl} className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs">
            <Download className="w-3.5 h-3.5" /> Export JSON
          </a>
        </div>
      </div>

      {sessions.length === 0 ? (
        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-8 text-center text-slate-400">
          No workouts recorded yet. Start a live session to track your first set!
        </div>
      ) : (
        <div className="space-y-3">
          {sessions.map((s) => (
            <div key={s.id} className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-semibold capitalize">{s.exercise.replace("_", " ")}</span>
                  <span className="text-xs text-slate-500">{new Date(s.started_at).toLocaleString()}</span>
                </div>
                <p className="text-xs text-slate-400 mt-1">{s.ai_summary}</p>
              </div>
              <div className="flex items-center gap-4 text-xs font-mono">
                <span className="text-emerald-400">{s.total_reps} reps</span>
                <span className="text-cyan-400">{s.avg_posture_score}/100</span>
                <span className="text-amber-400">~{s.estimated_calories} kcal</span>
                <button onClick={() => handleDelete(s.id)} className="text-slate-500 hover:text-red-400">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
