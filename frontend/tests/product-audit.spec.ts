import { AxeBuilder } from '@axe-core/playwright';
import { expect, test } from '@playwright/test';
import { mkdir, writeFile } from 'node:fs/promises';

const views = [
  ['Command Center', 'Observed item spans'],
  ['Process Intelligence', 'Directly-follows network'],
  ['Transactions', 'Purchase-order items'],
  ['Compliance & Risk', 'Evidence review queue'],
  ['Workflow Automation', 'Workflow queue'],
  ['Knowledge Intelligence', 'Document library'],
  ['AI Investigation', 'New investigation'],
  ['Agent Operations', 'Run history'],
  ['Evaluation & LLMOps', 'Recorded evaluation runs'],
  ['Administration', 'Runtime readiness'],
];

test('audit all views in both themes', async ({ page }, info) => {
  const email = process.env.PROCESSIQ_E2E_ADMIN;
  const password = process.env.PROCESSIQ_E2E_PASSWORD;
  test.skip(process.env.PROCESSIQ_E2E_AUDIT !== '1' || !email || !password,
    'Requires the product audit flag and a disposable administrator account');
  test.setTimeout(150_000);
  const directory = process.env.PROCESSIQ_QA_DIR ?? 'test-results/product-audit';
  await mkdir(directory, { recursive: true });
  await page.goto('/');
  await page.getByRole('button', { name: 'Knowledge Intelligence', exact: true }).click();
  await page.getByLabel('Email').fill(email!);
  await page.getByLabel('Password').fill(password!);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Document library' })).toBeVisible();

  const findings = [];
  for (const theme of ['light', 'dark']) {
    if (theme === 'dark') await page.getByRole('button', { name: 'Use dark theme' }).click();
    for (const [view, panel] of views) {
      await page.getByRole('button', { name: view, exact: true }).click();
      await expect(page.getByRole('heading', { level: 1, name: view })).toBeVisible();
      await expect(page.getByRole('heading', { name: panel, exact: true })).toBeVisible();
      await expect(page.getByText('Checking session…')).toHaveCount(0);
      await page.evaluate(() => window.scrollTo(0, 0));
      const slug = view.toLowerCase().replaceAll(/[^a-z]+/g, '-');
      await page.screenshot({ path: `${directory}/${info.project.name}-${slug}-${theme}.png`, fullPage: true,
        animations: 'disabled' });
      const score = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze();
      const pageScrollsHorizontally = await page.evaluate(() =>
        document.documentElement.scrollWidth > document.documentElement.clientWidth + 1);
      findings.push({ view, theme, pageScrollsHorizontally, violations: score.violations.map(item => ({
        rule: item.id, elements: item.nodes.map(node => node.target),
      })) });
    }
  }
  await writeFile(`${directory}/${info.project.name}-axe.json`, JSON.stringify(findings, null, 2) + '\n');
  expect(findings.filter(row => row.violations.length)).toEqual([]);
  expect(findings.filter(row => row.pageScrollsHorizontally)).toEqual([]);
});
