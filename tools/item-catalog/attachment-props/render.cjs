const fs=require('node:fs/promises');
const path=require('node:path');
const {chromium}=require(process.env.TAZUO_PLAYWRIGHT||'/Users/forrrest/projects/game-assembly/node_modules/playwright');
const root=path.resolve(__dirname,'../../../art/item/attachment-props-v1');
const url='http://127.0.0.1:4181/tools/item-catalog/attachment-props/';
const ids=['ref-01','ref-02','ref-03'];
const save=(name,bytes)=>fs.writeFile(path.join(root,name),bytes);
(async()=>{
  const phase=process.argv[2];
  const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--use-angle=metal']});
  try {
    const page=await browser.newPage();
    await page.goto(url+'?render');
    for(const id of ids){
      if(phase==='export'){
        const files=[];
        for(const lod of ['high','low'])for(const state of ['aged','new']){
          const {base64,hueRoles}=await page.evaluate(async args=>(await import('./deliver.mjs')).exported(...args),[id,lod,state]);
          const name=`models/${id}-${lod}-${state}.glb`;
          await save(name,Buffer.from(base64,'base64'));
          files.push({name,lod,state,hueRoles});
        }
        await save(`models/${id}.json`,JSON.stringify(files,null,2));
      }else{
        const kind=phase==='finished'?'comparisons':'bare';
        const result=await page.evaluate(async args=>(await import('./deliver.mjs')).review(...args),[id,phase==='finished']);
        await save(`${kind}/${id}.png`,Buffer.from(result.comparison,'base64'));
        if(result.views)await save(`views/${id}.png`,Buffer.from(result.views,'base64'));
        delete result.views;
        delete result.comparison;
        await save(`${kind}/${id}.json`,JSON.stringify(result,null,2));
      }
      console.log(phase,id);
    }
  }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
