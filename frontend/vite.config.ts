import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    strictPort: true,
    proxy: { '/api': process.env.VITE_API_TARGET ?? 'http://127.0.0.1:8000' },
  },
  test: { include: ['src/**/*.test.ts'] },
  build: {
    rollupOptions: {
      output: { manualChunks: { calendar: ['@fullcalendar/react', '@fullcalendar/daygrid',
        '@fullcalendar/timegrid', '@fullcalendar/luxon3'], charts: ['recharts'] } },
    },
  },
});
