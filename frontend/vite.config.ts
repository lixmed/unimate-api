import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  // The deployed backend accepts requests from http://localhost:3000.
  server: { port: 3000, strictPort: true },
  build: {
    outDir: 'dist',
  },
});
