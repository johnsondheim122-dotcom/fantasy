// Funny Money: reads FanDuel's and DraftKings' pregame numbers off BettingPros' public odds pages and writes books.json
import {chromium} from 'playwright-core';
import fs from 'fs';
import {createRequire} from 'module';
import {rows} from './sharp.mjs';
const C=createRequire(import.meta.url)('./core.cjs'),RAW='https://raw.githubusercontent.com/johnsondheim122-dotcom/fantasy/refs/heads/funny-feed/books.json';
const SITE={nfl:'nfl',nba:'nba',cfb:'ncaaf',cbb:'ncaab',nhl:'nhl',mlb:'mlb',wnba:'wnba'},BOOK={10:'FD',12:'DK'},T0=Date.now(),now=T0;
const KIND={hoop:{points:'pts',rebounds:'reb',assists:'ast',threes:'3pm','points-assists-rebounds':'pra',steals:'stl',blocks:'blk'},
 nfl:{'touchdown-scored':'td','passing-yards':'pyd','rushing-yards':'ruy','receiving-yards':'rcy',receptions:'rec','passing-touchdowns':'ptd','passing-completions':'cmp','rushing-attempts':'car','first-touchdown-scored':'ftd'}};
const nk=s=>String(s||'').normalize('NFKD').toLowerCase().replace(/\bst\.?(?=\s|$)/g,'state').replace(/[^a-z0-9]/g,''),pk=C.pkey;
const J=async u=>{const r=await fetch(u,{signal:AbortSignal.timeout(25000)});if(!r.ok)throw new Error(r.status);return r.json()};
let old={g:{},p:{},pt:{}};try{old={...old,...await J(RAW+'?t='+now)}}catch(e){console.log('no earlier books file',String(e))}
const FR={},out={at:now,g:{},p:{},pt:{...old.pt}},GM={},day=n=>new Date(now-9*36e5+n*864e5).toISOString().slice(0,10);
for(const [k,l] of Object.entries(C.LG)){if(!SITE[k])continue;GM[k]=[];for(const q of l.wk?[l.q||'']:[day(0),day(1)].map(d=>'dates='+d.replaceAll('-','')+(l.q?'&'+l.q:'')))try{for(const ev of (await J(`https://site.api.espn.com/apis/site/v2/sports/${l.p}/scoreboard?${q}`)).events||[]){const g=C.norm(ev,k);if(g?.st==='pre'&&g.start>now-6e5&&!GM[k].some(x=>x.id===g.id))GM[k].push(g)}}catch(e){console.log(k,'board failed',String(e))}}
const b=await chromium.launch({channel:'chrome'}),cx=await b.newContext({viewport:{width:1280,height:900},timezoneId:'America/New_York'});
await cx.route('**/*',r=>/image|media|font/.test(r.request().resourceType())?r.abort():r.continue());
const dig=(o,f)=>{if(!o||typeof o!=='object')return;if(Array.isArray(o.offers))f(o.offers);for(const k in o)dig(o[k],f)};
async function read(u,max){const p=await cx.newPage(),O=new Map();let at=Date.now();const add=L=>{for(const o of L)if(o?.selections&&!O.has(o.id)){O.set(o.id,o);at=Date.now()}};
 p.on('response',async r=>{if(/\/v3\/offers\?/.test(r.url()))try{add((await r.json()).offers||[])}catch(e){}});
 try{const r=await p.goto('https://www.bettingpros.com/'+u,{waitUntil:'domcontentloaded',timeout:40000});if(!r?.ok()){console.log(u,'status',r?.status());return[]}
  for(const m of (await r.text()).matchAll(/<script(?![^>]*src)[^>]*>([\s\S]*?)<\/script>/g))if(m[1].includes('"offers":['))try{dig(JSON.parse(m[1]),add)}catch(e){}
  /* college pages open on the Top 25 only: switch to every conference */
  const col=/^ncaa/.test(u)&&/spread|total|moneyline/.test(u);if(col){await p.waitForTimeout(2500);try{await p.locator('button:has-text("Top 25")').first().click({timeout:4000});await p.locator('[role=option]').filter({hasText:/^All( Conferences)?$/}).first().click({timeout:4000});at=Date.now()}catch(e){console.log(u,'stayed on the top 25')}}
  for(const t=Date.now();Date.now()-t<(col?max*2:max)&&Date.now()-at<(col?5000:3500);){if(col)await p.mouse.wheel(0,-1500);await p.waitForTimeout(col?120:0);await p.mouse.wheel(0,col?6000:1800);await p.waitForTimeout(350)}}catch(e){console.log(u,'failed',String(e).slice(0,120))}finally{await p.close()}
 return[...O.values()]}
