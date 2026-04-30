import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#f6f7fb",
        surface: "#ffffff",
        border: "#e5e8ef",
        ink: "#1d2433",
        muted: "#6b7280",
        primary: { DEFAULT: "#4f46e5", hover: "#4338ca" },
        success: { DEFAULT: "#16a34a", hover: "#15803d" },
        danger: { DEFAULT: "#dc2626", hover: "#b91c1c" },
        warning: { DEFAULT: "#d97706", hover: "#b45309" },
      },
      boxShadow: {
        soft: "0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04)",
        lg2: "0 10px 25px rgba(15, 23, 42, 0.08)",
      },
      keyframes: {
        slideIn: {
          from: { opacity: "0", transform: "translateY(8px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: { slideIn: "slideIn 0.2s ease-out" },
    },
  },
  plugins: [],
} satisfies Config;
