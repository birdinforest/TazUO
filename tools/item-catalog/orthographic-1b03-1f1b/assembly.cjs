const { chromium } = require(process.env.TAZUO_PLAYWRIGHT || '/Users/forrrest/projects/game-assembly/node_modules/playwright');
const fs=require('node:fs/promises'), path=require('node:path');
const root=path.resolve(__dirname,'../../../art/item/1b03-1f1b-orthographic-v2');
const url='http://127.0.0.1:4181/tools/item-catalog/orthographic-1b03-1f1b/?review';
const cases=[
  ['ankh-map-y',[['1D98',5984,104,1],['1D97',5984,105,1]]],
  ['ankh-map-x',[['1E5D',6378,2376,5],['1E5C',6379,2376,5]]],
  ['coffin',[['1C47',906,894,22],['1C48',907,894,22]]],
  ['sarcophagus-lid',[['1C7D',815,2798,0],['1C7E',816,2798,0]]],
  ['wooden-table',[['1DA8',4739,3204,65],['1DA7',4739,3205,65]]],
  ['marble-table',[['1DC5',5791,2276,0],['1DC6',5792,2276,0]]],
  ['marble-bench',[['1DCE',5669,1172,30],['1DCF',5669,1173,30]]],
  ['woven-rug',[['1DDD',5783,2533,-24],['1DDC',5783,2534,-24],['1DD6',5784,2533,-24]]],
  ['bearskin-rug',[['1E3E',1873,2271,0],['1E3D',1874,2271,0],['1E39',1873,2272,0]]]
];
(async()=>{
 const inputs=(await fs.readFile(path.join(root,'../1b03-1f1b-source-v1/map-placements.csv'),'utf8')).split(/\r?\n/);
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
