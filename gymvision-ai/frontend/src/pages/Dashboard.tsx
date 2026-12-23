import React from "react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import { Flame, Timer, Repeat, Award, Sparkles } from "lucide-react";
import { AnalyticsSummary } from "../types";

const COLORS = ["#32ff78", "#00f0ff", "#a855f7", "#f59e0b", "#ef4444", "#3b82f6"];

export const Dashboard: React.FC<{ data: AnalyticsSummary | null }> = ({ data }) => {
  if (!data) {
    return <div className="text-slate-400 p-8">Loading workout analytics...</div>;
  }

  const stats = [
    { label: "Total Time", value: `${data.total_duration_minutes} min`, icon: Timer, color: "text-cyan-400" },
    { label: "Total Reps", value: String(data.total_reps), icon: Repeat, color: "text-emerald-400" },
    { label: "Est. Calories*", value: `${data.estimated_total_calories} kcal`, icon: Flame, color: "text-amber-400" },
    { label: "Avg Posture Score", value: `${data.avg_posture_score}/100`, icon: Award, color: "text-purple-400" },
  ];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((s) => (
          <div key={s.label} className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4">
            <div className="flex items-center justify-between text-slate-400 text-xs uppercase">
              <span>{s.label}</span>
              <s.icon className={`w-4 h-4 ${s.color}`} />
            </div>
            <div className="text-2xl font-bold mt-2 font-mono">{s.value}</div>
          </div>
        ))}
      </div>

      <div className="bg-slate-900/80 border border-cyan-500/30 rounded-2xl p-4">
        <div className="flex items-center gap-2 text-cyan-400 text-sm font-semibold mb-2">
          <Sparkles className="w-4 h-4" /> AI Workout Assistant Insights
        </div>
        <ul className="space-y-1 text-sm text-slate-300">
          {data.ai_insights.map((tip, idx) => (
            <li key={idx}>• {tip}</li>
          ))}
        </ul>
        <p className="text-[11px] text-slate-500 mt-2">
          *Calorie figures are MET-based estimates calculated from duration and profile weight, not direct physiological measurements.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 h-72">
          <h3 className="text-sm font-semibold mb-3">Weekly Repetition Count</h3>
          <ResponsiveContainer width="100%" height="85%">
            <BarChart data={data.weekly_reps}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="date" stroke="#64748b" fontSize={11} />
              <YAxis stroke="#64748b" fontSize={11} />
              <Tooltip contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155" }} />
              <Bar dataKey="reps" fill="#32ff78" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 h-72">
          <h3 className="text-sm font-semibold mb-3">Posture Score Over Time</h3>
          <ResponsiveContainer width="100%" height="85%">
            <LineChart data={data.posture_over_time}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="date" stroke="#64748b" fontSize={11} />
              <YAxis domain={[0, 100]} stroke="#64748b" fontSize={11} />
              <Tooltip contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155" }} />
              <Line type="monotone" dataKey="score" stroke="#00f0ff" strokeWidth={2.5} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 h-72">
          <h3 className="text-sm font-semibold mb-3">Daily Workout Duration (min)</h3>
          <ResponsiveContainer width="100%" height="85%">
            <BarChart data={data.daily_duration}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="date" stroke="#64748b" fontSize={11} />
              <YAxis stroke="#64748b" fontSize={11} />
              <Tooltip contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155" }} />
              <Bar dataKey="minutes" fill="#00f0ff" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 h-72">
          <h3 className="text-sm font-semibold mb-3">Exercise Distribution</h3>
          <ResponsiveContainer width="100%" height="85%">
            <PieChart>
              <Pie data={data.exercise_distribution} dataKey="value" nameKey="name" outerRadius={80} label>
                {data.exercise_distribution.map((_, idx) => (
                  <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155" }} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};
