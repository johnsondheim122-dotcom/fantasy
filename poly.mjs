const G='https://gamma-api.polymarket.com/',t=h=>new Date(Date.now()+h*36e5).toISOString().slice(0,19)+'Z';let ids=[];
for(const tag of['nba','nfl','nhl','cfb','cbb','ncaa-basketball']){const r=await fetch(G+`events/keyset?tag_slug=${tag}&closed=false&limit=20&start_time_min=${t(-6)}&start_time_max=${t(12)}`);const j=await r.json().catch(()=>({}));const E=(j.events||[]).filter(e=>/ vs/.test(e.title));console.log('==',tag,r.status,E.length,r.headers.get('cache-control'));
 for(const e of E.slice(0,4)){const M=e.markets||[],c={};for(const m of M)c[m.sportsMarketType]=(c[m.sportsMarketType]||0)+1;console.log(' ',e.slug,'|',e.title,'|',e.startTime,e.live,e.score,e.period,e.elapsed,'gameId',e.gameId,M.length,JSON.stringify(c));
  for(const k of Object.keys(c).slice(0,5)){const m=M.find(m=>m.sportsMarketType===k);console.log('     ',k,m.question,m.line,m.outcomes,m.outcomePrices,m.bestBid,m.bestAsk,m.acceptingOrders)}
  const m=M.find(m=>m.sportsMarketType==='moneyline');if(m&&e.live)ids.push(...JSON.parse(m.clobTokenIds))}}
console.log('ws ids',ids.length);
const w=new WebSocket('wss://ws-subscriptions-clob.polymarket.com/ws/market');let n=0;const t0=Date.now();w.onopen=()=>{console.log('open',Date.now()-t0);w.send(JSON.stringify({assets_ids:ids.slice(0,40),type:'market'}))};w.onmessage=m=>{n++;if(n<7)console.log(Date.now()-t0,String(m.data).slice(0,500))};w.onerror=e=>console.log('ws err',e.message);
await new Promise(r=>setTimeout(r,12000));console.log('messages in 12s',n);process.exit(0)
