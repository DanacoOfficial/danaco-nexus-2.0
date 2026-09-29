import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { resolve } from 'node:path';

export default defineConfig({
  plugins: [react()],
  resolve: {
    // Galeria testuje źródła pakietów (bez kroku budowy), tak jak testy jednostkowe.
    alias: {
      '@nexus/lit': resolve(import.meta.dirname, '../../packages/lit/src/index.ts'),
      '@nexus/react': resolve(import.meta.dirname, '../../packages/react/src/index.ts'),
    },
  },
  build: {
    rollupOptions: {
      input: {
        lit: resolve(import.meta.dirname, 'lit.html'),
        react: resolve(import.meta.dirname, 'react.html'),
      },
    },
  },
  server: { port: 5199, strictPort: true },
  preview: { port: 5199, strictPort: true },
});
