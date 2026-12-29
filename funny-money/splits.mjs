// Funny Money: reads the public betting splits shown on ScoresAndOdds and writes splits.json
import {chromium} from 'playwright-core';
import fs from 'fs';
const L={nfl:'nfl',nba:'nba',cfb:'ncaaf',cbb:'ncaab',nhl:'nhl',mlb:'mlb',wnba:'wnba'},out={at:Date.now()};
const b=await chromium.launch({channel:'chrome'});
for(const [k,s] of Object.entries(L)){const p=await b.newPage();try{
  const r=await p.goto(`https://www.scoresandodds.com/${s}/consensus-picks`,{waitUntil:'domcontentloaded',timeout:45000});
  if(!r?.ok()){console.log(k,'status',r?.status());continue}
  await p.waitForSelector('[class*="consensus-table-spread"]',{timeout:12000,state:'attached'}).catch(()=>{});
  const g=await p.evaluate(()=>{const T=e=>(e?.textContent||'').replace(/\s+/g,' ').trim(),C=x=>[...document.querySelectorAll(`.consensus-table-${x}--0`)],P=x=>x?[...x.querySelectorAll('.trend-graph-percentage')].flatMap(e=>(T(e).match(/\d+(?=\s*%)/g)||[]).map(Number)).slice(0,4):[],A=C('spread'),B=C('total'),M=C('moneyline');
    return A.map((x,i)=>{const h=x.querySelector('.event-header')||x.closest('.trend-card')?.querySelector('.event-header'),im=[...(h?.querySelectorAll('img')||[])].map(q=>q.alt),s=[...x.querySelectorAll('strong')].map(T),ab=q=>(q||'').split(' (')[0];return{an:im[0]||'',hn:im[im.length-1]||'',a:ab(s[0]),h:ab(s[1]),head:T(h),sp:P(x),tot:P(B[i]),ml:P(M[i])}})});
  out[k]=g.filter(x=>x.sp.length===4||x.ml.length===4);console.log(k,g.length,'games',JSON.stringify(g[0]||null))
 }catch(e){console.log(k,'failed',String(e).slice(0,160))}finally{await p.close()}}
await b.close();
if(!Object.keys(L).some(k=>out[k]?.length)){console.log('nothing read, keeping the last file');process.exit(1)}
fs.writeFileSync('splits.json',JSON.stringify(out));
