import { defineConfig, devices } from '@playwright/test';

const base = process.env.E2E_ORIGIN ?? 'http://127.0.0.1:5173';
export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  forbidOnly: Boolean(process.env.CI),
  workers: 1,
  reporter: 'list',
  use: { baseURL: base, trace: 'retain-on-failure', screenshot: 'only-on-failure' },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'],
    channel: process.env.PLAYWRIGHT_CHANNEL || undefined } }],
  webServer: process.env.E2E_ORIGIN ? undefined : {
    command: 'npm run dev', url: base, reuseExistingServer: !process.env.CI,
  },
});
