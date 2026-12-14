const sharp = require('sharp'), fs = require('fs');
const dir = 'art/item/stillheart/';
const out = 'src/ClassicUO.Client/Data/WorldMaterials/SkaraHD/';
fs.mkdirSync(out,{recursive:true});
const index = out+'world-statics.json';
const db = fs.existsSync(index)?JSON.parse(fs.readFileSync(index)):{version:1,tiles:[]};
async function build(i){
 const graphic=0x7820+i, prefix=graphic.toString(16)+'-world-';
 const size=[48,38,30,24,26,24][i];
 const tile={graphic,kind:'static',material:'bronze',width:size,height:size,scale:4,anchor:[22-size/2,44-size],faceNormals:[[0,1,0],[1,0,0],[0,0,1]]};
 const master=sharp(dir+'master.png').extract({left:i%3*512,top:Math.floor(i/3)*512,width:512,height:512});
 const n=size*4, raw=await master.resize(n,n).raw().toBuffer();
 for(let j=3;j<raw.length;j+=4) if(raw[j]<32)raw[j]=0;
 const input={raw:{width:n,height:n,channels:4}};
 const sprite=sharp(raw,input);
 await sprite.clone().resize(size,size).png().toFile(dir+graphic+'.png');
 // Filter at native UI resolution before the point-sampled game batch.
 await sprite.clone().resize(size,size,{kernel:'lanczos3'}).png().toFile(out+prefix+'icon.png');
 const h=j=>j<0||j>=raw.length?0:(raw[j]+raw[j+1]+raw[j+2])/765*raw[j+3]/255;
 for(const channel of ['albedo','farAlbedo','normal','roughness','occlusion','faces']){
  const buf=Buffer.from(raw);
  for(let j=0;j<buf.length;j+=4){
   const x=h(j-4)-h(j+4),y=h(j+4*n)-h(j-4*n),s=127/Math.hypot(x,y,1);
   const grey=channel==='roughness'?185-105*h(j):220+35*h(j);
   if(channel==='normal')buf.set([128+x*s,128+y*s,128+s],j);
   if(channel==='faces')buf.set([0,0,255],j);
   if(channel==='roughness'||channel==='occlusion')buf.set([grey,grey,grey],j);
  }
  tile[channel]=prefix+channel+'.png';
  const img=sharp(buf,input);
  if(channel==='farAlbedo')await sharp(await img.resize(n/2).png().toBuffer()).resize(n).png().toFile(out+tile[channel]);
  else await img.png().toFile(out+tile[channel]);
 }
 db.tiles=db.tiles.filter(t=>t.graphic!==graphic);
 db.tiles.push(tile);
}
(async()=>{for(let i=0;i<6;i++)await build(i);fs.writeFileSync(index,JSON.stringify(db,null,2)+'\n')})();
