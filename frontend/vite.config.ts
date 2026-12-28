import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const apiPaths = [
  "/health",
  "/ready",
  "/auth",
  "/organizations",
  "/documents",
  "/search",
  "/chat",
  "/ingestion",
  "/metrics",
];

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: Object.fromEntries(
      apiPaths.map((path) => [path, "http://127.0.0.1:8000"]),
    ),
  },
});
