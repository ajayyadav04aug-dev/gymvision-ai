export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        neon: { green: "#32ff78", cyan: "#00f0ff" },
        surface: { 900: "#070b14", 800: "#0f172a", 700: "#1e293b" },
      },
    },
  },
  plugins: [],
};
