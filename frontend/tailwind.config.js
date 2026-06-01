/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: "#6C63FF",
        dark: "#0F0F1A",
        card: "#1A1A2E",
        surface: "#16213E",
      },
    },
  },
  plugins: [],
};
