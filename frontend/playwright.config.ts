import { defineConfig } from '@playwright/test';

const externalWorkspace = process.env.PROCESSIQ_E2E_BASE_URL ?? process.env.PROCESSIQ_E2E_NATIVE_URL;

export default defineConfig({
  testDir: './tests',
  use: { baseURL: externalWorkspace ?? 'http://127.0.0.1:5173', screenshot: 'only-on-failure', trace: 'retain-on-failure' },
  webServer: externalWorkspace ? undefined : [
    {
      command: '../.venv/bin/uvicorn processiq.api:app --app-dir ../backend --host 127.0.0.1 --port 8000',
      url: 'http://127.0.0.1:8000/api/v1/readiness',
      reuseExistingServer: false,
    },
    {
      command: 'npm run build && npm run preview -- --port 5173 --strictPort',
      url: 'http://127.0.0.1:5173',
      reuseExistingServer: false,
    },
  ],
  projects: [
    { name: 'desktop', use: { viewport: { width: 1440, height: 1000 } } },
    { name: 'laptop', use: { viewport: { width: 1280, height: 800 } } },
    { name: 'tablet', use: { viewport: { width: 834, height: 1112 } } },
    { name: 'mobile', use: { viewport: { width: 390, height: 844 } } },
  ],
});
