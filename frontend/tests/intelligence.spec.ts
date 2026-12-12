import { expect, test } from '@playwright/test';

test('authenticated workspace views expose knowledge, run history, evaluations and administration', async ({ page }, info) => {
  const email = process.env.PROCESSIQ_E2E_ADMIN;
  const password = process.env.PROCESSIQ_E2E_PASSWORD;
  test.skip(!email || !password, 'Requires a fixture administrator in a disposable ProcessIQ database');
  await page.goto('/');
  await page.getByRole('button', { name: 'Knowledge Intelligence' }).click();
  await page.getByLabel('Email').fill(email!);
  await page.getByLabel('Password').fill(password!);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Document library' })).toBeVisible();

  for (const [view, heading] of [
    ['Knowledge Intelligence', 'Search policy passages'],
    ['AI Investigation', 'New investigation'],
    ['Agent Operations', 'Run history'],
    ['Evaluation & LLMOps', 'Recorded evaluation runs'],
    ['Administration', 'Runtime readiness'],
  ]) {
    await page.getByRole('button', { name: view, exact: true }).click();
    await expect(page.getByRole('heading', { name: heading })).toBeVisible();
    if (view === 'Administration') await expect(page.getByRole('heading', { name: 'Recent audit events' })).toBeVisible();
    await page.screenshot({ path: `test-results/${info.project.name}-${heading.toLowerCase().replaceAll(' ', '-')}-light.png`, fullPage: true });
    await page.getByRole('button', { name: 'Use dark theme' }).click();
    await page.screenshot({ path: `test-results/${info.project.name}-${heading.toLowerCase().replaceAll(' ', '-')}-dark.png`, fullPage: true });
    await page.getByRole('button', { name: 'Use light theme' }).click();
  }
});
