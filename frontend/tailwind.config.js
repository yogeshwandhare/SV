/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        void: "#070B12",
        panel: "#0D1420",
        edge: "#1B2A3A",
        cyan: {
          DEFAULT: "#22D3EE",
          soft: "#67E8F9",
        },
        teal: {
          DEFAULT: "#14B8A6",
        },
        amber: {
          DEFAULT: "#F59E0B",
        },
        alert: {
          DEFAULT: "#EF4444",
          soft: "#FCA5A5",
        },
        ink: {
          DEFAULT: "#E6EEF5",
          muted: "#7E93A7",
        },
      },
      fontFamily: {
        display: ["'Space Grotesk'", "sans-serif"],
        body: ["'Inter'", "sans-serif"],
        mono: ["'JetBrains Mono'", "monospace"],
      },
      keyframes: {
        scan: {
          "0%": { transform: "translateY(-100%)" },
          "100%": { transform: "translateY(100%)" },
        },
        pulseRing: {
          "0%": { boxShadow: "0 0 0 0 rgba(34,211,238,0.45)" },
          "100%": { boxShadow: "0 0 0 10px rgba(34,211,238,0)" },
        },
      },
      animation: {
        scan: "scan 2.4s linear infinite",
        pulseRing: "pulseRing 1.6s ease-out infinite",
      },
    },
  },
  plugins: [],
};
