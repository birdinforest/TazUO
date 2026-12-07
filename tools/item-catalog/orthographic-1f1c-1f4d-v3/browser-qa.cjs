const assert=require('node:assert/strict');
const fs=require('node:fs/promises'), path=require('node:path');
const { chromium } = require(process.env.TAZUO_PLAYWRIGHT || '/Users/forrrest/projects/game-assembly/node_modules/playwright');
const root=path.resolve(__dirname,'../../../art/item/1f1c-1f4d-orthographic-v3');
const url='http://127.0.0.1:4181/tools/item-catalog/orthographic-1f1c-1f4d-v3/';
(async()=>{
 const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--use-angle=metal']});
 try{
  const page=await browser.newPage({viewport:{width:1220,height:1050},acceptDownloads:true});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  const first=page.waitForResponse(r=>r.url().endsWith('1F24-ortho-v3-threejs-high-aged.glb')&&r.ok());
  await page.goto(url+'?graphic=1F24');
  await first;
  assert.equal(await page.locator('#item option').count(),80);
  const status=page.getByRole('status');
  await status.getByText(/0x1F24.*三角面.*高模.*陈旧/).waitFor();
  await page.selectOption('#lod','low');
  await status.getByText(/0x1F24.*三角面.*低模.*陈旧/).waitFor();
  await page.selectOption('#condition','new');
  await status.getByText(/0x1F24.*三角面.*低模.*崭新/).waitFor();
  const palette='/Users/forrrest/projects/UO-Memento/Client/Data Files/hues.mul';
  await page.locator('summary').click();
  await page.locator('#hue-file').setInputFiles(palette);
  await page.click('#palette');
  await status.getByText(/0x1F24.*低模.*崭新.*Hue #[0-9a-f]{6}/).waitFor();
  const [download]=await Promise.all([page.waitForEvent('download'),page.click('#export')]);
  assert.match(download.suggestedFilename(),/^1F24-ortho-v3-threejs-low-new-[0-9a-f]{6}\.glb$/);
  const content=await fs.readFile(await download.path());
  assert.equal(content.toString('ascii',0,4),'glTF');
  for(const key of ['comparison','bare','views']){
   const href=await page.locator('#'+key).getAttribute('href');
   assert(href.endsWith('/1F24.png'),href);
   assert((await page.request.get(href)).ok(),href);
  }
  assert.deepEqual(errors,[]);
  await page.screenshot({path:path.join(root,'preview-qa.png')});
  await fs.writeFile(path.join(root,'browser-qa.json'),JSON.stringify({loadedRealGlb:true,conditions:true,
    loadedUoHue:true,hueDownload:true,selectorCount:80,evidenceLinks:['comparison','bare','views'],
    testGraphic:'1F24',screenshot:'preview-qa.png'},null,2)+'\n');
 }finally{await browser.close();}
})().catch(error=>{console.error(error.stack);process.exitCode=1;});
