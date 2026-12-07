const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require(process.env.TAZUO_PLAYWRIGHT || '/Users/forrrest/projects/game-assembly/node_modules/playwright');
const root = path.resolve(__dirname,'../../../art/item/1b09-1f4d-hd-orthographic-v6');
const url = 'http://127.0.0.1:4181/tools/item-catalog/orthographic-hd-v6/';
const [mode, ...explicit] = process.argv.slice(2);
const design = require(path.join(root,'design.json'));
const ids = explicit.length ? explicit : Object.keys(design.items);
const chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const workers = Number(process.env.TAZUO_WORKERS ?? 4);
const json = (name, value) => fs.writeFile(path.join(root,name),JSON.stringify(value)+'\n');
const blob = (name, encoded) => fs.writeFile(path.join(root,name),Buffer.from(encoded,'base64'));

async function task(page,id,phase=mode) {
  if(phase==='export'){
    const variants=[];
    for(const lod of ['high','low'])for(const condition of ['aged','new']){
      const data=await page.evaluate(async ({id,lod,condition})=>{
        const {exportModel}=await import('./model.mjs');
        const bytes=await exportModel(id,lod,condition);
        return await new Promise((resolve,reject)=>{
          const reader=new FileReader();
          reader.onload=()=>resolve(reader.result.split(',')[1]);reader.onerror=reject;
          reader.readAsDataURL(new Blob([bytes]));
        });
      },{id,lod,condition});
      const file=`models/${id}-ortho-v6-threejs-${lod}-${condition}.glb`;
      await blob(file+'.tmp',data);
      await fs.rename(path.join(root,file+'.tmp'),path.join(root,file));
      variants.push({file,lod,condition,texturePx:lod==='high'?1024:256,
        bytes:(await fs.stat(path.join(root,file))).size});
    }
    await json(`exported/${id}.json`,variants);
  } else if(phase==='raw'){
    const bin=await page.evaluate(async g=>{
      const {exportModel}=await import('./model.mjs');
      const file=await exportModel(g,'low','new','',true,true);
      return await new Promise((resolve,reject)=>{
        const reader=new FileReader();
        reader.onload=()=>resolve(reader.result.split(',')[1]);reader.onerror=reject;
        reader.readAsDataURL(new Blob([file]));
      });
    },id);
    await blob(`geometry-raw/${id}.glb`,bin);
    await json(`geometry-raw/${id}.json`,{ok:true});
  } else if (phase==='geometry') {
    const result=await page.evaluate(async g=>{
      const {structural}=await import('./review.mjs');
      const {exportModel}=await import('./model.mjs');
      const geometry=await structural(g), models={};
      for(const lod of ['high','low']){
        const b=await exportModel(g,lod,'new','',true);
        models[lod]=await new Promise((resolve,reject)=>{
          const reader=new FileReader();
          reader.onload=()=>resolve(reader.result.split(',')[1]);reader.onerror=reject;
          reader.readAsDataURL(new Blob([b]));
        });
      }
      return {geometry,models};
    },id);
    for(const [lod,data] of Object.entries(result.models)) await blob(`geometry/${id}-${lod}.glb`,data);
    await json(`structural/${id}.json`,result.geometry);
  } else if (phase==='bare') {
    const result=await page.evaluate(async id=>{
      const review=await import('./review.mjs');
      return {bare:await review.compare(id,{fit:true,bare:true,audit:true}),views:await review.fourViews([id])};
    },id);
    await blob(`bare/${id}.png`,result.bare.png);
    await blob(`views/${id}.png`,result.views);
    delete result.bare.png;
    await json(`bare-qa/${id}.json`,result.bare);
  } else if (phase==='finished') {
    const result=await page.evaluate(async id=>{
      const review=await import('./review.mjs');
      const {build,release}=await import('./model.mjs');
      const a=await build(id,'low','aged'), b=await build(id,'low','aged',{hue:'#84a6a0'}), scopes=[];
      for(const mesh of a.children){
        const source=mesh.material,target=b.getObjectByName(mesh.name).material;
        if(source.userData.hueChannel){
          if(source.map===target.map || !['normalMap','roughnessMap','metalnessMap','aoMap'].every(channel=>source[channel]===target[channel]))
            throw Error('Hue data mismatch: '+mesh.name);
          scopes.push(mesh.name);
        } else if(!source.color.equals(target.color)||source.map!==target.map) throw Error('Fixed surface tinted: '+mesh.name);
      }
      [a,b].forEach(release);
      return {finished:await review.compare(id,{fit:true,audit:true}), scopes};
    },id);
    await blob(`comparisons/${id}.png`,result.finished.png);
    delete result.finished.png;
    await json(`finished-qa/${id}.json`,{...result.finished,hue:{scopes:result.scopes,preservesNormalAndORM:true}});
  } else throw Error('Unknown stage: '+mode);
}

(async()=>{
  for(const folder of ['geometry-raw','geometry','structural','bare','views','bare-qa','models','exported','comparisons','finished-qa'])
    await fs.mkdir(path.join(root,folder),{recursive:true});
  const browser = await chromium.launch({executablePath:chrome,args:['--use-angle=metal']});
  try{
    const problems=[];
    await Promise.all(Array.from({length:workers},async(_,worker)=>{
      const work=ids.filter((_,i)=>i%workers===worker);
      let page;
      try{
        for(const [index,id] of work.entries()){
          const folder={raw:'geometry-raw',geometry:'structural',bare:'bare-qa',finished:'finished-qa',export:'exported'}[mode];
          if(!explicit.length && !process.env.TAZUO_REPLACE && await fs.stat(path.join(root,folder,id+'.json')).catch(()=>null))continue;
          if(!page || index%40===0){
            if(page)await page.close();
            page=await browser.newPage();
            await page.goto(url+'?review');
          }
          let timer;
          try{
            await Promise.race([task(page,id),new Promise((_,reject)=>{
              timer=setTimeout(()=>reject(new Error('Graphic preparation timed out')),mode==='export'?125000:50000);
            })]);
            if(index%12===0) console.log(mode,worker,id);
          }catch(error){
            problems.push([id,error.message]);
            console.error(id,error.message);
            await page.close();page=null;
          }finally{clearTimeout(timer);}
        }
      }finally{if(page)await page.close();}
    }));
    if(problems.length) throw Error(problems.length+' failures in '+mode);
    console.log(mode,ids.length,'verified or rendered');
  }finally{await browser.close();}
})().catch(error=>{console.error(error.stack);process.exitCode=1;});
