import {chromium} from 'playwright-core';
const b=await chromium.launch({channel:'chrome'}),c=await b.newContext();const p=await c.newPage();
p.on('response',async r=>{if(/\/v3\/markets/.test(r.url()))try{const j=JSON.parse(await r.text());console.log('MK',r.url(),r.status(),Object.keys(j));const L=j.markets||Object.values(j).find(Array.isArray)||[];console.log('  ',L.map(m=>[m.id,m.slug,m.name].join('~')).join(' ; '))}catch(e){console.log('err',String(e))}});
for(const u of['nba/odds/player-props/points/','nfl/odds/spread/','nhl/odds/spread/','nba/odds/spread/']){const r=await p.goto('https://www.bettingpros.com/'+u,{waitUntil:'domcontentloaded'});await p.waitForTimeout(6000);const L=await p.evaluate(()=>[...new Set([...document.querySelectorAll('a[href*="player-props"]')].map(a=>a.getAttribute('href')))].slice(0,40));console.log('LINKS',u,r.status(),L.join(' '))}
process.exit(0)
