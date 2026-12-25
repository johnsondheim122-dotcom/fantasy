const {chromium}=require('playwright');
const U=`https://www.bettingpros.com/nfl/odds/spread/
https://www.bettingpros.com/nfl/props/
https://www.cbssports.com/fantasy/football/stats/QB/2026/16/projections/ppr/
https://www.draftsharks.com/weekly-rankings/16/flex/ppr
https://www.scoresandodds.com/nfl/consensus-picks
https://vsin.com/nfl/
https://og.com/pro-football-hub/all
https://polymarket.com/sports/nfl`.split('\n');
const A=['https://api.elections.kalshi.com/trade-api/v2/markets?series_ticker=KXNFLGAME&status=open&limit=5','https://gamma-api.polymarket.com/events?limit=1','https://api.sleeper.app/v1/state/nfl','https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv'];
(async()=>{
 for(const u of A){const r=await fetch(u).catch(e=>({status:e.message}));console.log(r.status,new URL(u).host)}
 const b=await chromium.launch(),c=await b.newContext({viewport:{width:1280,height:900},timezoneId:'America/New_York'});
 await Promise.all(U.map(async u=>{const p=await c.newPage();const r=await p.goto(u,{waitUntil:'domcontentloaded',timeout:45000}).catch(e=>({status:()=>e.message.split('\n')[0]}));await p.waitForTimeout(6000);
  const t=await p.evaluate(()=>document.body.innerText).catch(()=>'');console.log(r&&r.status(),u,'| text',t.length,'| numbers',(t.match(/[+-]?\d+\.\d|[+-]\d{3}/g)||[]).length,'|',(await p.title().catch(()=>'')).slice(0,60))}));
 await b.close()})();
