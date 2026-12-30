import {chromium} from 'playwright-core';
const b=await chromium.launch({channel:'chrome'}),cx=await b.newContext({viewport:{width:1280,height:900},timezoneId:'America/New_York'});
for(const u of ['ncaab/odds/spread/','ncaab/odds/spread/?date=2026-12-30','ncaaf/odds/spread/']){const p=await cx.newPage(),seen=[];p.on('request',r=>{if(/v3\//.test(r.url()))seen.push(decodeURIComponent(r.url()).slice(0,420))});
 const r=await p.goto('https://www.bettingpros.com/'+u,{waitUntil:'domcontentloaded',timeout:4e4});const h=await r.text();console.log('##',u,r.status(),'offers in page',(h.match(/"event_id":\d+/g)||[]).length,new Set(h.match(/"event_id":\d+/g)||[]).size);
 for(let i=0;i<25;i++){await p.mouse.wheel(0,1800);await p.waitForTimeout(350)}
 console.log([...new Set(seen)].join('\n'));
 console.log(await p.evaluate(()=>[...document.querySelectorAll('select,button,[role=tab],[role=combobox]')].map(x=>(x.innerText||x.getAttribute('aria-label')||'').replace(/\s+/g,' ').trim()).filter(Boolean).slice(0,60).join(' | ')));
 console.log('rows',await p.evaluate(()=>document.body.innerText.split('\n').filter(Boolean).slice(30,130).join(' / ').slice(0,2500)));await p.close()}
await b.close();
