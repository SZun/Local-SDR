import { defineConfig } from '@playwright/test'
const baseURL = 'http://127.0.0.1:5186'
export default defineConfig({
  testDir: 'e2e',
  use: { baseURL, actionTimeout: 4000, channel: process.env.BROWSER_CHANNEL },
  webServer: {
    // Build once so the first browser doesn't wait for Vite to compile on demand.
    command: process.env.CI
      ? 'pnpm build && pnpm preview --host 127.0.0.1 --port 5186 --strictPort'
      : 'pnpm dev --host 127.0.0.1 --port 5186 --strictPort --bypass-lock',
    url: baseURL,
    env: { PUBLIC_BASE_PATH: '', PUBLIC_API_URL: 'http://127.0.0.1:8000/graphql' },
  },
})
