/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        display: ["Space Grotesk", "Inter", "sans-serif"],
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
      colors: {
        obsidian: "#05060f",
        navy: "#0a0d1e",
        shield: {
          violet: "#7c3aed",
          cyan: "#22d3ee",
          blue: "#3b82f6",
          emerald: "#22c55e",
          orange: "#f97316",
          red: "#ef4444",
          magenta: "#ec4899",
        },
      },
      boxShadow: {
        glow: "0 0 30px rgba(124, 58, 237, 0.25), 0 0 60px rgba(34, 211, 238, 0.12)",
        "glow-cyan": "0 0 24px rgba(34, 211, 238, 0.35)",
      },
    },
  },
  plugins: [],
};
