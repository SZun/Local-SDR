import adapter from '@sveltejs/adapter-static'
import { defineConfig } from 'vitest/config'
import { sveltekit } from '@sveltejs/kit/vite'
import tailwindcss from '@tailwindcss/vite'
export default defineConfig({
  define: { 'import.meta.env.VITE_API_URL': JSON.stringify(process.env.PUBLIC_API_URL ?? '') },
  optimizeDeps: {
    include: [
      'leaflet',
      'topojson-client',
      '@apollo/client/core',
      '@apollo/client/link/subscriptions',
      'graphql-ws',
      'apollo-runes',
    ],
  },
  plugins: [
    tailwindcss(),
    sveltekit({
      adapter: adapter(),
      paths: { base: (process.env.PUBLIC_BASE_PATH ?? '') as '' | `/${string}` },
    }),
  ],
  test: {
    include: ['tests/**/*.test.ts'],
    coverage: {
      include: ['src/lib/tuning.ts', 'src/lib/fallback.ts'],
      thresholds: { branches: 90 },
    },
  },
})
