import {test,expect} from '@playwright/test';

test('protected views use a dedicated sign-in and retain a valid session after reload', async ({ page }) => {
  const email = process.env.PROCESSIQ_E2E_ANALYST;
  const password = process.env.PROCESSIQ_E2E_PASSWORD;
  test.skip(!email || !password, 'Requires a disposable analyst account');
  await page.goto('/?view=evaluation');
  await expect(page.getByRole('heading', { name: 'Sign in to access the workspace' })).toBeVisible();
  await expect(page.getByRole('navigation', { name: 'Main navigation' })).toHaveCount(0);
  await page.getByLabel('Email').fill(email!);
  await page.getByLabel('Password').fill(password!);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Recorded evaluation runs' })).toBeVisible();
  await page.reload();
  await expect(page.getByRole('heading', { name: 'Recorded evaluation runs' })).toBeVisible();
  await page.getByRole('button', { name: 'Administration', exact: true }).click();
  await expect(page.getByText('Administrator access required.')).toBeVisible();
  await page.getByRole('button', { name: 'Evaluation & LLMOps', exact: true }).click();
  await page.context().clearCookies();
  await page.reload();
  await expect(page.getByRole('heading', { name: 'Sign in to access the workspace' })).toBeVisible();
});

test('analytics, search, timeline, risk and theme work against the real API',async({page},testInfo)=>{
 await page.goto('/');
 await expect(page.getByText('SYNTHETIC FIXTURE')).toBeVisible();
 await expect(page.getByText('36',{exact:true})).toBeVisible();
 await page.screenshot({path:`test-results/${testInfo.project.name}-command-center.png`,fullPage:true});
 await page.getByRole('button',{name:'Transactions',exact:true}).click();
 await page.getByRole('textbox',{name:'Search case ID'}).fill('DEMO-0001');
 await expect(page.getByText('1 matching items')).toBeVisible();
 await page.getByRole('button',{name:'DEMO-0001',exact:true}).click();
 await expect(page.getByRole('dialog')).toBeVisible();
 await expect(page.getByRole('dialog').getByRole('heading',{name:'Create Purchase Order Item'})).toBeVisible();
 await page.getByRole('button',{name:'Close timeline'}).click();
 await page.getByRole('button',{name:'Compliance & Risk',exact:true}).click();
 await expect(page.getByText('10 deterministic screening findings')).toBeVisible();
 await page.getByRole('button',{name:'Use dark theme'}).click();
 await expect(page.locator('html')).toHaveAttribute('data-theme','dark');
 await page.getByRole('button',{name:'Process Intelligence',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Directly-follows network'})).toBeVisible();
  await page.getByLabel('Minimum transitions').selectOption('25');
  const transitions = page.getByRole('region', { name: 'Process transition table' });
  await expect(transitions.getByRole('row')).toHaveCount(4);
  await page.getByLabel('Focus activity').selectOption('Clear Invoice');
  await expect(transitions.getByRole('row')).toHaveCount(2);
 await page.screenshot({path:`test-results/${testInfo.project.name}-process-dark.png`,fullPage:true});
 await page.getByRole('button',{name:'Open related transactions'}).click();
 await expect(page.getByRole('button',{name:'Clear activity filter'})).toHaveText(/Clear Invoice/);
 await page.getByRole('button',{name:'Observed span'}).click();
 await expect(page.getByRole('columnheader',{name:'Observed span'})).toHaveAttribute('aria-sort','descending');
});

test('an analyst submits a proposal and a separate manager runs its simulation', async ({ browser }, testInfo) => {
  const email = process.env.PROCESSIQ_E2E_ANALYST;
  const reviewerEmail = process.env.PROCESSIQ_E2E_MANAGER;
  const password = process.env.PROCESSIQ_E2E_PASSWORD;
  test.skip(!email || !reviewerEmail || !password,
    'Requires two fixture accounts in a disposable ProcessIQ database');
  const analyst = await browser.newPage(testInfo.project.use);
  const manager = await browser.newPage(testInfo.project.use);

  async function signIn(page: typeof analyst, account: string) {
    await page.goto('/');
    await page.getByRole('button', { name: 'Workflow Automation' }).click();
    await page.getByLabel('Email').fill(account);
    await page.getByLabel('Password').fill(password!);
    await page.getByRole('button', { name: 'Sign in', exact: true }).click();
    await expect(page.getByRole('heading', { name: 'Workflow queue' })).toBeVisible();
  }

  const proposal = `Review synthetic events from browser test ${crypto.randomUUID()}`;
  try {
    await signIn(analyst, email!);
    await analyst.getByRole('button', { name: 'Create screening review drafts' }).click();
    await expect(analyst.getByRole('status').filter({ hasText: 'matching items processed.' })).toBeVisible();
    await analyst.getByLabel('Template').selectOption('delay');
    await analyst.getByLabel('Purchase-order item ID').fill('DEMO-0001');
    await analyst.getByLabel('Proposed investigation').fill(proposal);
    await analyst.getByRole('button', { name: 'Save draft' }).click();
    const draft = analyst.getByRole('article').filter({ hasText: proposal });
    await draft.getByRole('button', { name: 'Submit for approval' }).click();
    await expect(draft.getByText('Pending approval', { exact: true })).toBeVisible();
    await expect(draft.getByRole('button', { name: 'Approve', exact: true })).toHaveCount(0);
    await analyst.getByRole('button', { name: 'Sign out' }).click();
    await expect(analyst.getByRole('heading', { name: 'Sign in to review workflows' })).toBeVisible();

    await signIn(manager, reviewerEmail!);
    const review = manager.getByRole('article').filter({ hasText: proposal });
    await review.getByRole('button', { name: 'Approve', exact: true }).click();
    await review.getByRole('button', { name: 'Run simulation' }).click();
    await expect(review.getByText('Simulated', { exact: true })).toBeVisible();
    await review.getByRole('button', { name: 'View history' }).click();
    await expect(review.getByRole('listitem')).toHaveCount(3);
    await manager.screenshot({ path: `test-results/${testInfo.project.name}-workflow-light.png`, fullPage: true });
    await manager.getByRole('button', { name: 'Use dark theme' }).click();
    await manager.screenshot({ path: `test-results/${testInfo.project.name}-workflow-dark.png`, fullPage: true });
  } finally {
    await Promise.all([analyst.close(), manager.close()]);
  }
});
