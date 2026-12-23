import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Activity, BarChart3, BookOpen, History, User, Dumbbell } from "lucide-react";
import { LiveWorkout } from "./pages/LiveWorkout";
import { Dashboard } from "./pages/Dashboard";
import { ExerciseLibrary } from "./pages/ExerciseLibrary";
import { WorkoutHistory } from "./pages/WorkoutHistory";
import { ProfileSettings } from "./pages/ProfileSettings";
import { api } from "./services/api";
import { AnalyticsSummary, WorkoutSession } from "./types";

type Tab = "live" | "dashboard" | "library" | "history" | "profile";

export default function App() {
  const [tab, setTab] = useState<Tab>("live");
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [workouts, setWorkouts] = useState<WorkoutSession[]>([]);

  const refreshData = () => {
    api.getAnalytics().then(setAnalytics).catch(() => {});
    api.getWorkouts().then(setWorkouts).catch(() => {});
  };

  useEffect(() => {
    refreshData();
  }, []);

  const navItems: { id: Tab; label: string; icon: any }[] = [
    { id: "live", label: "Live Workout", icon: Activity },
    { id: "dashboard", label: "Dashboard & Analytics", icon: BarChart3 },
    { id: "library", label: "Exercise Library", icon: BookOpen },
    { id: "history", label: "History & Export", icon: History },
    { id: "profile", label: "Profile & Settings", icon: User },
  ];

  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-slate-800/80 bg-slate-950/70 backdrop-blur sticky top-0 z-20">
        <div className="max-w-7xl mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-emerald-500/15 border border-emerald-500/40">
              <Dumbbell className="w-5 h-5 text-emerald-400" />
            </div>
            <div>
              <h1 className="font-bold tracking-tight text-lg leading-none">
                GymVision <span className="text-cyan-400">AI</span>
              </h1>
              <p className="text-[11px] text-slate-400">Real-Time Pose & Posture Intelligence</p>
            </div>
          </div>

          <nav className="flex flex-wrap gap-1.5">
            {navItems.map((item) => (
              <button
                key={item.id}
                onClick={() => setTab(item.id)}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-medium transition ${
                  tab === item.id
                    ? "bg-cyan-500/20 text-cyan-300 border border-cyan-500/40"
                    : "text-slate-400 hover:text-slate-100 hover:bg-slate-800/60"
                }`}
              >
                <item.icon className="w-3.5 h-3.5" /> {item.label}
              </button>
            ))}
          </nav>
        </div>
      </header>

      <main className="max-w-7xl w-full mx-auto px-4 py-6 flex-1">
        <motion.div key={tab} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.2 }}>
          {tab === "live" && <LiveWorkout onSaved={refreshData} />}
          {tab === "dashboard" && <Dashboard data={analytics} />}
          {tab === "library" && <ExerciseLibrary />}
          {tab === "history" && <WorkoutHistory sessions={workouts} onRefresh={refreshData} />}
          {tab === "profile" && <ProfileSettings />}
        </motion.div>
      </main>
    </div>
  );
}
