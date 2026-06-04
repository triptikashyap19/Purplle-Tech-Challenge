/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        graphite: "#1a1a1f",
        emerald: { accent: "#10b981", glow: "#34d399" },
      },
    },
  },
  plugins: [],
};
