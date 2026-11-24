import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    // dev: aponte PSIQUE_API para a API (ex.: túnel ssh para o servidor)
    proxy: { '/api': process.env.PSIQUE_API ?? 'http://localhost:8000' },
  },
})
