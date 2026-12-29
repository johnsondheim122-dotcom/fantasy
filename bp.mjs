import {chromium} from 'playwright-core';
const b=await chromium.launch({channel:'chrome'}),c=await b.newContext({viewport:{width:1280,height:900},timezoneId:'America/New_York'});
await c.route('**/*',r=>/image|media|font/.test(r.request().resourceType())?r.abort():r.continue());
for(const u of['nba/odds/spread/?date=2026-12-29','nba/odds/player-props/points/?date=2026-12-29','ncaaf/odds/spread/','ncaab/odds/total/?date=2026-12-29']){const p=await c.newPage();
 p.on('response',async r=>{if(/api\.bettingpros.*(offers|props|events)/.test(r.url()))console.log('  API',r.status(),r.url().slice(0,260))});
 const r=await p.goto('https://www.bettingpros.com/'+u,{waitUntil:'domcontentloaded',timeout:40000}).catch(e=>null);const h=await r.text();console.log('PAGE',u,r.status(),h.length);
 for(const m of h.matchAll(/<script(?![^>]*src)[^>]*>([\s\S]*?)<\/script>/g))if(m[1].length>3000){const s=m[1];const i=s.search(/"offers"|offers\s*[:=]/);console.log('  script',s.length,s.slice(0,120).replace(/\s+/g,' '),'offers@',i,i>=0?s.slice(i,i+700).replace(/\s+/g,' '):'')}
 for(let i=0;i<8;i++){await p.mouse.wheel(0,2500);await p.waitForTimeout(500)}
 console.log('  dom',(await p.evaluate(()=>{const o=document.querySelector('[class*="odds-offer"],[class*="offer"]');return[document.querySelectorAll('[class*="odds-offer"]').length,o&&o.className,o&&o.outerHTML.slice(0,1500)].join(' ## ')})).slice(0,1700));console.log('  text',(await p.evaluate(()=>document.body.innerText.replace(/\s+/g,' '))).slice(600,2000));await p.close()}
process.exit(0)
