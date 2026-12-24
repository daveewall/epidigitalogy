/**
 * Shared test setup for `make verify`.
 *
 * - `diag` (automatic): records browser console errors/warnings, uncaught page
 *   errors and failed HTTP requests for every test and writes them to
 *   artifacts/console/<test>.txt, so the agent can read exactly what the browser saw.
 * - `shot(page, id, name)`: full-page screenshot to artifacts/screenshots/<id>-<name>.png
 * - `loginViaApi(page)`: gets a token from the backend and puts it in localStorage
 *   before the app loads, so screens behind auth can be checked directly.
 */
import { test as base, expect, Page } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';
import { ADMIN } from './expected';

export const ARTIFACTS = process.env.ARTIFACTS_DIR || path.resolve(__dirname, '..', '..', 'artifacts');
export const API_URL = process.env.API_URL || 'http://127.0.0.1:8000';

export type Diag = {
  consoleErrors: string[];
  consoleWarnings: string[];
  pageErrors: string[];
  failedRequests: string[];
};

export const test = base.extend<{ diag: Diag }>({
  diag: [
    async ({ page }, use, testInfo) => {
      const d: Diag = { consoleErrors: [], consoleWarnings: [], pageErrors: [], failedRequests: [] };
      page.on('console', (msg) => {
        const where = msg.location()?.url ? ` (${msg.location().url}:${msg.location().lineNumber})` : '';
        // A missing favicon is noise, not an app bug.
        if (msg.type() === 'error' && !where.includes('favicon.ico')) d.consoleErrors.push(msg.text() + where);
        if (msg.type() === 'warning') d.consoleWarnings.push(msg.text() + where);
      });
      page.on('pageerror', (err) => d.pageErrors.push(`${err.name}: ${err.message}\n${err.stack ?? ''}`));
      page.on('requestfailed', (req) =>
        d.failedRequests.push(`${req.method()} ${req.url()} -> ${req.failure()?.errorText}`),
      );
      page.on('response', async (res) => {
        if (res.status() >= 400 && !res.url().includes('/sockjs-node') && !res.url().endsWith('favicon.ico')) {
          let body = '';
          try {
            body = (await res.text()).slice(0, 300);
          } catch {}
          d.failedRequests.push(`${res.request().method()} ${res.url()} -> HTTP ${res.status()} ${body}`);
        }
      });

      await use(d);

      const slug = testInfo.title.replace(/[^\w]+/g, '-').replace(/^-|-$/g, '').slice(0, 80);
      const dir = path.join(ARTIFACTS, 'console');
      fs.mkdirSync(dir, { recursive: true });
      const section = (t: string, xs: string[]) => `## ${t} (${xs.length})\n${xs.join('\n') || '(none)'}\n`;
      fs.writeFileSync(
        path.join(dir, `${slug}.txt`),
        [
          `# ${testInfo.title}  [${testInfo.status}]`,
          section('Uncaught page errors', d.pageErrors),
          section('Console errors', d.consoleErrors),
          section('Failed or 4xx/5xx requests', d.failedRequests),
          section('Console warnings', d.consoleWarnings),
        ].join('\n'),
      );
    },
    { auto: true },
  ],
});

export { expect };

export async function shot(page: Page, id: string, name: string) {
  const dir = path.join(ARTIFACTS, 'screenshots');
  fs.mkdirSync(dir, { recursive: true });
  await page.screenshot({ path: path.join(dir, `${id}-${name}.png`), fullPage: true });
}

export async function loginViaApi(page: Page) {
  const res = await page.request.post(`${API_URL}/api/auth/token`, { data: ADMIN });
  if (!res.ok()) return; // the login check (A1) reports this; other screens still get looked at
  const { access_token } = await res.json();
  await page.addInitScript((t) => window.localStorage.setItem('token', t), access_token);
}

/** Wait until the screen has stopped showing its "Loading ..." placeholder. */
export async function settle(page: Page) {
  await page.waitForLoadState('networkidle').catch(() => {});
  await expect(page.locator('.loading')).toHaveCount(0, { timeout: 15_000 });
}

/** Text of the CRA dev-server error overlay, if it is showing. */
export async function errorOverlay(page: Page): Promise<string | null> {
  const frame = page.locator('iframe#webpack-dev-server-client-overlay');
  if ((await frame.count()) === 0 || !(await frame.isVisible())) return null;
  return (await frame.contentFrame().locator('body').innerText()).slice(0, 2000);
}
