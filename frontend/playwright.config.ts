import { defineConfig, devices } from '@playwright/test';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const python =
  process.env.GENOMELENS_TEST_PYTHON ||
  (process.platform === 'win32' ? path.join(root, '.venv/Scripts/python.exe') : 'python');
export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  timeout: 45000,
  expect: { timeout: 10000 },
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: 'http://127.0.0.1:8766',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    launchOptions: { executablePath: process.env.PLAYWRIGHT_EXECUTABLE_PATH || undefined },
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'], channel: process.env.PLAYWRIGHT_CHANNEL || undefined },
    },
  ],
  webServer: {
    command: `"${python}" -m uvicorn tests.browser_app:app --host 127.0.0.1 --port 8766 --no-access-log`,
    cwd: root,
    url: 'http://127.0.0.1:8766/api/health',
    reuseExistingServer: false,
    timeout: 60000,
    env: { HF_HUB_OFFLINE: '1', TRANSFORMERS_OFFLINE: '1' },
  },
});
