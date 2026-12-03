import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// /api requests are proxied to the Django backend in development.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
