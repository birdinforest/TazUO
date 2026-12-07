const { chromium } = require(process.env.TAZUO_PLAYWRIGHT || '/Users/forrrest/projects/game-assembly/node_modules/playwright');
const fs=require('node:fs/promises'), path=require('node:path');
const root=path.resolve(__dirname,'../../../art/item/1f1c-1f4d-orthographic-v5');
const url='http://127.0.0.1:4181/tools/item-catalog/orthographic-1f1c-1f4d-v5/?review';
const cases=[
  ['bedroll-map-x',[['1F24',803,1996,0],['1F25',804,1996,0]]],
  ['bedroll-map-y',[['1F26',809,1991,0],['1F27',809,1992,0]]]
];
(async()=>{
 const inputs=(await fs.readFile(path.join(root,'map-placements.csv'),'utf8')).split(/\r?\n/);
 const map=new Set(inputs.map(line=>line.split(',').slice(0,5).join(',')));
 const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--use-angle=metal']});
 try{
   const page=await browser.newPage(), results={};
   await page.goto(url);
   await fs.mkdir(path.join(root,'assembly'),{recursive:true});
   for(const [name,rows] of cases){
     const places=rows.map(([id,...xyz])=>{
       if(!map.has([id,0,...xyz].join(','))) throw new Error('Map placement missing: '+id);
       return {id,facet:0,xyz};
     });
     const result=await page.evaluate(async places=>(await import('./assembly.mjs')).assembly(places),places);
     const file='assembly/'+name+'.png';
     await fs.writeFile(path.join(root,file),Buffer.from(result.png,'base64'));
     delete result.png;results[name]={file,...result};
   }
   await fs.writeFile(path.join(root,'assembly.json'),JSON.stringify(results,null,2)+'\n');
 }finally{await browser.close();}
})().catch(error=>{console.error(error.stack);process.exitCode=1;});
