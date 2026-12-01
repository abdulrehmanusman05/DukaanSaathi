import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      '/health': 'http://127.0.0.1:8080',
      '/chat': 'http://127.0.0.1:8080',
      '/api': 'http://127.0.0.1:8080'
    }
  }
})
