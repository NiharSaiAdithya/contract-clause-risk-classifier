import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Lets a Cloudflare quick-tunnel (random *.trycloudflare.com subdomain each run, used for
    // on-demand live demo access -- see docs) reach the dev server despite Vite's default
    // DNS-rebinding protection, which otherwise rejects requests with an unrecognized Host header.
    allowedHosts: [".trycloudflare.com"],
  },
})