const same=(t,p)=>{const f=nk(t.f),n=nk(p.name),c=nk(p.team?.city);return n&&f.endsWith(n)&&(nk(p.team?.abbreviation)===nk(t.ab)||(c&&f.startsWith(c.slice(0,4))))};
const main=(s,id)=>{const l=(s.books||[]).find(x=>x.id===id)?.lines?.find(l=>l.main&&l.active&&!l.is_off&&!l.replaced);return l&&l.cost?[l.line,l.cost]:null},half=x=>Math.round(x*2)/2;
for(const [k,site] of Object.entries(SITE)){const L=C.LG[k],soon=GM[k].filter(g=>g.start<now+(L.wk?8*24:38)*36e5);if(!soon.length)continue;
 const days=L.wk?['']:[...new Set(soon.map(g=>new Date(g.start-5*36e5).toISOString().slice(0,10)))].slice(0,2),EV={};let n=0;
 for(const m of ['spread','total','moneyline'])for(const d of days)for(const o of await read(`${site}/odds/${m}/${d?'?date='+d:''}`,14e3)){const P=o.participants||[];
   let e=EV[o.event_id];if(!e&&P.length===2){for(const g of soon){if(same(g.h,P[0])&&same(g.a,P[1]))e={g,h:P[0].id,a:P[1].id};else if(same(g.h,P[1])&&same(g.a,P[0]))e={g,h:P[1].id,a:P[0].id};if(e)break}if(e)EV[o.event_id]=e}
   if(!e)continue;const S=q=>o.selections.find(s=>q(s)),G=out.g[e.g.id]??={at:Date.now()},A=m==='total'?S(s=>s.selection==='over'):S(s=>s.participant===e.h),B=m==='total'?S(s=>s.selection==='under'):S(s=>s.participant===e.a);if(!A||!B)continue;(FR[e.g.id]??={})[{spread:'sp',total:'tot',moneyline:'ml'}[m]]=rows(m,A,B);
   for(const id of [10,12]){const x=main(A,id),y=main(B,id);if(!x||!y)continue;if(m==='spread'){if(x[0]!==-y[0])continue;G.sp={h:x,a:y}}else if(m==='total'){if(x[0]!==y[0])continue;G.tot={o:x,u:y}}else G.ml={h:x[1],a:y[1]};(G.b??={})[m[0]]=BOOK[id];n++;break}}
 console.log(k,soon.length,'games,',Object.keys(EV).length,'matched,',n,'lines',JSON.stringify(out.g[soon[0].id]||null));
 fs.writeFileSync('fair.json',JSON.stringify({at:now,g:FR}));
 // props: once an hour, on days with a game in the next 22 hours
 const K=/nba|wnba/.test(k)?KIND.hoop:KIND[k],next=soon.filter(g=>g.start<now+22*36e5);if(!K||!next.length)continue;
 if(now-(old.pt[k]||0)<52*6e4){for(const g of next)if(old.p[g.id])out.p[g.id]=old.p[g.id];continue}
 const M=Object.entries(K);let c=0;
 for(const [slug,s] of M){if(Date.now()-T0>8*6e4)break;for(const o of await read(`${site}/odds/player-props/${slug}/${days[0]?'?date='+days[0]:''}`,26e3)){const e=EV[o.event_id],P=(o.participants||[])[0];if(!e||!P?.name)continue;
   const ov=o.selections.find(q=>/over|yes/.test(q.selection))||o.selections[0],un=o.selections.find(q=>/under|no$/.test(q.selection));
   for(const id of [10,12]){const x=ov&&main(ov,id),y=un&&main(un,id);if(!x||(!y&&!/^f?td$/.test(s))||(y&&x[0]!==y[0]))continue;((out.p[e.g.id]??={})[pk(P.name)]??={})[s]=[x[0]??.5,x[1],y?y[1]:null,BOOK[id]];c++;break}}}
 if(c)out.pt[k]=now;else for(const g of next)if(old.p[g.id])out.p[g.id]=old.p[g.id];console.log(k,c,'prop lines',JSON.stringify(Object.entries(out.p[next[0].id]||{}).slice(0,3)))}
await b.close();
/* a game this run missed keeps its last numbers for an hour */
for(const i in old.g)if(!out.g[i]&&now-old.g[i].at<36e5)out.g[i]=old.g[i];
fs.writeFileSync('fair.json',JSON.stringify({at:now,g:FR}));fs.writeFileSync('books.json',JSON.stringify(out));console.log('wrote',Object.keys(out.g).length,'games,',Object.keys(out.p).length,'with props, in',Math.round((Date.now()-T0)/1e3),'s');process.exit(0);
