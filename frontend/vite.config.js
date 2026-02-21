/**
 * vite.config.js
 * ──────────────
 * Vite build configuration for the CV Analyzer frontend.
 *
 * Key settings:
 *   • server.proxy  — forwards /api/* to Flask during development so
 *                     you never hit CORS issues locally. The frontend
 *                     calls /api/analyze and Vite proxies it to :5000.
 *   • build.outDir  — output lands in dist/ (standard, ignored by git)
 */

import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],

  server: {
    port: 5173,   // default Vite port
    proxy: {
      // Any request from the frontend starting with /api or /health
      // is forwarded to the Flask backend during `npm run dev`.
      // This means you can use "/api/analyze" in api.js instead of
      // hardcoding "http://localhost:5000/api/analyze".
      "/api": {
        target: "http://localhost:5000",
        changeOrigin: true,
      },
      "/health": {
        target: "http://localhost:5000",
        changeOrigin: true,
      },
    },
  },

  build: {
    outDir: "dist",
    sourcemap: true,   // useful for debugging production builds
  },
});