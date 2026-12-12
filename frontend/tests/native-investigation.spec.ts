import { expect, test } from '@playwright/test';

test('native Ollama supplies analytical and cited evidence to human review', async ({ browser }, info) => {
  const baseURL = process.env.PROCESSIQ_E2E_NATIVE_URL;
  const password = process.env.PROCESSIQ_E2E_PASSWORD;
  const analystEmail = process.env.PROCESSIQ_E2E_ANALYST;
  const managerEmail = process.env.PROCESSIQ_E2E_MANAGER;
  const adminEmail = process.env.PROCESSIQ_E2E_ADMIN;
  test.skip(info.project.name !== 'desktop' || !baseURL || !password || !analystEmail || !managerEmail || !adminEmail,
    'Requires a configured native Ollama workspace with disposable fixture accounts');
  test.setTimeout(200_000);

  const pages = await Promise.all(Array.from({ length: 3 }, () => browser.newPage({ baseURL })));
  const [administrator, analyst, manager] = pages;
  async function signIn(page: typeof analyst, view: string, email: string) {
    await page.goto('/');
    await page.getByRole('button', { name: view, exact: true }).click();
    await page.getByLabel('Email').fill(email);
    await page.getByLabel('Password').fill(password!);
    await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  }

  try {
    await signIn(administrator, 'Knowledge Intelligence', adminEmail!);
    const source = administrator.getByRole('button', { name: /Fictional Invoice Intake/ }).first();
    await expect(source.or(administrator.getByText('No indexed documents.'))).toBeVisible();
    if (!await source.isVisible()) {
      await administrator.getByLabel('Title').fill('Fictional Invoice Intake');
      await administrator.getByLabel('PDF, Markdown or text file').setInputFiles('../corpus/invoices-and-matching.md');
      await administrator.getByLabel('Share with analysts and managers').check();
      await administrator.getByRole('button', { name: 'Index document', exact: true }).click();
      await expect(source).toBeVisible();
    }

    await signIn(analyst, 'AI Investigation', analystEmail!);
    await analyst.getByLabel('Investigation question').fill(
      'Get the timeline for DEMO-0001. What does fictional invoice intake policy say about receipt references?',
    );
    await analyst.getByRole('button', { name: 'Start investigation' }).click();
    await expect(analyst.getByRole('heading', { name: 'Evidence and findings' })).toBeVisible();
    await expect(analyst.getByRole('list', { name: 'Execution events' }).getByText('running', { exact: true })).toBeVisible();
    await expect(analyst.getByRole('button', { name: 'Draft a workflow' })).toBeVisible({ timeout: 155_000 });
    await expect(analyst.getByRole('heading', { name: 'evidence-a · case timeline' })).toBeVisible();
    await analyst.getByRole('button', { name: /Fictional Invoice Intake · Intake standard operating procedure/ }).first().click();
    await expect(analyst.locator('blockquote').filter({ hasText: 'Preserve receipt references' })).toBeVisible();
    await analyst.screenshot({ path: 'test-results/native-investigation-evidence.png', fullPage: true });

    await analyst.getByRole('button', { name: 'Draft a workflow' }).click();
    await analyst.getByLabel('Template').selectOption('evidence');
    const proposal = `Review cited receipt evidence ${crypto.randomUUID()}`;
    await analyst.getByLabel('Proposed investigation').fill(proposal);
    await analyst.getByRole('button', { name: 'Save draft' }).click();
    const draft = analyst.getByRole('article').filter({ hasText: proposal });
    await draft.getByRole('button', { name: 'Submit for approval' }).click();
    await expect(draft.getByText('Pending approval', { exact: true })).toBeVisible();

    await signIn(manager, 'Workflow Automation', managerEmail!);
    const review = manager.getByRole('article').filter({ hasText: proposal });
    await review.getByText('Frozen item evidence').click();
    await review.getByRole('button', { name: 'Review linked investigation' }).click();
    await expect(review.getByRole('heading', { name: 'evidence-a · case timeline' })).toBeVisible();
    await review.getByRole('button', { name: 'Approve', exact: true }).click();
    await review.getByRole('button', { name: 'Run simulation' }).click();
    await expect(review.getByText('Simulated', { exact: true })).toBeVisible();
    await manager.reload();
    await manager.getByRole('button', { name: 'Workflow Automation', exact: true }).click();
    const persisted = manager.getByRole('article').filter({ hasText: proposal });
    await expect(persisted.getByText('Simulated', { exact: true })).toBeVisible();
  } finally {
    await Promise.all(pages.map(page => page.close()));
  }
});
