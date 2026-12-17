const {chromium, firefox} = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
(async () => {
  const browser = await ({chromium, firefox}[process.env.BROWSER || 'chromium']).launch({headless:true});
  try {
    const base = process.env.AUDIT_BROWSER_URL;
    const fixture = JSON.parse(fs.readFileSync(path.join(process.env.AUDIT_BROWSER_FIXTURES,'momir-state.json')));
    const sid = String(fixture.seat), pages = [];
    const context = await browser.newContext();
    await context.addInitScript(() => {
      window.EventSource = class {
        constructor() { window.momirStream = this; }
        close() {}
      };
    });
    await context.route(/https:\/\/(img.cartarch.com|api.scryfall.com|cards.scryfall.io)\//, route => route.fulfill({contentType:'image/svg+xml', body:'<svg xmlns="http://www.w3.org/2000/svg" width="200" height="280"><rect width="200" height="280" fill="purple"/></svg>'}));
    await context.route('**/live/action', async route => {
      const a = route.request().postDataJSON(), token = fixture.state.tokens[String(a.seat_id)]?.[a.index];
      if (a.type === 'momir_tap_token') token.tapped = !token.tapped;
      else if (a.type === 'momir_kill_token') { token.alive = false; token.removal = a.reason || 'destroy'; }
      else if (a.type === 'momir_revive_token') token.alive = true;
      else if (a.type === 'momir_effect' && a.effect === 'mill') fixture.state.library[String(a.seat_id)] -= a.amount;
      else throw Error('Unexpected browser action ' + a.type);
      fixture.version++;
      await route.fulfill({json:fixture});
      for (const page of pages) await page.evaluate(p => window.momirStream.onmessage({data:JSON.stringify(p)}), fixture);
    });
    for (const [file,viewport] of [['momir-tablet.html',{width:1280,height:900}],['momir-phone.html',{width:390,height:844}]]) {
      const page = await context.newPage(); pages.push(page);
      const errors=[]; page.on('pageerror',e=>errors.push(e.message));
      await page.setViewportSize(viewport); await page.goto(base+'/'+file);
      await page.evaluate(p => window.momirStream.onmessage({data:JSON.stringify(p)}), fixture);
      await page.waitForTimeout(450);
      assert.deepEqual(errors,[]);
    }
    const [tablet,phone] = pages;
    await tablet.getByText("Continue without fullscreen", {exact:true}).click();
    async function count(page, selector, n) { await page.waitForFunction(([s,n])=>document.querySelectorAll(s).length===n,[selector,n]); }
    const tableSelector=`#momir-tokens-${sid} .tc-momir-token`;
    await count(tablet,tableSelector,2); await count(phone,'#cmp-tokens .cmp-token',2);
    await tablet.evaluate(sid=>window.postTM({type:'momir_tap_token',seat_id:Number(sid),index:0}),sid);
    for (const [page,selector] of [[tablet,tableSelector],[phone,'#cmp-tokens .cmp-token']]) {
      await page.waitForFunction(s=>getComputedStyle(document.querySelector(s+' img')).transform==='matrix(0, 1, -1, 0, 0, 0)',selector);
      const boxes=await page.locator(selector+' img').evaluateAll(images=>images.map(x=>{const r=x.getBoundingClientRect();return {x:r.x,y:r.y,right:r.right,bottom:r.bottom};}));
      assert(boxes[0].right<=boxes[1].x || boxes[1].right<=boxes[0].x || boxes[0].bottom<=boxes[1].y || boxes[1].bottom<=boxes[0].y,'Rotated cards overlap');
    }
    await phone.evaluate(sid=>window.cmpTM({type:'momir_tap_token',seat_id:Number(sid),index:0}),sid);
    await tablet.waitForFunction(s=>getComputedStyle(document.querySelector(s+' img')).transform==='none',tableSelector);
    await tablet.evaluate(sid=>window.postTM({type:'momir_kill_token',seat_id:Number(sid),index:0,reason:'exile'}),sid);
    await count(tablet,tableSelector,1); await count(phone,'#cmp-tokens .cmp-token',1);
    await tablet.evaluate(sid=>window.postTM({type:'momir_revive_token',seat_id:Number(sid),index:0}),sid);
    await count(tablet,tableSelector,2); await count(phone,'#cmp-tokens .cmp-token',2);
    await phone.locator('.momir-effects summary').click();
    await phone.locator('.momir-effects [name=effect]').selectOption('mill');
    await phone.locator('.momir-effects [name=amount]').fill('3');
    const before=fixture.state.library[sid];
    await phone.locator('.momir-effects button').click();
    await phone.waitForFunction(([sid,n])=>document.querySelector('#cmp-res').textContent.includes(String(n)),[sid,before-3]);
    assert.equal(fixture.state.library[sid],before-3);
    phone.once('dialog', d=>d.accept('2'));
    assert.equal(await phone.evaluate(()=>{const a={type:'momir_resolve'};return Momir.review(a,'Review Oracle text before combat: mill instead') && a.rules_mode;}),'manual');
    await tablet.evaluate(()=>closeTokenMenu());
    await tablet.locator(tableSelector).first().click();
    await tablet.getByRole("button", {name:"Tap",exact:true}).click();
    await tablet.getByRole("button", {name:"Close",exact:true}).click();
    await tablet.locator(".momir-effects summary").click();
    await tablet.locator(".momir-effects [name=amount]").fill("1");
    for (const open of [true, false]) {
      if (!open) await tablet.locator(".momir-effects summary").click();
      await tablet.waitForFunction(() => {
        const top = document.getElementById('momir-bar').getBoundingClientRect().top;
        return [...document.querySelectorAll('.momir-res button')].every(b => b.getBoundingClientRect().bottom < top);
      });
    }
    await tablet.locator(".momir-effects summary").click();
    await tablet.locator(".momir-effects summary").click();
    await tablet.waitForTimeout(500);
    if (process.env.MOMIR_SCREENSHOTS) {
      fs.mkdirSync(process.env.MOMIR_SCREENSHOTS,{recursive:true});
      for (const [i,page] of pages.entries()) await page.screenshot({path:path.join(process.env.MOMIR_SCREENSHOTS,`${process.env.BROWSER}-${i?'mobile':'desktop'}.png`),fullPage:true});
    }
    console.log(`${process.env.BROWSER}: Momir tapping, geometry, removal, undo, effects, replacement prompt and two-client rendering passed`);
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
