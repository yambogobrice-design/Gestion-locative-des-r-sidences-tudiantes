import type { NextConfig } from "next";

// Adresse de l'API ResiGest (FastAPI). Les appels du navigateur vers /api/v1 sont relayés
// par Next.js : une seule origine, donc pas de réglage CORS à prévoir.
const API_RESIGEST = process.env.RESIGEST_API_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  /* config options here */
  cacheComponents: true,
  // Permet d'ouvrir le serveur de dev via l'adresse réseau de la machine (pas seulement localhost)
  // et via un tunnel ngrok pour les tests à distance (sous-domaine différent à chaque lancement).
  allowedDevOrigins: ["192.168.2.41", "*.ngrok-free.dev", "*.ngrok-free.app", "*.ngrok.app", "*.ngrok.io"],
  partialPrefetching: true,
  async rewrites() {
    return [{ source: "/api/v1/:chemin*", destination: `${API_RESIGEST}/api/v1/:chemin*` }];
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
