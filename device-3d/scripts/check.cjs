// Optional smoke test: Node.js 18+ with playwright (or playwright-core and Chromium).
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const {pathToFileURL} = require('node:url');
let chromium;
try { ({chromium} = require('playwright')); }
catch { ({chromium} = require('playwright-core')); }
const [file, folder] = process.argv.slice(2);
if (!file || !folder) throw new Error('Usage: node scripts/check.cjs model.html NEW_SCREENSHOT_FOLDER');
const url=pathToFileURL(path.resolve(file)).href;
fs.mkdirSync(folder,{recursive:true});
async function check() {
  const browser = await chromium.launch({headless:true, args:['--enable-unsafe-swiftshader'], executablePath:process.env.CHROMIUM_PATH||undefined});
  try {
    for(const [width,height] of [[1400,900],[390,844]]) {
      const errors = [], web=[];
      const context=await browser.newContext({viewport:{width,height},hasTouch:width<600,offline:true,acceptDownloads:true});
      const page=await context.newPage();
      page.setDefaultTimeout(90000);
      page.on('pageerror',err=>errors.push(err.message));
      page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
      page.on('request',r=>{if(![url].includes(r.url())&&!/^(data|blob):/.test(r.url()))web.push(r.url());});
      await page.goto(url);
      assert.equal(await page.locator('#error').textContent(),'',errors.join('\n'));
      await page.waitForSelector('body[data-ready=yes]');
      await page.evaluate(()=>document.fonts.ready);
      const snap=async name=>{
        await page.evaluate(()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok()))));
        const image=await page.screenshot({path:path.join(folder,`${width}-${name}.png`)});
        assert(image.length>4000,'unexpectedly small screenshot');
      };
      const change = async(sel,num)=>page.locator(sel).evaluate((el,x)=>{el.value=x;el.dispatchEvent(new Event('input',{bubbles:true}));},num);
      await snap('start');
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'horizontal overflow');
      for(const m of ['glass','xray','solid','cut','explode','wire','clay']) {
        const btn=page.locator(`[data-mode="${m}"]`);
        if(!await btn.isVisible())continue;
        await btn.click();
        assert.equal(await btn.getAttribute('aria-pressed'),'true');
        if(m==='glass'||m==='xray') await change('#opacity',80);
        if(m==='cut') {
          await page.selectOption('#cutStyle','quarter');
          await change('#clip',51);
          await page.click('#flipCut');
        }
        if(m==='explode') await change('#spread',85);
        if(width>600 || m==='glass')await snap(m);
      }
      await page.click('#reset');
      await page.click('#labelsBtn');
      await page.click('#labelsBtn');
      for(const el of await page.locator('#motions input').all()) {
        await el.evaluate(input=>{input.value=input.max; input.dispatchEvent(new Event('input'));});
      }
      if(await page.locator('.row').count()>1) {
        await page.locator('.row input').first().click();
        assert(!await page.locator('.row input').first().isChecked());
        await page.click('#showAll');
        await page.locator('.solo').last().click();
        assert.equal(await page.locator('.row input:checked').count(),1);
        await page.click('#showAll');
      }
      await page.locator('.name').first().click(); await page.click('#focus');
      await page.click('#about'); assert(await page.isVisible('dialog#sources')); await page.click('#close');
      await page.selectOption('#view','1'); await snap('view');
      await page.click('#reset'); await page.click('#plus'); await page.click('#minus'); await page.click('#fit');
      const [download]=await Promise.all([page.waitForEvent('download'), page.click('#save')]);
      const png=fs.readFileSync(await download.path());
      assert.equal(png.toString('hex',0,8),'89504e470d0a1a0a');
      assert(png.length>1000);
      const [sheetDl]=await Promise.all([page.waitForEvent('download'), page.click('#sheet')]);
      const sheetPng=fs.readFileSync(await sheetDl.path());
      assert.equal(sheetPng.toString('hex',0,8),'89504e470d0a1a0a');
      assert(sheetPng.length>4000);
      assert.deepEqual(web,[],'external file or web request: '+web.join(', '));
      assert.deepEqual(errors,[]);
      console.log(`PASS ${width}x${height}: controls, offline file, PNG (${png.length}B), sheet (${sheetPng.length}B)`);
      await context.close();
    }
  } finally { await browser.close(); }
}
check().catch(e=>{console.error(e);process.exitCode=1;});
