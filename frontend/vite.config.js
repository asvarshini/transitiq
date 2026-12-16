import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Backend address used by the dev/preview proxy. Override with the TIQ_API_TARGET
// environment variable if the backend runs on another port (default 127.0.0.1:8000).
const apiTarget = process.env.TIQ_API_TARGET || 'http://127.0.0.1:8000';
const proxy = {
  '/api': { target: apiTarget, changeOrigin: true },
  '/uploads': { target: apiTarget, changeOrigin: true },
};

export default defineConfig({
  plugins: [react()],
  server: {
    host: '127.0.0.1',
    port: 5173,
    proxy,
  },
  preview: {
    host: '127.0.0.1',
    port: 4173,
    proxy,
  },
});
