/** @type {import('tailwindcss').Config} */

const animate = require("tailwindcss-animate");
const wonjourneyPreset = require("./tailwind-presets/wonjourney.preset.cjs");

module.exports = {
  darkMode: ["class"],

  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
    "./src/styles/**/*.css",
  ],

  presets: [wonjourneyPreset],

  theme: {
    extend: {
      colors: {
        background: "var(--background)",
        foreground: "var(--foreground)",
        card: "var(--card)",
        "card-foreground": "var(--card-foreground)",
        border: "var(--border)",
        input: "var(--input)",
        ring: "var(--ring)",
      },

      fontFamily: {
        sans: ["Noto Sans KR", "Wooridaum"],
        wooridaum: ["Wooridaum"],
        noto: ["Noto Sans KR"],
      },

      borderRadius: wonjourneyPreset.theme.extend.borderRadius,
      boxShadow: wonjourneyPreset.theme.extend.boxShadow,

      keyframes: {
        "accordion-down": {
          from: { height: "0" },
          to: { height: "var(--radix-accordion-content-height)" },
        },

        "accordion-up": {
          from: { height: "var(--radix-accordion-content-height)" },
          to: { height: "0" },
        },
      },

      animation: {
        "accordion-down": "accordion-down 0.2s ease-out",
        "accordion-up": "accordion-up 0.2s ease-out",
      },
    },
  },

  plugins: [animate],
};
