// Phone driver page, served from the car at http://192.168.4.1
#pragma once
static const char INDEX_HTML[] = R"HTML(<!DOCTYPE html>
<html lang="he" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>VEXAR</title>
<!-- brand v2 home-screen icon (one copy, 2.7 kB, loaded once before driving) -->
<link rel="apple-touch-icon" sizes="180x180" href="data:image/png;base64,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">
<meta name="theme-color" content="#0C0E11">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="VEXAR">
<style>
*{box-sizing:border-box;margin:0;padding:0;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}
html,body{height:100%;background:#0b0c0e;color:#e6e3dc;font:14px system-ui,-apple-system,sans-serif;overflow:hidden;touch-action:none}
#v{position:fixed;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 25%;background:#000}
#ad{position:fixed;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 25%;pointer-events:none;z-index:1}
#flash{position:fixed;inset:0;background:#fff;display:none;z-index:9}
.hud{position:fixed;top:8px;left:50%;transform:translateX(-50%);display:flex;gap:10px;background:#0b0c0ecc;padding:6px 12px;border-radius:8px;font:12px ui-monospace,monospace;z-index:3;white-space:nowrap}
.hud b{color:#0088FF}.bad{color:#d8282f!important}
.pad{position:fixed;bottom:0;top:52px;width:38%;z-index:2}
#steer{left:0}#thr{right:0}
.stick{position:absolute;bottom:max(12px,env(safe-area-inset-bottom));width:min(168px,42vh);height:min(168px,42vh);pointer-events:none}
#steer .stick{left:max(20px,env(safe-area-inset-left))}#thr .stick{right:max(20px,env(safe-area-inset-right))}
.stick svg{width:100%;height:100%;overflow:visible;display:block}
.lab{position:absolute;top:-20px;width:100%;text-align:center;font-size:13px;font-weight:600;text-shadow:0 1px 3px #000}
.bar{position:fixed;bottom:10px;left:50%;transform:translateX(-50%);display:flex;gap:8px;z-index:3}
button,select{background:#16181c;color:#e6e3dc;border:1px solid #2a2d33;border-radius:8px;padding:8px 12px;font:inherit;min-height:40px}
button.on{background:#0088FF;border-color:#0088FF;color:#0b0c0e}
#panel{position:fixed;inset:52px 20% 64px;background:#0b0c0ef2;border:1px solid #2a2d33;border-radius:10px;padding:14px;display:none;z-index:5;overflow:auto;line-height:1.6}
#panel h3{color:#0088FF;margin-bottom:6px}
#res{font:13px ui-monospace,monospace;margin-top:8px;direction:ltr;text-align:left}
input[type=range]{width:100%}
#rot{position:fixed;inset:0;background:#0b0c0e;display:none;align-items:center;justify-content:center;text-align:center;z-index:20;padding:20px;font-size:18px}
@media (orientation:portrait){#rot{display:flex}}
</style></head><body>
<canvas id="v"></canvas><canvas id="ad" width="1280" height="960"></canvas><div id="flash"></div>
<div id="rot"><div><b style="color:#0088FF">VEXAR</b><br><span data-he="סובבו את הטלפון לרוחב" data-en="Rotate your phone to landscape"></span></div></div>
<div class="hud"><span>FPS <b id="fps">-</b></span><span>PING <b id="ping">-</b></span><span>BAT <b id="bat">-</b></span><span>RSSI <b id="rssi">-</b></span><span>CAM <b id="cam">-</b></span><span>CLASS <b id="cls">-</b></span><span id="hot" class="bad" style="display:none">HOT <b id="tc">-</b>°</span><span style="color:#e6e3dc66">v0.14</span><span id="slow" class="bad" style="display:none" data-he="כבו מצב חיסכון בסוללה" data-en="Turn off Low Power Mode"></span><span id="st">…</span></div>
<div class="pad" id="steer"><div class="stick"><div class="lab" style="color:#7cc4ff" data-he="היגוי" data-en="Steering"></div></div></div>
<div class="pad" id="thr"><div class="stick"><div class="lab"><span style="color:#E4FF00" data-he="גז" data-en="Throttle"></span> / <span style="color:#ff8a80" data-he="בלם, אחורה" data-en="Brake, reverse"></span></div></div></div>
<div class="bar">
<button id="lights" data-he="אורות" data-en="Lights"></button>
<button id="lat" data-he="בדיקת השהיה" data-en="Latency test"></button>
<button id="lang">EN</button>
</div>
<div id="panel">
<h3 data-he="Gate 0: בדיקת השהיה" data-en="Gate 0: latency test"></h3>
<p data-he="1. הפנו את מצלמת הרכב אל מסך הטלפון, 5-10 ס״מ. 2. לחצו התחל. המסך יהבהב לבן 40 פעמים ונמדוד מתי ההבהוב חוזר בווידאו." data-en="1. Point the car camera at this phone screen, 5-10 cm away. 2. Press Start. The screen flashes white 40 times and we time when the flash returns in the video."></p>
<p><span data-he="השהיה מלאכותית (ms):" data-en="Added delay (ms):"></span> <b id="dlv">0</b><input id="dl" type="range" min="0" max="250" step="10" value="0"></p>
<p><span data-he="איכות וידאו:" data-en="Video:"></span>
<select id="fs"><option value="5">QVGA 320×240</option><option value="7">HVGA 480×320</option><option value="8">VGA 640×480</option></select>
<span data-he="חשיפה:" data-en="Exposure:"></span>
<select id="ex"><option value="0" data-he="אוטומטית" data-en="Automatic"></option><option value="10">10 ms</option><option value="5">5 ms</option></select></p>
<p style="margin-top:8px"><button id="go" data-he="התחל" data-en="Start"></button> <button id="close" data-he="סגור" data-en="Close"></button></p>
<div id="res"></div>
</div>
<script>
const $=id=>document.getElementById(id);
let lang='he';
function tr(){document.documentElement.lang=lang;document.documentElement.dir=lang=='he'?'rtl':'ltr';
document.querySelectorAll('[data-he]').forEach(e=>e.textContent=e.dataset[lang]);$('lang').textContent=lang=='he'?'EN':'עב';}
$('lang').onclick=()=>{lang=lang=='he'?'en':'he';tr()};tr();

const host=location.hostname||'192.168.4.1';
let steer=0,thr=0,lights=false,seq=0,delay=0,ctl=null,vid=null,lastRx=0;
const sendQ=[];
function connectCtl(){
 ctl=new WebSocket('ws://'+host+'/ctl');ctl.binaryType='arraybuffer';
 ctl.onopen=()=>{gone=false;$('st').textContent='LIVE';$('st').className=''};
 ctl.onclose=()=>{if(!gone)buzz(120);gone=true;steer=0;thr=0;$('st').textContent='OFFLINE';$('st').className='bad';setTimeout(connectCtl,700)};
 ctl.onmessage=e=>{
  if(typeof e.data=='string'){const t=JSON.parse(e.data);if(t.rc){console.log('race control',t);return}
   if(t.tc!=null){$('hot').style.display=t.tc>=75?'':'none';$('tc').textContent=t.tc}   // shown only when the chip runs hot
   if(t.age!=null)$('cam').title='frame age on the car '+t.age+' ms, max '+t.agx+(t.sen?' | '+t.sen+' L'+t.lvl+' sensor '+t.sfps+' fps':'')+' | decode '+decMs.toFixed(1)+' ms '+decMode+(decPick?'':'?')+' | screen '+(hz||'?')+' Hz';
   $('bat').textContent=t.bat>2?t.bat.toFixed(2)+'V':'-';$('bat').className=t.bat>2&&t.bat<3.5?'bad':'';
   $('rssi').textContent=t.rssi||'-';$('rssi').className=t.rssi&&t.rssi<-75?'bad':'';
   $('cam').textContent=t.fps.toFixed(0)+(t.cr?' R'+t.cr:'');$('cam').className=t.fps<5?'bad':'';if(t.cls)$('cls').textContent=t.cls+(t.cap?' '+(t.cap/1000).toFixed(2):'')+(t.st<100?' ◆'+t.st+'%':'');if(t.cap)cap=t.cap;if(t.v!=null)carV+=(Math.max(0,t.v)-carV)*.3;if(t.fs)carV=0;$('st').textContent=t.fs?'STOP':'LIVE';$('st').className=t.fs?'bad':'';return;}
  const b=new DataView(e.data);if(b.getUint8(0)==2){const rtt=performance.now()-b.getFloat64(1,true);pings.push(rtt);if(pings.length>20)pings.shift();
   const s=[...pings].sort((a,b)=>a-b);$('ping').textContent=s[s.length>>1].toFixed(0)+'ms';}
 };
}
const pings=[];
function raw(buf){if(ctl&&ctl.readyState==1)ctl.send(buf)}
function send(buf){if(delay)setTimeout(()=>raw(buf),delay);else raw(buf)}
// v0.7: a command goes out the moment the finger moves (at most one per 8 ms), not on the next 20 ms tick
// (that tick added 10 ms on average). The 20 ms tick stays as the heartbeat the car's failsafe expects.
let lastTx=0,txT=0;
function cmd(){const b=new Uint8Array(6);seq=(seq+1)&65535;b[0]=1;b[1]=seq&255;b[2]=seq>>8;
 b[3]=Math.round(steer*100)&255;b[4]=Math.round(thr*100)&255;b[5]=lights?1:0;lastTx=performance.now();send(b.buffer)}
function cmdNow(){const w=8-(performance.now()-lastTx);if(w<=0){clearTimeout(txT);txT=0;cmd()}else if(!txT)txT=setTimeout(()=>{txT=0;cmd()},w)}
setInterval(()=>{if(performance.now()-lastTx>=18)cmd()},20);
setInterval(()=>{const b=new ArrayBuffer(9),d=new DataView(b);d.setUint8(0,2);d.setFloat64(1,performance.now(),true);send(b)},250);
connectCtl();

// video
const cv=$('v'),cx=cv.getContext('2d',{alpha:false,desynchronized:true}); // desynchronized: Chrome draws without waiting for the compositor
// crop: full width (all 55 deg), rows chosen so the body in front of the lens (its top edge is frame row HOOD at the
// centre; GT-R shell, lens z 24.8, tilt 6 deg) fills HOOD_SHARE of the screen; the sky goes under the HUD. CSS only: no latency.
const HOOD=0.513,HOOD_SHARE=0.30,ad=$('ad');
function crop(){const r=(cv.width/cv.height)||4/3,a=innerWidth/innerHeight;let p='50% 50%';
 if(a>r){const k=r/a,top=Math.max(0,Math.min(1-k,HOOD-(1-HOOD_SHARE)*k));p='50% '+(100*top/(1-k)).toFixed(1)+'%'}
 cv.style.objectPosition=ad.style.objectPosition=p;ad.style.display=Math.abs(r-4/3)<.01?'':'none'} // the ad mask is for 4:3 frames
addEventListener('resize',crop);crop();
// hood ad: drawn once on an overlay with the same crop as the video, clipped to the body as the lens sees it
// (cad/hood_ad.py), starting 2% of the frame below the body edge so the edge stays visible and a +-1 deg camera
// mount still never puts it over the road. The body is ~14 mm from the lens: a real sticker there is out of focus.
const AD={name:'GLANCE',tag:'VEXAR PARTNER'};
const EDGE=[.538,.536,.534,.532,.53,.527,.525,.522,.52,.518,.518,.517,.516,.515,.514,.514,.513,.514,.514,.515,.516,.517,.518,.518,.52,.522,.525,.527,.53,.532,.534,.536,.538];
function drawAd(){const c=ad.getContext('2d'),W=ad.width,H=ad.height,n=EDGE.length-1,o=0.02,P=(i,d)=>[i/n*W,(EDGE[i]+d)*H];
 c.clearRect(0,0,W,H);c.beginPath();c.moveTo(0,H);for(let i=0;i<=n;i++)c.lineTo(...P(i,o));c.lineTo(W,H);c.closePath();
 c.fillStyle='#0d0e10';c.fill();c.save();c.clip();
 c.beginPath();for(let i=0;i<=n;i++)c.lineTo(...P(i,o+.004));c.strokeStyle='#0088FF';c.lineWidth=H*.006;c.stroke();
 c.textAlign='center';c.textBaseline='alphabetic';c.fillStyle='#ffffff';c.font='italic 900 '+Math.round(H*.05)+'px system-ui,Arial,sans-serif';
 c.fillText(AD.name,W/2,H*(EDGE[n>>1]+o+.074));
 c.fillStyle='#9AA1AC';c.font='700 '+Math.round(H*.016)+'px ui-monospace,monospace';c.fillText(AD.tag,W/2,H*(EDGE[n>>1]+o+.025));c.restore()} // the name ends above the button bar on 16:9 to 20:9 phones
drawAd();
const probe=document.createElement('canvas');probe.width=32;probe.height=24;const px=probe.getContext('2d',{willReadFrequently:true});
let frames=0,onFrame=null,lastFrame=0;
// v0.7: newest frame wins. One decode at a time; a frame that arrives during a decode replaces the waiting one,
// so a slow phone drops frames instead of falling behind, and an older frame can never be drawn after a newer one.
let pending=null,decoding=false;
// v0.9: two JPEG decoders; the faster one on this phone wins. ImageDecoder (WebCodecs) skips the Blob, where the
// browser has it; createImageBitmap is everywhere. The first 30 frames alternate, then the lower median is kept.
const HAS_ID=typeof ImageDecoder=='function',trial={bm:[],id:[]};let decMode=HAS_ID?'id':'bm',decPick=!HAS_ID,decMs=0,hz=0;
function decode(data,m){if(m=='id'){const d=new ImageDecoder({data,type:'image/jpeg'});return d.decode().then(r=>{d.close();return r.image})}
 return createImageBitmap(new Blob([data],{type:'image/jpeg'}))}
const med=a=>a.slice().sort((x,y)=>x-y)[a.length>>1];
function decodeNext(){const f=pending;if(!f){decoding=false;return}pending=null;decoding=true;
 const m=decPick?decMode:(trial.bm.length<=trial.id.length?'bm':'id'),t0=performance.now();
 decode(f.data,m).then(bm=>{const w=bm.displayWidth||bm.width,h=bm.displayHeight||bm.height;
  if(cv.width!=w){cv.width=w;cv.height=h;crop()}
  cx.drawImage(bm,0,0);frames++;lastFrame=performance.now();const dt=lastFrame-t0;decMs=decMs?decMs*.9+dt*.1:dt;
  if(!decPick){trial[m].push(dt);if(trial.bm.length>=15&&trial.id.length>=15){decMode=med(trial.id)<med(trial.bm)?'id':'bm';decPick=true}}
  if(onFrame){px.drawImage(bm,0,0,32,24);const d=px.getImageData(0,0,32,24).data;let s=0;for(let i=0;i<d.length;i+=4)s+=d[i]+d[i+1]+d[i+2];onFrame(s/(d.length/4*3),f.t)}
  bm.close();}).catch(()=>{if(m=='id'){decMode='bm';decPick=true}}).finally(decodeNext)}
// screen refresh: a 120 Hz screen waits half as long for the next refresh as a 60 Hz one. Measured, shown in CAM's tooltip.
// v0.10: iOS halves it in Low Power Mode (up to 17 ms more per frame): the page says so. Measured again on every return.
function measureHz(){let n=0,t0=0;const tick=t=>{if(!t0)t0=t;if(++n>60){hz=Math.round(60000/(t-t0));$('slow').style.display=hz<45?'':'none';return}requestAnimationFrame(tick)};requestAnimationFrame(tick)}
measureHz();document.addEventListener('visibilitychange',()=>{if(!document.hidden)measureHz()});
function connectVid(){
 vid=new WebSocket('ws://'+host+':81/video');vid.binaryType='arraybuffer';
 vid.onclose=()=>setTimeout(connectVid,700);
 vid.onmessage=e=>{const t=performance.now();
  const u=new Uint8Array(e.data),n=u.length;if(n<4||u[n-2]!=255||u[n-1]!=217)return; // v0.10: a frame the car gave up on: no JPEG end marker
  const show=()=>{pending={data:e.data,t};if(!decoding)decodeNext()};
  if(delay)setTimeout(show,delay);else show();
 };
}
connectVid();
// video watchdog: no frame for 1.5 s while connected -> reconnect the video socket
setInterval(()=>{if(vid&&vid.readyState==1&&performance.now()-lastFrame>1500){lastFrame=performance.now();try{vid.close()}catch(e){}}},500);
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&vid&&vid.readyState!=1){try{vid.close()}catch(e){}}});
setInterval(()=>{$('fps').textContent=frames;frames=0},1000);

// touch pads: left = steer (x), right = throttle (y). Spring back on release.
// v0.13: the same numbers as the app's simulator (app_ui/app/feel.js), found in firmware/tools/feel_sim.mjs. Travel in CSS px
// (about 0.16 mm each), equal on every phone. Nothing here waits or smooths over time: the command leaves with the touch event.
const FEEL={steer:{travel:[66,66],dead:2,curve:[.25,.25],slack:12},thr:{travel:[34,64],dead:3,curve:[.2,-.1],slack:40}};
function feel(c){let o=0;return{down:p=>{o=p;return[0,0]},move:p=>{let d=p-o;const i=d>0?1:0,e=c.travel[i]+c.slack,s=Math.sign(d);if(Math.abs(d)>e){o+=d-s*e;d=s*e}
 const a=Math.abs(d),u=a<=c.dead?0:Math.min(1,(a-c.dead)/(c.travel[i]-c.dead));return[s*((1-c.curve[i])*u+c.curve[i]*u**3)||0,d/c.travel[i]]}}}
const buzz=p=>{try{navigator.vibrate&&navigator.vibrate(p)}catch(e){}}; // iPhones have no vibration for web pages
// What the thumbs feel: the same pulses as the simulator (app_ui/app/touch.js), worked out after the command has left. The car has no
// sensor for kerbs or knocks, so here only what follows from the command and the speed is felt: the weight of the steering, the brake, the tyres at their limit.
const weight=x=>{const q=1-Math.cbrt(1-Math.min(1,Math.abs(x)));return q*(1-q)**3/.10546875};
const PULSE={notch:[10,2],scrub:[12,3],brake:[14,3],centre:[12,4],stop:[16,6]};
function touch(play){let until=-1e9,rank=0,far=0,at={},side={},last={};
 const pulse=(k,now)=>{const[ms,r]=PULSE[k];if(now<until+14&&r<=rank)return false;until=now+ms;rank=r;play(ms,k);return true};
 const every=(k,mm,now)=>{if(last[k]===undefined||far-last[k]>=mm)if(pulse(k,now))last[k]=last[k]!==undefined&&far-last[k]<2*mm?last[k]+mm:far};
 return{free:a=>{side[a]=at[a]=0;at[a+'End']=false},
  stick:(a,v,raw,load,now)=>{const d=Math.sign(v),was=side[a]||0;if(d!==was){side[a]=d;at[a]=raw;if(was)pulse('centre',now);return}
   const end=Math.abs(v)>=1;if(end!==(at[a+'End']||false)&&(end||Math.abs(v)<.9)){at[a+'End']=end;if(end)pulse('stop',now);return}
   if(end||Math.abs(raw-(at[a]||0))<(a=='steer'?.36-.2*load:v<0?.2:.34))return;at[a]=raw;if(a=='thr'||load>.15)pulse('notch',now)},
  road:(v,dt,slip,brake,now)=>{far+=Math.abs(v)*dt;if(Math.abs(v)<120)return;if(brake>.45&&Math.abs(v)>250)every('brake',110-40*brake,now);else if(slip>.58)every('scrub',90-52*Math.min(1,(slip-.58)/.42),now)}}}
// The knob shows the thumb, the ring shows the command. Near the end the knob gets heavy and stops; let go and it springs back. Only a drawing.
const knobAt=(r,w=0)=>{const a=Math.abs(r)*(1-.22*w);return Math.sign(r)*(a<.7?a:.7+.38*(1-Math.exp(-(a-.7)/.38)))};
function stick(el,x){const pt=(r,d)=>{const a=d*Math.PI/180;return (100+r*Math.sin(a)).toFixed(1)+' '+(100-r*Math.cos(a)).toFixed(1)},
 arc=(r,a,b)=>'M'+pt(r,a)+'A'+r+' '+r+' 0 0 '+(b>a?1:0)+' '+pt(r,b),m0=x?90:0,C=x?['#3aa5ff','#3aa5ff']:['#E4FF00','#ff4a4a'],id='k'+(x?'x':'y');
 const half=(m,c)=>'<g stroke="'+c+'" stroke-linecap="round"><path stroke-width="2.5" stroke-opacity=".6" d="'+arc(88,m-86,m-47)+arc(88,m-43,m+43)+arc(88,m+47,m+86)+arc(40,m-84,m-5)+arc(40,m+5,m+84)+'"/>'+
  '<g class="lit" stroke-linecap="butt" stroke-dasharray="1 2" stroke-dashoffset="1">'+[1,-1].map(s=>[[13,.28],[6,1]].map(w=>'<path pathLength="1" stroke-width="'+w[0]+'" stroke-opacity="'+w[1]+'" d="'+arc(88,m,m+86*s)+'"/>').join('')).join('')+
  '</g><path transform="rotate('+m+' 100 100)" d="M93 32.5L100 25.5L107 32.5" stroke-width="3" stroke-linejoin="round"/></g>';
 el.querySelector('.stick').insertAdjacentHTML('beforeend','<svg viewBox="0 0 200 200" fill="none"><defs><radialGradient id="'+id+'" cx=".5" cy=".32" r=".75"><stop offset="0" stop-color="#4a515b"/><stop offset=".6" stop-color="#1d2127"/><stop offset="1" stop-color="#0c0e11"/></radialGradient></defs>'+
  '<circle cx="100" cy="100" r="98" fill="#0c0e11" fill-opacity=".62" stroke="#fff" stroke-opacity=".22" stroke-width="1.5"/><circle cx="100" cy="100" r="66" fill="#0c0e11" fill-opacity=".5" stroke="#fff" stroke-opacity=".12"/>'+
  '<path d="'+[45,135,225,315].map(a=>'M'+pt(44,a)+'L'+pt(82,a)).join('')+'" stroke="#fff" stroke-opacity=".16"/>'+half(m0,C[0])+half(m0+180,C[1])+
  '<g class="k"><circle cx="100" cy="100" r="31" fill="url(#'+id+')" stroke="#fff" stroke-opacity=".5" stroke-width="1.5"/><circle cx="100" cy="100" r="21" stroke="#fff" stroke-opacity=".4" stroke-width="1.6" stroke-dasharray=".1 4.3" stroke-linecap="round"/></g></svg>');
 const k=el.querySelector('.k'),L=el.querySelectorAll('.lit');
 return(v,r,w=0)=>{const d=knobAt(r==null?v:r,r==null?0:w)*58;k.style.transition=r==null?'transform '+(.22-.11*w).toFixed(2)+'s cubic-bezier(.2,1.5,.45,1)':'none';k.style.transform=x?'translate('+d+'px,0)':'translate(0,'+-d+'px)';L[0].setAttribute('stroke-dashoffset',1-Math.max(0,v));L[1].setAttribute('stroke-dashoffset',1-Math.max(0,-v))}}
const drawS=stick($('steer'),true),drawT=stick($('thr'),false);
function pad(el,x,c,fn){let id=null;const k=feel(c),at=e=>x?e.clientX:-e.clientY;
 el.addEventListener('pointerdown',e=>{if(id!==null)return;id=e.pointerId;el.setPointerCapture(id);k.down(at(e));fn(0,0)});
 const move=e=>{if(e.pointerId!==id)return;const[v,r]=k.move(at(e));fn(v,r)};
 // v0.10: pointermove waits for the next screen refresh; Chrome's pointerrawupdate (https pages only) does not
 el.addEventListener('onpointerrawupdate' in window?'pointerrawupdate':'pointermove',move);
 const up=e=>{if(e.pointerId!==id)return;id=null;fn(0)};
 el.addEventListener('pointerup',up);el.addEventListener('pointercancel',up);el.addEventListener('lostpointercapture',up);return()=>{id=null;fn(0)}}
// the car's speed as its own firmware works it out (driveUpdate), put right by every telemetry message
let cap=1250,carV=0,slip=0,heavy=0,gone=false,mt=performance.now();
const T=touch(ms=>buzz(ms)),felt=(a,v,r)=>r==null?T.free(a):T.stick(a,v,r,heavy,performance.now());
setInterval(()=>{const now=performance.now(),dt=Math.min(.1,(now-mt)/1000);mt=now;if(gone){carV=0;heavy=slip=0;return}
 const g=Math.max(0,thr)*cap;carV+=g>carV?(g-carV)*Math.min(1,dt/.3):-Math.min((carV-g)*Math.min(1,dt/.15),(2000+1900*Math.max(0,-thr))*dt);
 const d=Math.abs(.5*steer+.5*steer**3)*25*Math.PI/180;slip=(carV/1000)**2*Math.tan(d)/.0615/(.9*9.81);heavy=weight(slip)*Math.min(1,carV/300);
 T.road(carV,dt,slip,Math.max(0,-thr),now)},20);
const offS=pad($('steer'),true,FEEL.steer,(v,r)=>{steer=v;cmdNow();drawS(v,r,heavy);felt('steer',v,r)}); // the command leaves first, the drawing and the vibration follow
const offT=pad($('thr'),false,FEEL.thr,(v,r)=>{thr=v;cmdNow();drawT(v,r,0);felt('thr',v,r)});
$('lights').onclick=()=>{lights=!lights;$('lights').classList.toggle('on',lights);cmdNow()};
document.addEventListener('visibilitychange',()=>{if(document.hidden){offS();offT()}});
addEventListener('blur',()=>{offS();offT()}); // a call or a notification: neutral at once, and a thumb still on the glass must press again

// latency test
$('lat').onclick=()=>$('panel').style.display='block';
$('close').onclick=()=>$('panel').style.display='none';
$('dl').oninput=e=>{delay=+e.target.value;$('dlv').textContent=delay};
$('fs').onchange=$('ex').onchange=()=>{const f=+$('fs').value,q=f==5?14:(f==7?16:18);raw(new Uint8Array([3,f,q,255,1,+$('ex').value]).buffer)};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function pct(a,p){const s=[...a].sort((x,y)=>x-y);return s[Math.min(s.length-1,Math.floor(p*s.length))]}
// Two times per flash, both from the moment the flash is on the screen (two refreshes after the change):
//   arrival: the frame with the flash reached the page. This is what the log's 2026-12-13 numbers are.
//   screen:  that frame, decoded and drawn, is on the screen (again two refreshes after the draw): the true glass-to-glass.
const shown=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(performance.now()))));
const FLASHES=40;
$('go').onclick=async()=>{
 const res=$('res'),fl=$('flash'),arr=[],scr=[];res.textContent='…';
 let base=0,n=0;onFrame=b=>{base+=b;n++};await sleep(1000);base/=Math.max(1,n);
 for(let i=0;i<FLASHES;i++){
  let t0=0;
  const p=new Promise(r=>{onFrame=(b,t)=>{if(t0&&b>base+40){onFrame=()=>{};shown().then(s=>r([t,s]))}};setTimeout(()=>r(null),1500)});
  fl.style.display='block';t0=await shown();
  const got=await p;fl.style.display='none';
  if(got){arr.push(got[0]-t0);scr.push(got[1]-t0)}
  res.textContent=(i+1)+'/'+FLASHES+'  '+(got?(got[1]-t0).toFixed(0)+' ms':'miss');
  await sleep(400+Math.random()*300);
 }
 onFrame=null;
 if(scr.length<FLASHES/2){res.textContent=lang=='he'?'לא זוהו מספיק הבהובים. קרבו את המצלמה למסך.':'Not enough flashes detected. Move the camera closer.';return}
 const pp=pings.length?pct(pings,.5)/2:0,f=x=>'<b>'+x.toFixed(0)+'</b>';
 res.innerHTML='GLASS-TO-GLASS p50 '+f(pct(scr,.5))+' ms · p95 '+f(pct(scr,.95))+' ms ('+scr.length+'/'+FLASHES+')<br>'+
  'to arrival p50 '+f(pct(arr,.5))+' ms · p95 '+f(pct(arr,.95))+' ms (2026-12-13 log)<br>'+
  'CONTROL one-way ≈ '+f(pp)+' ms (ping/2)<br>'+
  'TOTAL loop ≈ '+f(pct(scr,.5)+pp)+' ms · added delay '+delay+' ms · screen '+(hz||'?')+' Hz';
};
</script></body></html>
)HTML";
