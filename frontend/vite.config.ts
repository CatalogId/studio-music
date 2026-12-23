import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Base './' allows deployment to GitHub Pages under any repo subpath
export default defineConfig({
  plugins: [react()],
  base: './',
})
