import {defineConfig} from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
export default defineConfig({plugins:[react(),tailwindcss()],base:'/assets/smart_helpdesk/tech/',build:{manifest:true,outDir:'../../apps/smart_helpdesk/smart_helpdesk/public/tech',emptyOutDir:false}})
