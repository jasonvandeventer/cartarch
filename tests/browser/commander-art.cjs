const assert = require('node:assert/strict');
const {chromium, firefox} = require('playwright');
(async () => {
  const browser = await ({chromium, firefox}[process.env.BROWSER]).launch();
  try {
    const page = await browser.newPage();
    const images = [];
    let failure = 'none';
    await page.route('https://**/*', route => {
      if (route.request().resourceType() === 'image') {
        const url = route.request().url();
        images.push(url);
        if (failure === 'all' || (failure === 'mirror' && new URL(url).hostname === 'img.cartarch.com')) {
          return route.fulfill({status:404});
        }
        return route.fulfill({contentType:'image/svg+xml', body:'<svg xmlns="http://www.w3.org/2000/svg" width="600" height="450"><rect width="600" height="450" fill="teal"/></svg>'});
      }
      return route.abort();
    });
    for (const surface of ['created', 'in_progress', 'tablet']) {
      const tablet = surface === 'tablet';
      await page.setViewportSize(tablet ? {width:1024,height:768} : {width:390,height:844});
      const selector = tablet ? '.tracker-card.has-partner-art' : '[data-background-art]';
      const properties = tablet ? ['--commander-art-url-primary','--commander-art-url-secondary'] : ['--cmp-art'];
      for (const mode of ['none', 'mirror', 'all']) {
        failure = mode;
        images.length = 0;
        await page.goto(process.env.AUDIT_BROWSER_URL + `/commander-${surface}.html`);
        if (mode === 'all') {
          await page.waitForFunction(({selector,properties}) => {
            const el = document.querySelector(selector);
            return properties.every(p => el?._backgroundArt?.[p]?.loading === false);
          }, {selector,properties});
          assert(await page.locator(selector).first().evaluate((el, ps) => ps.every(p => !el.style.getPropertyValue(p)), properties));
          failure = 'none';
          await page.evaluate(() => window.dispatchEvent(new Event('online')));
        }
        await page.waitForFunction(({selector,properties,mode}) => {
          const el = document.querySelector(selector);
          return properties.every(p => {
            const value = el?.style.getPropertyValue(p) || '';
            return mode === 'mirror' ? value.includes('scryfall') : value.includes('/art_crop.jpg');
          });
        }, {selector,properties,mode});
        assert(images.some(url => url.includes('/art_crop.jpg')));
        assert(!images.some(url => url.includes('/normal.') || url.includes('version=normal')));
        if (tablet) {
          const css = await page.locator(selector).first().evaluate(el => getComputedStyle(el).backgroundImage);
          assert(css.includes('art_crop'), 'tablet CSS must actually display loaded art');
        }
      }
    }
    console.log(`${process.env.BROWSER}: phone/tablet art, partners, fallback and network recovery pass`);
  } finally {await browser.close();}
})().catch(error => {console.error(error);process.exitCode=1;});
