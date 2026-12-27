// pictures of parts of the network diagram: node diagram.js FILE PREFIX '["x y w h",...]'
const { chromium } = require('playwright');
(async()=>{const [,,f,pre,boxes]=process.argv,b=await chromium.launch(),p=await b.newPage({viewport:{width:1400,height:900},deviceScaleFactor:2});
p.on('pageerror',e=>console.log('ERR',e.message));await p.route(/^https?:/,r=>r.abort());await p.goto('file://'+require('path').resolve(f));await p.waitForTimeout(1200);
const bs=JSON.parse(boxes);for(let i=0;i<bs.length;i++){const h=await p.evaluateHandle(v=>{document.getElementById('zz')?.remove();const s=document.getElementById('map').cloneNode(true),d=document.createElement('div');d.id='zz';const [x,y,w,h]=v.split(' ').map(Number);s.setAttribute('viewBox',v);s.setAttribute('width',1400);s.setAttribute('height',1400*h/w);s.style.cssText='width:1400px;height:'+1400*h/w+'px';d.style.cssText='position:absolute;left:0;top:0;z-index:99999;background:var(--paper)';d.appendChild(s);document.body.appendChild(d);return d},bs[i]);await h.asElement().screenshot({path:`${pre}${i}.png`})}
await b.close()})();
