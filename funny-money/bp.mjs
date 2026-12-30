import {chromium} from 'playwright-core';
const b=await chromium.launch({channel:'chrome'}),cx=await b.newContext({viewport:{width:1280,height:900},timezoneId:'America/New_York'});
for(const u of ['ncaab/odds/spread/?date=2026-12-30','ncaaf/odds/spread/']){const p=await cx.newPage();let of=new Set(),ev=new Set();
p.on('request',r=>{const m=/v3\/offers.*event_id=([\d:]+)/.exec(decodeURIComponent(r.url()));if(m)m[1].split(':').forEach(x=>ev.add(x))});p.on('response',async r=>{if(/v3\/offers/.test(r.url()))try{for(const o of (await r.json()).offers)of.add(o.event_id)}catch(e){}});
await p.goto('https://www.bettingpros.com/'+u,{waitUntil:'domcontentloaded',timeout:4e4});await p.waitForTimeout(4000);const t=Date.now();
await p.locator('button:has-text("Top 25")').first().click({timeout:5000}).catch(e=>console.log('click',String(e).slice(0,200)));await p.locator('[role=option]').filter({hasText:/^All( Conferences)?$/}).first().click({timeout:4000}).catch(e=>console.log('c2',String(e).slice(0,300)));
for(let i=0;i<60;i++){await p.mouse.wheel(0,1800);await p.waitForTimeout(350);if(i%15===0)console.log('BP',i,'asked',ev.size,'got',of.size,Date.now()-t)}console.log('BP',u,'asked',ev.size,'got',of.size);await p.close()}
await b.close();
for(const x of ['nfl','nba','nhl','mlb','wnba','ncaa','ncf','ncb','college-football','mens-college-basketball'])console.log('LG',x,(await fetch(`https://a.espncdn.com/i/teamlogos/leagues/500/${x}.png`)).status);
for(const x of ['ncaa/500-dark/130.png','ncaa/500-dark/2717.png','nfl/500-dark/scoreboard/cin.png','nba/500-dark/scoreboard/bkn.png','nhl/500-dark/scoreboard/tor.png','nba/500-dark/bkn.png'])console.log('LG',x,(await fetch(`https://a.espncdn.com/combiner/i?img=/i/teamlogos/${x}&w=60&h=60`)).status);
for(const t of ['atp','wta']){const j=await(await fetch(`https://site.api.espn.com/apis/site/v2/sports/tennis/${t}/rankings`)).json(),R=j.rankings?.[0]?.ranks||[];console.log('LG',t,R.length,JSON.stringify(R[0]).slice(0,900))}
