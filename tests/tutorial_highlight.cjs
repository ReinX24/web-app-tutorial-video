// Run with Node and Playwright installed. No application or network needed.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const path = require('node:path');

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    await page.setContent(`
      <body style="padding-top:150px;height:1600px">
        <button onclick="this.value='clicked'"><span>Save</span></button>
        <input><select><option>A</option><option>B</option></select>
        <p>Balance</p>
      </body>`);
    await page.addScriptTag({ path: path.resolve(__dirname, '../scripts/tutorial_highlight.js') });
    const overlay = page.locator('[data-tutorial-overlay]');
    const button = page.locator('button');
    await page.locator('span').hover();
    await page.waitForTimeout(200);
    assert.equal(await overlay.evaluate(el => getComputedStyle(el).opacity), '1');
    assert.deepEqual(await overlay.boundingBox(), await button.boundingBox());
    await button.click();
    assert.equal(await button.evaluate(el => el.value), 'clicked');
    await page.locator('input').fill('1250');
    await page.locator('select').selectOption({ label: 'B' });
    assert.equal(await page.locator('select').inputValue(), 'B');
    const label = page.locator('p');
    await label.hover();
    await label.evaluate(el => window.tutorialHighlight(el));
    assert.deepEqual(await overlay.boundingBox(), await label.boundingBox());
    await page.evaluate(() => window.scrollBy(0, 4));
    await page.waitForTimeout(100);
    assert.deepEqual(await overlay.boundingBox(), await label.boundingBox());
    await page.mouse.move(1, 1);
    await page.waitForTimeout(200);
    assert.equal(await overlay.evaluate(el => getComputedStyle(el).opacity), '0');
  } finally {
    await browser.close();
  }
})();
