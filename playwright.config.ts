import { defineConfig, devices } from '@playwright/test'

// CI diagnostic (temporary): proves whether this config loads during
// 'playwright install' and surfaces the runtime in check annotations.
if (process.env.GITHUB_ACTIONS === 'true') {
  console.log(`::notice title=playwright config loaded::node ${process.version} platform ${process.platform}/${process.arch}`)
}

export default defineConfig({
  testDir: './frontend/tests/e2e',
  timeout: 45_000,
  expect: {
    timeout: 8_000,
  },
  fullyParallel: false,
  retries: 0,
  reporter: [
    ['list'],
    ['html', { outputFolder: 'frontend/tests/e2e/artifacts/playwright-report', open: 'never' }],
  ],
  use: {
    baseURL: 'http://127.0.0.1:4173',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },
  webServer: {
    command: 'cd frontend && npm run build && npx vite preview --host 127.0.0.1 --port 4173',
    url: 'http://127.0.0.1:4173',
    reuseExistingServer: true,
    timeout: 120_000,
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
})
