import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#f4f4f1",
        surface: "#ffffff",
        subtle: "#eef0ec",
        selected: "#e6f2ef",
        ink: "#111827",
        secondary: "#344054",
        muted: "#5b6675",
        line: "#d7dcd6",
        "line-strong": "#b8c0ba",
        navy: "#16324f",
        "navy-hover": "#10263c",
        "navy-soft": "#e8eef4",
        accent: "#0f766e",
        "accent-soft": "#e6f2ef",
        success: "#166534",
        "success-soft": "#e8f3ec",
        "success-line": "#a7c9b2",
        warning: "#92400e",
        "warning-soft": "#fbf0dd",
        "warning-line": "#e3c58f",
        danger: "#b42318",
        "danger-soft": "#fdecea",
        "danger-line": "#efb3ad",
      },
      boxShadow: {
        card: "0 1px 2px rgba(17, 24, 39, 0.05)",
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "Consolas", "monospace"],
      },
    },
  },
  plugins: [],
} satisfies Config;
