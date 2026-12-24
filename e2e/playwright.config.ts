import { defineConfig, devices } from '@playwright/test';
import * as path from 'path';

const ARTIFACTS = process.env.ARTIFACTS_DIR || path.resolve(__dirname, '..', 'artifacts');

// If Playwright's own Chromium isn't installed (e.g. an offline sandbox that
// only has a system Chrome/Chromium), point CHROMIUM_PATH at that binary.
const executablePath = process.env.CHROMIUM_PATH || undefined;

export default defineConfig({
  testDir: './tests',
  outputDir: path.join(ARTIFACTS, 'test-results'),
  timeout: 45_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [
    ['list'],
    ['html', { outputFolder: path.join(ARTIFACTS, 'playwright-report'), open: 'never' }],
    ['./acceptance-reporter.ts', { outputDir: ARTIFACTS }],
  ],
  use: {
    baseURL: process.env.BASE_URL || 'http://127.0.0.1:3000',
    headless: true,
    viewport: { width: 1440, height: 900 },
    screenshot: 'only-on-failure',
    trace: 'retain-on-failure',
    launchOptions: executablePath ? { executablePath } : {},
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } } }],
});
