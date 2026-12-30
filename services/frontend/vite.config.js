import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api/courses': 'http://127.0.0.1:8001', '/api/stats': 'http://127.0.0.1:8002' } }
});
