// pictures of the street map in this repository: node map.js '[["name",lat,lon,zoom],...]'
const { chromium } = require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
const T={'.html':'text/html','.js':'text/javascript','.json':'application/json','.woff2':'font/woff2','.webp':'image/webp'},R=path.resolve(__dirname,'../..');
http.createServer((q,r)=>{const f=path.join(R,q.url.split('?')[0]);if(!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':T[path.extname(f)]||''});r.end(fs.readFileSync(f))}).listen(8156);
(async()=>{const b=await chromium.launch();for(const [n,la,lo,z] of JSON.parse(process.argv[2])){const p=await b.newPage({viewport:{width:1100,height:800}});p.on('pageerror',e=>console.log('ERR',e.message));
await p.addInitScript(()=>{let L;Object.defineProperty(window,'L',{configurable:true,get:()=>L,set:v=>{L=v;const t=setInterval(()=>{if(L.Map&&!L.Map.__h){L.Map.__h=1;L.Map.addInitHook(function(){window.__m=this});clearInterval(t)}},0)}})});
await p.route(/cdnjs/,r=>{const c=r.request().url().includes('.css'),g=(process.env.LEAFLET||'/tmp/leaf/package/dist')+'/leaflet.'+(c?'css':'js');let s=fs.readFileSync(g,'utf8');if(!c)s+=';L.Map.addInitHook(function(){window.__m=this});';r.fulfill({body:s,contentType:c?'text/css':'text/javascript'})});
await p.goto('http://localhost:8156/map.html');await p.waitForTimeout(2500);await p.evaluate(([la,lo,z])=>window.__m&&window.__m.setView([la,lo],z,{animate:false}),[la,lo,z]);await p.waitForTimeout(2500);console.log(n,await p.evaluate(()=>!!window.__m));await p.screenshot({path:`map-${n}.png`});await p.close()}
await b.close();process.exit()})();
