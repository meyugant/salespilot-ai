import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Dev server proxies /api calls to the FastAPI backend so the frontend
// can just call fetch("/api/...") without hardcoding a host:port, and
// without CORS issues during local development.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
});
