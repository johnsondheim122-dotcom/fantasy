// Funny Money: reads the public betting splits shown on ScoresAndOdds and writes splits.json
import {chromium} from 'playwright-core';
import fs from 'fs';
import {createRequire} from 'module';
const C=createRequire(import.meta.url)('./core.cjs');
const L={nfl:'nfl',nba:'nba',cfb:'ncaaf',cbb:'ncaab',nhl:'nhl',mlb:'mlb',wnba:'wnba'},out={at:Date.now()};
/* every pregame line and season average, kept for two days so games can still be bet after they start */
{const RAW='https://raw.githubusercontent.com/johnsondheim122-dotcom/fantasy/refs/heads/funny-feed/lines.json',J=async u=>{const r=await fetch(u,{signal:AbortSignal.timeout(25000)});if(!r.ok)throw new Error(r.status);return r.json()};
 let P={};try{P=await J(RAW+'?t='+Date.now())}catch(e){console.log('no earlier lines',String(e))}
 const day=n=>new Date(Date.now()-11*36e5+n*864e5).toISOString().slice(0,10).replaceAll('-','');let n=0;
 for(const [k,l] of Object.entries(C.LG))if(l.p)for(const q of l.wk?[l.q||'']:[day(0),day(1)].map(d=>'dates='+d+(l.q?'&'+l.q:'')))try{
  for(const ev of (await J(`https://site.api.espn.com/apis/site/v2/sports/${l.p}/scoreboard?${q}`)).events||[]){const g=C.norm(ev,k);if(!g||g.st!=='pre'||!g.o)continue;n++;
   const v=[g.o.sp.h?.[0]??null,(g.o.tot.o||g.o.tot.u)?.[0]??null,g.o.ml.h,g.o.ml.a],s=JSON.stringify(v),old=P[g.id],H=old?.H||[];if(!H.length&&g.o.open){const z=g.o.open;H.push([0,z.sp.h?.[0]??null,(z.tot.o||z.tot.u)?.[0]??null,z.ml.h,z.ml.a])}if(old?.s!==s)H.push([Date.now(),...v]);
   P[g.id]={s,H:H.slice(-40),o:g.o,at:g.start,L:/hockey|baseball/.test(l.p)?0:[g.a.ld,g.h.ld,g.a.rec,g.h.rec]}}}catch(e){console.log(k,'lines failed',String(e).slice(0,120))}
 for(const i in P)if(P[i].at<Date.now()-1728e5)delete P[i];console.log('lines',n,'pregame,',Object.keys(P).length,'kept');fs.writeFileSync('lines.json',JSON.stringify(P))}
const b=await chromium.launch({channel:'chrome'});
for(const [k,s] of Object.entries(L)){const p=await b.newPage();try{
  const r=await p.goto(`https://www.scoresandodds.com/${s}/consensus-picks`,{waitUntil:'domcontentloaded',timeout:45000});
  if(!r?.ok()){console.log(k,'status',r?.status());continue}
  await p.waitForSelector('[class*="consensus-table-spread"]',{timeout:12000,state:'attached'}).catch(()=>{});
  const g=await p.evaluate(()=>{const T=e=>(e?.textContent||'').replace(/\s+/g,' ').trim(),C=x=>[...document.querySelectorAll(`.consensus-table-${x}--0`)],P=x=>{if(!x)return[];const v=[...x.querySelectorAll('.trend-graph-percentage')].flatMap(e=>{const k=[...e.children];return(k.length===2?k:[e]).map(q=>{const m=T(q).match(/\d+(?=\s*%)/);return m?+m[0]:null})});if(v.length!==4)return[];for(const i of[0,2]){if(v[i]==null&&v[i+1]!=null)v[i]=100-v[i+1];if(v[i+1]==null&&v[i]!=null)v[i+1]=100-v[i]}return v.includes(null)?[]:v},A=C('spread'),B=C('total'),M=C('moneyline');
    return A.map((x,i)=>{const h=x.querySelector('.event-header')||x.closest('.trend-card')?.querySelector('.event-header'),im=[...(h?.querySelectorAll('img')||[])].map(q=>q.alt),s=[...x.querySelectorAll('strong')].map(T),ab=q=>(q||'').split(' (')[0];return{an:im[0]||'',hn:im[im.length-1]||'',a:ab(s[0]),h:ab(s[1]),head:T(h),sp:P(x),tot:P(B[i]),ml:P(M[i])}})});
  out[k]=g.filter(x=>x.sp.length===4||x.ml.length===4);console.log(k,g.length,'games',JSON.stringify(g[0]||null))
 }catch(e){console.log(k,'failed',String(e).slice(0,160))}finally{await p.close()}}
await b.close();
if(!Object.keys(L).some(k=>out[k]?.length)){console.log('no splits read');fs.writeFileSync('splits.json','{"at":0}');process.exit(0)}
fs.writeFileSync('splits.json',JSON.stringify(out));
