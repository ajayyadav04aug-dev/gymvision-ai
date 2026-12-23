import React, { useEffect, useState } from "react";
import { UserProfile } from "../types";
import { api } from "../services/api";

export const ProfileSettings: React.FC = () => {
  const [profile, setProfile] = useState<UserProfile>({
    name: "Athlete",
    age: 26,
    height_cm: 175,
    weight_kg: 72,
    fitness_goal: "Strength Training",
    experience_level: "Intermediate",
  });
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api.getProfile().then(setProfile).catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.updateProfile(profile);
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  return (
    <form onSubmit={handleSubmit} className="max-w-xl bg-slate-900/80 border border-slate-800 rounded-2xl p-6 space-y-4">
      <h2 className="text-lg font-semibold">Personal Fitness Profile</h2>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <label className="text-xs space-y-1">
          <span className="text-slate-400">Name</span>
          <input className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-sm" value={profile.name} onChange={(e) => setProfile({ ...profile, name: e.target.value })} />
        </label>
        <label className="text-xs space-y-1">
          <span className="text-slate-400">Age</span>
          <input type="number" className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-sm" value={profile.age} onChange={(e) => setProfile({ ...profile, age: Number(e.target.value) })} />
        </label>
        <label className="text-xs space-y-1">
          <span className="text-slate-400">Height (cm)</span>
          <input type="number" className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-sm" value={profile.height_cm} onChange={(e) => setProfile({ ...profile, height_cm: Number(e.target.value) })} />
        </label>
        <label className="text-xs space-y-1">
          <span className="text-slate-400">Weight (kg)</span>
          <input type="number" className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-sm" value={profile.weight_kg} onChange={(e) => setProfile({ ...profile, weight_kg: Number(e.target.value) })} />
        </label>
        <label className="text-xs space-y-1">
          <span className="text-slate-400">Fitness Goal</span>
          <select className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-sm" value={profile.fitness_goal} onChange={(e) => setProfile({ ...profile, fitness_goal: e.target.value })}>
            <option>Strength Training</option>
            <option>Fat Loss</option>
            <option>General Fitness</option>
          </select>
        </label>
        <label className="text-xs space-y-1">
          <span className="text-slate-400">Experience</span>
          <select className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-sm" value={profile.experience_level} onChange={(e) => setProfile({ ...profile, experience_level: e.target.value })}>
            <option>Beginner</option>
            <option>Intermediate</option>
            <option>Advanced</option>
          </select>
        </label>
      </div>
      <button type="submit" className="px-5 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold text-sm">
        Save Profile
      </button>
      {saved && <span className="ml-3 text-xs text-emerald-400">Saved!</span>}
    </form>
  );
};
