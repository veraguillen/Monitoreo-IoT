import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,  
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
  preview: {
    port: parseInt(process.env.PORT || '8000'),
    host: true,
    strictPort: true,
    allowedHosts: [
      'pharmawatch-production.up.railway.app',
      '.railway.app',
      'localhost',
    ],
  },
  build: {
    outDir: 'dist',
    assetsDir: 'assets',
    sourcemap: true, 
    manifest: true,
    target: 'es2015',
    minify: 'esbuild',
    chunkSizeWarningLimit: 800,
    reportCompressedSize: false,
    emptyOutDir: true,
    rollupOptions: {
      output: {

        manualChunks: {
          'react-vendor': [
            'react',
            'react-dom',
            'react-router-dom',
            'scheduler',
            'react/jsx-runtime',
          ],
          vendor: [
            '@tanstack/react-query',
            'axios',
            'recharts',
            'zustand',
            'date-fns',
            '@radix-ui/react-alert-dialog',
            '@radix-ui/react-dropdown-menu',
            '@radix-ui/react-slot',
            'lucide-react',
            'class-variance-authority',
            'clsx',
            'tailwind-merge',
          ],
        },
        entryFileNames: 'assets/[name].[hash].js',
        chunkFileNames: 'assets/[name].[hash].js',
        assetFileNames: 'assets/[name].[hash].[ext]',
      },
      treeshake: true,
    },
  },
  optimizeDeps: {
    include: [
      'react',
      'react-dom',
      'react-router-dom',
      'scheduler',
      '@tanstack/react-query',
      'axios',
      'recharts',
      'zustand',
      'date-fns',
    ],
  },
  esbuild: {
    logOverride: { 'this-is-undefined-in-esm': 'silent' },
    legalComments: 'none',
    target: 'es2015',
  },
});