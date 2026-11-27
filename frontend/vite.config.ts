import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:5005',
        changeOrigin: true,
      },
      '/stream/video': { // Add specific proxy for video streaming
        target: 'http://127.0.0.1:5005',
        changeOrigin: true,
      }
    }
  },
  optimizeDeps: {
    include: ['@supabase/auth-helpers-react'],
    exclude: ['lucide-react'],
  },
  resolve: {
    alias: {
      '@': '/Users/mac/project6/frontend/src',
    },
  },
});
