import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Django corre en :8000 durante el desarrollo; `HOUND_API_TARGET` cambia el destino si ese
// puerto está ocupado. Con este proxy el navegador habla siempre con el mismo origen.
const DJANGO = process.env.HOUND_API_TARGET ?? "http://127.0.0.1:8000";

const proxy = {
  "/api": DJANGO,
  "/admin": DJANGO,
  "/static": DJANGO,
  "/estado": DJANGO,
};

export default defineConfig({
  plugins: [react()],
  // La CSP de nginx solo permite fuentes del propio origen, así que ningún recurso se incrusta.
  build: { assetsInlineLimit: 0 },
  server: { proxy },
  preview: { proxy },
});
