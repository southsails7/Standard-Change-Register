// Vite build, dev server and Vitest configuration.
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// In development the Vite server forwards /api to Flask, so the browser sees a
// single origin, exactly as in production (no CORS needed).
const FLASK_DEV_URL = "http://127.0.0.1:5000";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": FLASK_DEV_URL,
    },
  },
  build: {
    outDir: "dist",
    sourcemap: false,
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./tests/setup.ts"],
    include: ["tests/**/*.test.{ts,tsx}"],
    css: false,
  },
});
