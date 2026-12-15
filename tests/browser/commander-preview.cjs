const assert = require('node:assert/strict');
const engine = require('playwright')[process.env.BROWSER || 'chromium'];
const base = process.env.AUDIT_BROWSER_URL;
(async () => {
  const browser = await engine.launch({headless: true});
  let checks = 0;
  try {
    for (const width of [390, 1400]) {
      const page = await browser.newPage({viewport: {width, height: 900}});
      await page.route('**/*', route => route.request().url().startsWith(base)
        ? route.continue() : route.abort());
      await page.goto(base + '/commander-complete.html');
      const preview = page.locator('#commander-preview');
      assert(await preview.getByText('Supported restriction assessment complete.', {exact: true}).isVisible());
      assert.equal(await preview.getByLabel('Do you intend to use an infinite or game-winning two-card combo?').inputValue(), 'no');
      await preview.getByLabel('Do you intend to take multiple extra turns?').selectOption('');
      assert.equal(await preview.getByLabel('Do you intend to take multiple extra turns?').inputValue(), '');
      assert(await preview.getByRole('table', {name: 'Assessment dimensions'}).isVisible());
      assert(await preview.getByText('No known conflict', {exact: true}).isVisible());
      checks += 5;
      await page.goto(base + '/commander-incomplete.html');
      assert(await preview.getByText('Assessment incomplete.', {exact: true}).isVisible());
      assert(await preview.getByText('Your land-denial answer conflicts', {exact: false}).isVisible());
      assert(await preview.getByText('Supported restriction floor: Bracket 5', {exact: false}).isVisible());
      const form = preview.locator('form');
      assert.equal(await form.getAttribute('method'), 'post');
      assert(await form.locator('[name="csrf_token"]').count());
      assert(await form.locator('[name="composition"]').inputValue());
      assert(await preview.getByText('Known conflict', {exact: true}).isVisible());
      checks += 7;
      await page.goto(base + '/commander-expired.html');
      assert(await preview.getByText('Expired', {exact: true}).isVisible());
      assert(await preview.getByText('Assessment incomplete.', {exact: true}).isVisible());
      assert(await preview.getByText('Supported restriction floor: Bracket 5', {exact: false}).isVisible());
      checks += 3;
      await page.goto(base + '/commander-contextual.html');
      assert(await preview.getByText('Contextual interactions (finite, conditional, unknown, or multi-card', {exact: false}).isVisible());
      assert(await preview.getByText('Multi_card outcomes:', {exact: false}).isVisible());
      assert.equal(await preview.getByText('Finite or unclassified two-card interactions', {exact: false}).count(), 0);
      checks += 3;
      await page.close();
    }
    console.log(`Commander preview: ${checks} checks passed (${process.env.BROWSER})`);
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error); process.exitCode = 1;});
