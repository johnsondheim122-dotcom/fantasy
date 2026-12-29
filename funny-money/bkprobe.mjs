// Funny Money: reads FanDuel's and DraftKings' pregame numbers off BettingPros' public odds pages and writes books.json
import {chromium} from 'playwright-core';
import fs from 'fs';
import {createRequire} from 'module';
const C=createRequire(import.meta.url)('./core.cjs'),RAW='https://raw.githubusercontent.com/johnsondheim122-dotcom/fantasy/refs/heads/funny-feed/books.json';
const SITE={nfl:'nfl',nba:'nba',cfb:'ncaaf',cbb:'ncaab',nhl:'nhl',mlb:'mlb',wnba:'wnba'},BOOK={10:'FD',12:'DK'},T0=Date.now(),now=T0;
const KIND={hoop:{points:'pts',rebounds:'reb',assists:'ast',threes:'3pm','points-assists-rebounds':'pra',steals:'stl',blocks:'blk'},
 nfl:{'touchdown-scored':'td','passing-yards':'pyd','rushing-yards':'ruy','receiving-yards':'rcy',receptions:'rec','passing-touchdowns':'ptd','passing-completions':'cmp','rushing-attempts':'car','first-touchdown-scored':'ftd'}};
const nk=s=>String(s||'').normalize('NFKD').toLowerCase().replace(/\bst\.?(?=\s|$)/g,'state').replace(/[^a-z0-9]/g,''),pk=C.pkey;
const J=async u=>{const r=await fetch(u,{signal:AbortSignal.timeout(25000)});if(!r.ok)throw new Error(r.status);return r.json()};
let old={g:{},p:{},pt:{}};try{old={...old,...await J(RAW+'?t='+now)}}catch(e){console.log('no earlier books file',String(e))}
const out={at:now,g:{},p:{},pt:{...old.pt}},GM={},day=n=>new Date(now-9*36e5+n*864e5).toISOString().slice(0,10);
for(const [k,l] of Object.entries(C.LG)){if(!SITE[k])continue;GM[k]=[];for(const q of l.wk?[l.q||'']:['dates='+day(0).replaceAll('-',''),'dates='+day(1).replaceAll('-','')])try{for(const ev of (await J(`https://site.api.espn.com/apis/site/v2/sports/${l.p}/scoreboard?${q}`)).events||[]){const g=C.norm(ev,k);if(g?.st==='pre'&&g.start>now-6e5&&!GM[k].some(x=>x.id===g.id))GM[k].push(g)}}catch(e){console.log(k,'board failed',String(e))}}
const b=await chromium.launch({channel:'chrome'}),cx=await b.newContext({viewport:{width:1280,height:900},timezoneId:'America/New_York'});
await cx.route('**/*',r=>/image|media|font/.test(r.request().resourceType())?r.abort():r.continue());
const dig=(o,f)=>{if(!o||typeof o!=='object')return;if(Array.isArray(o.offers))f(o.offers);for(const k in o)dig(o[k],f)};
async function read(u,max){const p=await cx.newPage(),O=new Map();let at=Date.now();const add=L=>{for(const o of L)if(o?.selections&&!O.has(o.id)){O.set(o.id,o);at=Date.now()}};
 p.on('response',async r=>{if(/\/v3\/offers\?/.test(r.url()))try{add((await r.json()).offers||[])}catch(e){}});
 try{const r=await p.goto('https://www.bettingpros.com/'+u,{waitUntil:'domcontentloaded',timeout:40000});if(!r?.ok()){console.log(u,'status',r?.status());return[]}
  for(const m of (await r.text()).matchAll(/<script(?![^>]*src)[^>]*>([\s\S]*?)<\/script>/g))if(m[1].includes('"offers":['))try{dig(JSON.parse(m[1]),add)}catch(e){}
  for(const t=Date.now();Date.now()-t<max&&Date.now()-at<3500;){await p.mouse.wheel(0,1800);await p.waitForTimeout(350)}}catch(e){console.log(u,'failed',String(e).slice(0,120))}finally{await p.close()}
 return[...O.values()]}
const same=(t,p)=>{const f=nk(t.f),n=nk(p.name),c=nk(p.team?.city);return n&&f.endsWith(n)&&(nk(p.team?.abbreviation)===nk(t.ab)||(c&&f.startsWith(c.slice(0,4))))};
const main=(s,id)=>{const l=(s.books||[]).find(x=>x.id===id)?.lines?.find(l=>l.main&&l.active&&!l.is_off&&!l.replaced);return l&&l.cost?[l.line,l.cost]:null},half=x=>Math.round(x*2)/2;

const all={};let named=false;
for(const [k,site] of Object.entries(SITE)){const L=C.LG[k],soon=GM[k].filter(g=>g.start<now+(L.wk?8*24:38)*36e5);if(!soon.length)continue;
 const days=L.wk?['']:[...new Set(soon.map(g=>new Date(g.start-5*36e5).toISOString().slice(0,10)))].slice(0,2),EV={};
 if(!named){named=true;const p=await cx.newPage();p.on('response',async r=>{if(/api\.bettingpros|\/v3\//.test(r.url())&&!/offers/.test(r.url()))console.log('@@ URL',r.url().slice(0,160));if(/books/.test(r.url()))try{console.log('@@ BK',(await r.text()).slice(0,3500))}catch(e){}});await p.goto(`https://www.bettingpros.com/${site}/odds/spread/`,{waitUntil:'load',timeout:45000}).catch(()=>{});const h=await p.content();for(const m of h.matchAll(/"(?:books|sportsbooks)":\[\{.{0,4000}/g))console.log('@@ HB',m[0].slice(0,4000));const im=await p.evaluate(()=>[...new Set([...document.querySelectorAll('img')].map(i=>i.alt+'|'+i.src).filter(x=>/book|logo/i.test(x)))].slice(0,60));console.log('@@ IM',JSON.stringify(im));await p.close()}
 for(const m of ['spread','total','moneyline'])for(const d of days)for(const o of await read(`${site}/odds/${m}/${d?'?date='+d:''}`,14e3)){const P=o.participants||[];if(P.length!==2)continue;
  let e=EV[o.event_id];if(!e){for(const g of soon){if(same(g.h,P[0])&&same(g.a,P[1]))e={g,h:P[0].id,a:P[1].id};else if(same(g.h,P[1])&&same(g.a,P[0]))e={g,h:P[1].id,a:P[0].id};if(e)break}if(e)EV[o.event_id]=e}
  if(!e)continue;const r=(all[e.g.id]??={k,ev:e.g.a.n+' at '+e.g.h.n,s:e.g.start});r[m]=o.selections.map(s=>({w:s.selection||(s.participant===e.h?'h':'a'),o:s.opening_line&&[s.opening_line.line,s.opening_line.cost],b:Object.fromEntries((s.books||[]).map(b=>[b.id,(b.lines||[]).filter(l=>l.main&&l.active&&!l.is_off&&!l.replaced).map(l=>[l.line,l.cost,l.updated||l.created])[0]]).filter(x=>x[1]))}))}}
await b.close();
const cnt={};for(const g of Object.values(all))for(const m of['spread','total','moneyline'])for(const s of g[m]||[])for(const i in s.b)cnt[i]=(cnt[i]||0)+1;console.log('@@ CNT',JSON.stringify(cnt),Object.keys(all).length);
const z=(await import('zlib')).gzipSync(JSON.stringify(all)).toString('base64');for(let i=0;i<z.length;i+=4000)console.log('@@B '+z.slice(i,i+4000));process.exit(0);
