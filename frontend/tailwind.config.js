/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        forest: { 50: "#eff7f0", 100: "#dceede", 500: "#3d8b54", 600: "#2f7444", 700: "#255c37", 900: "#173d28" },
        ink: "#1d2b24",
      },
      fontFamily: { sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"] },
      boxShadow: { card: "0 2px 12px rgba(25, 55, 37, 0.045)" },
    },
  },
  plugins: [],
};
