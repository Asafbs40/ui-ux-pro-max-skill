// Render a list of shots to PNG files at a given viewport (DPR 1): node frames.js shots.json outdir W H
const { chromium } = require('playwright');const path=require('path'),fs=require('fs');
const NM='/tmp/claude-0/s/344267892890/scratchpad/viewer/node_modules/three';const D=__dirname;
const [,, sf, out, W, H] = process.argv;
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const p=await b.newPage({viewport:{width:+W,height:+H},deviceScaleFactor:1});const errs=[];
p.on('pageerror',e=>errs.push(e.message));
await p.route('**/*',r=>{const u=r.request().url();
 if(u.includes('three@0.170.0/'))return r.fulfill({body:fs.readFileSync(path.join(NM,u.split('three@0.170.0/')[1])),contentType:'application/javascript'});
 if(u.startsWith('http://local/')){const f=path.join(D,decodeURIComponent(u.slice(13))||'index.html');return r.fulfill({body:fs.readFileSync(f),contentType:f.endsWith('.html')?'text/html':f.endsWith('.png')?'image/png':'application/javascript'})}
 return r.abort()});
await p.goto('http://local/index.html');await p.waitForFunction(()=>window.ready,null,{timeout:180000});
const shots=JSON.parse(fs.readFileSync(sf));let gt=null;fs.mkdirSync(out,{recursive:true});
for(const [n,v] of Object.entries(shots)){if(v.gt&&JSON.stringify(v.gt)!==gt){await p.evaluate(g=>window.ground(g),v.gt);gt=JSON.stringify(v.gt)}
 const d=await p.evaluate(v=>window.shot(v),v);fs.writeFileSync(path.join(out,n+'.png'),Buffer.from(d.split(',')[1],'base64'))}
console.log('frames',Object.keys(shots).length,'errors',errs);await b.close()})();
