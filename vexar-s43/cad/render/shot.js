const { chromium } = require('playwright');const path=require('path'),fs=require('fs');
const NM='/tmp/claude-0/s/344267892890/scratchpad/viewer/node_modules/three';const D=__dirname;
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const p=await b.newPage({viewport:{width:1600,height:1000},deviceScaleFactor:2});const errs=[];
p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await p.route('**/*',r=>{const u=r.request().url();
 if(u.includes('three@0.170.0/'))return r.fulfill({body:fs.readFileSync(path.join(NM,u.split('three@0.170.0/')[1])),contentType:'application/javascript'});
 if(u.startsWith('http://local/')){const f=path.join(D,u.slice(13)||'index.html');if(!fs.existsSync(f))return r.fulfill({status:404,body:''});return r.fulfill({body:fs.readFileSync(f),contentType:f.endsWith('.html')?'text/html':f.endsWith('.png')?'image/png':'application/javascript'})}
 return r.abort()});
await p.goto('http://local/index.html');await p.waitForFunction(()=>window.ready,null,{timeout:180000});
const shots=JSON.parse(process.argv[2]);
for(const [n,v] of Object.entries(shots)){if(v.gt)await p.evaluate(g=>window.ground(g),v.gt);const d=await p.evaluate(v=>window.shot(v),v);fs.writeFileSync(path.join(D,n+'.png'),Buffer.from(d.split(',')[1],'base64'));console.log('ok',n)}
console.log(errs);await b.close()})();
