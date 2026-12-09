import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { resolve } from 'node:path'

export default defineConfig({
  base: '/assets/shd_platform/console/',
  plugins: [react(), tailwindcss()],
  build: {
    outDir: resolve(__dirname, '../../apps/shd_platform/shd_platform/public/console'),
    emptyOutDir: true,
    manifest: true,
    sourcemap: false,
  },
})
