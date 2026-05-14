/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#1f2937",
        clinic: "#0f766e",
        signal: "#2563eb",
        amber: "#b45309"
      }
    }
  },
  plugins: []
};
