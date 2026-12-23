const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({channel:'chrome',args:['--autoplay-policy=no-user-gesture-required']});const p=await b.newPage();p.on('pageerror',e=>console.log('PAGEERROR',e.stack));
const T=()=>p.evaluate(()=>[odv.currentTime,odv.paused,odn.textContent,odc.innerText,ods1.innerText,odm.innerText,odg.innerHTML].join(' ; ').replace(/\n/g,'|'));
await p.goto('http://127.0.0.1:8765/#biblioteka');await p.waitForTimeout(4000);console.log(await p.evaluate(()=>lm.textContent));await p.click('.tile');await p.waitForTimeout(1000);
let t=Date.now();await p.click('text=Oglądaj >> nth=0');await p.waitForTimeout(1500);console.log(await T());
await p.waitForFunction(()=>odv.currentTime>1,null,{timeout:600000});console.log('gra po s',(Date.now()-t)/1000,await T());
await p.waitForFunction(()=>odg.children.length>1,null,{timeout:90000}).catch(()=>console.log('BRAK SEGMENTOW'));console.log(await T());
await p.evaluate(()=>0);const r=await (await p.$('#odpas')).boundingBox();await p.mouse.click(r.x+r.width*258/323,r.y+11);await p.waitForTimeout(5000);console.log('ending',await T());
await p.waitForFunction(()=>odn.textContent.endsWith('2')&&odv.currentTime>1,null,{timeout:30000}).catch(()=>console.log('NIE PRZESZLO'));console.log('odc 2 hevc',await T());
await p.click('#odq');await p.waitForTimeout(1500);console.log(await p.evaluate(()=>location.hash));await b.close()})().catch(e=>{console.log('BLAD',e.message);process.exit(1)})
