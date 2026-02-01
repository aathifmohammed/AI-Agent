// vite.config.js
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // Proxy all requests starting with /api → to your FastAPI backend
      '/api': {
        target: 'http://localhost:8000',   // or 'http://127.0.0.1:8000'
        changeOrigin: true,
        // Optional: remove /api prefix if your backend routes don't have it
        // rewrite: (path) => path.replace(/^\/api/, '')
      }
    }
  }
})