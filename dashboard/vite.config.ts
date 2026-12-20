import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// The page reads ../factory/status.json at build time, so allow the dev server to serve it.
export default defineConfig({ plugins: [react()], server: { fs: { allow: ['..'] } } });
