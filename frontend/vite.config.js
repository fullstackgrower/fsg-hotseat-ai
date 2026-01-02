import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';
// Backend URL - use 'backend' service name in Docker, 'localhost' for local dev
var backendHost = process.env.VITE_BACKEND_HOST || 'localhost';
var backendUrl = "http://".concat(backendHost, ":8000");
var _wsBackendUrl = "ws://".concat(backendHost, ":8000");
// https://vitejs.dev/config/
export default defineConfig({
    plugins: [react()],
    resolve: {
        alias: {
            '@': path.resolve(__dirname, './src'),
            '@components': path.resolve(__dirname, './src/components'),
            '@pages': path.resolve(__dirname, './src/pages'),
            '@hooks': path.resolve(__dirname, './src/hooks'),
            '@services': path.resolve(__dirname, './src/services'),
            '@utils': path.resolve(__dirname, './src/utils'),
            '@styles': path.resolve(__dirname, './src/styles'),
        },
    },
    server: {
        port: 5173,
        proxy: {
            '/api': {
                target: backendUrl,
                changeOrigin: true,
                ws: true, // Enable WebSocket proxying for /api/v1/ws/* endpoints
            },
        },
    },
    build: {
        outDir: 'dist',
        sourcemap: false,
        minify: 'terser',
        rollupOptions: {
            output: {
                manualChunks: {
                    vendor: ['react', 'react-dom', 'react-router-dom'],
                    state: ['zustand'],
                },
            },
        },
    },
});
