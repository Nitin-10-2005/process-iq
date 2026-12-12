import { AxeBuilder } from '@axe-core/playwright';
import { expect, test } from '@playwright/test';

test('command center and process graph pass WCAG checks in both themes', async ({ page }, info) => {
  await page.goto('/');
  await expect(page.getByText('SYNTHETIC FIXTURE')).toBeVisible();
  for (const theme of ['light', 'dark']) {
    if (theme === 'dark') await page.getByRole('button', { name: 'Use dark theme' }).click();
    for (const view of ['Command Center', 'Process Intelligence']) {
      await page.getByRole('button', { name: view, exact: true }).click();
      await expect(page.getByRole('heading', { level: 1, name: view })).toBeVisible();
      const scan = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze();
      expect(scan.violations.map(item => ({ id: item.id, nodes: item.nodes.map(node => node.target) }))).toEqual([]);
      await page.screenshot({
        path: `test-results/${info.project.name}-${view.toLowerCase().replaceAll(' ', '-')}-${theme}.png`,
        fullPage: true,
      });
    }
  }
});

test('keyboard can open and dismiss the transaction timeline', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Transactions', exact: true }).click();
  const item = page.getByRole('button', { name: 'DEMO-0001', exact: true });
  await item.focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('dialog')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Close timeline' })).toBeFocused();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toHaveCount(0);
  await expect(item).toBeFocused();
});
