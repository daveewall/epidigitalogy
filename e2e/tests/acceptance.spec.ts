/**
 * Automated half of ACCEPTANCE.md. Each test title starts with the item's ID.
 * Screenshots land in artifacts/screenshots/<ID>-<name>.png whether the check
 * passes or not, so the screen can always be looked at.
 */
import { test, expect, shot, loginViaApi, settle, errorOverlay } from './fixtures';
import { SEED, ADMIN, SCREENS } from './expected';

const DEFENDER = /microsoft[_ ]defender/i;
const BITDEFENDER = /bitdefender/i;

test('[A0] Every screen loads with no browser errors, failed API calls or error overlay', async ({ page, diag }) => {
  await loginViaApi(page);
  const problems: string[] = [];
  for (const s of SCREENS) {
    const before = {
      p: diag.pageErrors.length,
      c: diag.consoleErrors.length,
      r: diag.failedRequests.length,
    };
    await page.goto(s.path);
    await settle(page).catch(() => {});
    await shot(page, 'A0', s.name);
    const overlay = await errorOverlay(page);
    if (overlay) problems.push(`${s.path}: dev-server error overlay:\n${overlay}`);
    for (const e of diag.pageErrors.slice(before.p)) problems.push(`${s.path}: uncaught error: ${e.split('\n')[0]}`);
    for (const e of diag.consoleErrors.slice(before.c)) problems.push(`${s.path}: console error: ${e.slice(0, 300)}`);
    for (const e of diag.failedRequests.slice(before.r)) problems.push(`${s.path}: ${e}`);
  }
  expect(problems, problems.join('\n')).toEqual([]);
});

test('[A1] Login: admin/admin signs in and lands on the dashboard; a wrong password shows an error', async ({ page }) => {
  await page.goto('/login');
  await expect(page.getByRole('heading', { name: /login/i })).toBeVisible();
  await shot(page, 'A1', 'login-form');

  await page.getByLabel(/username/i).fill(ADMIN.username);
  await page.getByLabel(/password/i).fill('wrong-password');
  await page.getByRole('button', { name: /log ?in/i }).click();
  await expect(page.getByText(/invalid username or password/i)).toBeVisible();
  await shot(page, 'A1', 'login-wrong-password');

  await page.getByLabel(/password/i).fill(ADMIN.password);
  await page.getByRole('button', { name: /log ?in/i }).click();
  await page.waitForURL((u) => u.pathname === '/', { timeout: 15_000 });
  expect(await page.evaluate(() => localStorage.getItem('token')), 'token stored after login').toBeTruthy();
  await settle(page).catch(() => {});
  await shot(page, 'A1', 'after-login');
});

test('[A2] Dashboard: totals match the data and both charts render', async ({ page }) => {
  await loginViaApi(page);
  await page.goto('/');
  await settle(page).catch(() => {});
  await shot(page, 'A2', 'dashboard');

  await expect(page.getByRole('heading', { name: 'Security Monitoring Dashboard' })).toBeVisible();
  await expect(page.getByText(/failed to load/i)).toHaveCount(0);

  const stat = (label: string) =>
    page.locator('.stat-card', { has: page.getByText(label, { exact: true }) }).locator('.stat-number');
  await expect(stat('Total Events')).toHaveText(String(SEED.totalEvents));
  await expect(stat('Data Sources')).toHaveText(String(SEED.sources));

  await expect(page.locator('.recharts-wrapper')).toHaveCount(2);
  await expect(page.getByText(DEFENDER).first()).toBeVisible();
  await expect(page.getByText(BITDEFENDER).first()).toBeVisible();
});

test('[A3] Events: lists Defender and Bitdefender events with time, source, type and severity; filters work', async ({ page }) => {
  await loginViaApi(page);
  await page.goto('/events');
  await settle(page).catch(() => {});
  await shot(page, 'A3', 'events-all');

  await expect(page.getByRole('heading', { name: 'Security Events' })).toBeVisible();
  await expect(page.getByText(/failed to load/i)).toHaveCount(0);
  const rows = page.locator('table.data-table tbody tr');
  await expect(rows).toHaveCount(SEED.totalEvents);
  await expect(page.locator('tbody').getByText(DEFENDER).first()).toBeVisible();
  await expect(page.locator('tbody').getByText(BITDEFENDER).first()).toBeVisible();
  await expect(page.getByText('Invalid Date')).toHaveCount(0);

  await page.locator('select').first().selectOption({ label: 'Bitdefender' });
  await expect(rows).toHaveCount(SEED.bitdefenderEvents);
  await shot(page, 'A3', 'events-bitdefender');
  for (const t of await rows.locator('td:nth-child(2)').allInnerTexts()) expect(t).toMatch(BITDEFENDER);

  await page.locator('select').first().selectOption({ label: 'All Sources' });
  await page.locator('select').nth(1).selectOption({ label: 'Critical' });
  await expect(rows).toHaveCount(SEED.criticalEvents);
  await shot(page, 'A3', 'events-critical');
});

test('[A4] Hosts: lists every host with hostname, Bitdefender ID, IP and status; search narrows it', async ({ page }) => {
  await loginViaApi(page);
  await page.goto('/hosts');
  await settle(page).catch(() => {});
  await shot(page, 'A4', 'hosts-all');

  await expect(page.getByRole('heading', { name: 'Managed Hosts' })).toBeVisible();
  await expect(page.getByText(/failed to load/i)).toHaveCount(0);
  const rows = page.locator('table.data-table tbody tr');
  await expect(rows).toHaveCount(SEED.hosts);
  await expect(page.getByRole('cell', { name: SEED.sampleHostname, exact: true })).toBeVisible();
  await expect(page.getByRole('cell', { name: SEED.sampleBitdefenderId, exact: true })).toBeVisible();
  await expect(page.getByText('Invalid Date')).toHaveCount(0);

  await page.getByPlaceholder(/search hosts/i).fill('DESKTOP');
  await expect(rows).toHaveCount(SEED.hostsMatchingDesktop);
  await shot(page, 'A4', 'hosts-search');
});

test('[A5] Groups: shows the default groups', async ({ page }) => {
  await loginViaApi(page);
  await page.goto('/groups');
  await settle(page).catch(() => {});
  await shot(page, 'A5', 'groups');

  await expect(page.getByRole('heading', { name: 'Event Groups' })).toBeVisible();
  await expect(page.getByText(/failed to load/i)).toHaveCount(0);
  for (const g of SEED.defaultGroups) {
    await expect(page.locator('tbody').getByText(g, { exact: true })).toBeVisible();
  }
});
