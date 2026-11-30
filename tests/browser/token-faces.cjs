const assert = require('node:assert/strict');
const {chromium, firefox} = require('playwright');
(async () => {
  const browser = await ({chromium, firefox}[process.env.BROWSER]).launch();
  try {
    const page = await browser.newPage();
    await page.route('https://**/*', route => route.abort());
    for (const width of [390,1024]) {
      await page.setViewportSize({width,height:900});
      await page.goto(process.env.AUDIT_BROWSER_URL + '/token-faces.html');
      assert.equal(await page.locator('tbody tr').count(), 2);
      assert((await page.locator('tbody').innerText()).includes('Fractal / Pest'));
      const search = page.getByRole('textbox', {name:'Search either token face'});
      assert.equal(await search.inputValue(), 'pEsT');
      const box = await search.boundingBox();
      assert(box.width > 0 && box.x >= 0 && box.x + box.width <= width);
      assert.equal(await page.getByRole('columnheader', {name:'Physical qty'}).count(), 1);
      await page.goto(process.env.AUDIT_BROWSER_URL + '/token-deck.html');
      const needs = page.locator('.token-needs-panel');
      assert((await needs.innerText()).includes('Shares physical cards with Treasure'));
      assert.equal(await needs.locator('.token-status-ok').count(), 0);
      const bounds = await needs.boundingBox();
      assert(bounds.width > 0 && bounds.x + bounds.width <= width);
    }
    console.log(`${process.env.BROWSER}: both token faces and shared stock render at 390/1024px`);
  } finally {await browser.close();}
})().catch(error => {console.error(error);process.exitCode=1;});
