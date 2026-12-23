import React from "react";

const LIBRARY = [
  { name: "Squat", muscles: "Quads, Glutes, Core", level: "Beginner", cue: "Hips below parallel, knees tracking over toes, neutral spine." },
  { name: "Push-up", muscles: "Chest, Triceps, Shoulders", level: "Beginner", cue: "Maintain a rigid shoulder-hip-ankle line; elbows ~45°." },
  { name: "Bicep Curl", muscles: "Biceps, Forearms", level: "Beginner", cue: "Pin elbows at your sides and avoid swinging your shoulders." },
  { name: "Shoulder Press", muscles: "Deltoids, Triceps", level: "Intermediate", cue: "Brace core, avoid lower-back arch, lock out overhead." },
  { name: "Lateral Raise", muscles: "Lateral Deltoids", level: "Beginner", cue: "Lift smoothly to shoulder height without torso momentum." },
  { name: "Lunges", muscles: "Quads, Glutes, Hamstrings", level: "Intermediate", cue: "Keep torso upright; lower back knee toward floor." },
  { name: "Jumping Jacks", muscles: "Full Body Cardio", level: "Beginner", cue: "Full overhead arm arc synchronized with wide stance." },
  { name: "Plank", muscles: "Core, Glutes, Shoulders", level: "Beginner", cue: "Keep hips level—neither sagging nor piking." },
  { name: "Deadlift", muscles: "Posterior Chain, Glutes", level: "Advanced", cue: "Hinge at hips with a flat back; drive through heels." },
];

export const ExerciseLibrary: React.FC = () => (
  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
    {LIBRARY.map((item) => (
      <div key={item.name} className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 space-y-2">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-lg text-slate-100">{item.name}</h3>
          <span className="text-xs px-2 py-0.5 rounded-full bg-cyan-500/15 text-cyan-300 border border-cyan-500/30">
            {item.level}
          </span>
        </div>
        <div className="text-xs text-emerald-400">Target: {item.muscles}</div>
        <p className="text-sm text-slate-300">{item.cue}</p>
      </div>
    ))}
  </div>
);
