import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { resolve } from 'node:path'
export default defineConfig({base:'/assets/smart_helpdesk/portal/',plugins:[react(),tailwindcss()],build:{outDir:resolve(__dirname,'../../apps/smart_helpdesk/smart_helpdesk/public/portal'),emptyOutDir:false,manifest:true,sourcemap:false}})
