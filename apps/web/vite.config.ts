import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const API_ORIGIN = "http://127.0.0.1:9350";

export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api/chat/v1": { target: API_ORIGIN, ws: true } } },
});
