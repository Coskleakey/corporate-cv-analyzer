/**
 * tailwind.config.js
 * ──────────────────
 * Tailwind CSS configuration.
 *
 * CVAnalyzer.jsx uses inline styles rather than Tailwind utility classes,
 * so Tailwind's main role here is the base reset (via index.css @tailwind base).
 * If you refactor components to use className utilities, extend the theme here.
 */

/** @type {import('tailwindcss').Config} */
export default {
  // Only scan files that actually use Tailwind classes.
  // Keeps the production CSS bundle as small as possible.
  content: [
    "./index.html",
    "./src/**/*.{js,jsx,ts,tsx}",
  ],

  theme: {
    extend: {
      // Design tokens matching the CVAnalyzer.jsx colour palette.
      // Use these if you add Tailwind className-based components later.
      colors: {
        brand: {
          dark:    "#111827",   // header, hero background
          accent:  "#6366f1",   // indigo — links, action verb chips
          success: "#16a34a",   // green  — matched keywords, impact
          warning: "#d97706",   // amber  — mid-range scores
          danger:  "#dc2626",   // red    — low scores, weaknesses
        },
      },
      fontFamily: {
        sans: ["DM Sans", "Helvetica Neue", "Arial", "sans-serif"],
        mono: ["DM Mono", "ui-monospace", "monospace"],
      },
    },
  },

  plugins: [],
};