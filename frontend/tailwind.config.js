/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        ink: "#10212b",
        mist: "#f3f6f8",
        ember: "#ff7a45",
        lagoon: "#1e8ea0",
        pine: "#0d5d56",
        sand: "#f7efe5"
      },
      boxShadow: {
        soft: "0 18px 55px rgba(16, 33, 43, 0.12)"
      }
    }
  },
  plugins: []
};
