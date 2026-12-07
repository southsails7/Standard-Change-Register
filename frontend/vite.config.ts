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
    // Tests that type whole forms take ~4 s with coverage instrumentation, and
    // CI runners are slower again; 5 s (the default) made them flaky.
    testTimeout: 15_000,
    // `npm run test:coverage`: the same 80% gate as the back end (CI fails
    // below it). json-summary feeds the README coverage table.
    coverage: {
      provider: "v8",
      include: ["src/**/*.{ts,tsx}"],
      exclude: ["src/main.tsx", "src/vite-env.d.ts"],
      reporter: ["text-summary", "html", "json-summary"],
      reportsDirectory: "coverage",
      thresholds: { lines: 80, statements: 80, functions: 80, branches: 80 },
    },
  },
});
