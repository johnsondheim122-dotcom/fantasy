// Claude Is Sharp: the opponent. Follows the sharp money: takes the side whose share of the money most outruns its share of the bets.
// Same bank, same rules as the player. Picks and grades itself, writes bot.json. No AI runs here.
import fs from 'fs';
import {createRequire} from 'module';
const C=createRequire(import.meta.url)('./core.cjs'),RAW='https://raw.githubusercontent.com/johnsondheim122-dotcom/fantasy/refs/heads/funny-feed/bot.json';
const now=+(process.env.NOW||Date.now()),STAKE=5,CAP=15,GAP=10,AHEAD=3*36e5;
const wait=ms=>new Promise(r=>setTimeout(r,ms)),get=async u=>{let e;for(let i=0;i<4;i++){try{const r=await fetch(u,{signal:AbortSignal.timeout(20000)});if(r.status===404)return null;if(r.ok)return await r.json();e=new Error(r.status)}catch(x){e=x}await wait(2500*(i+1))}throw e};
const day=t=>new Date(t).toLocaleDateString('en-CA',{timeZone:'America/New_York'}),nk=s=>String(s||'').normalize('NFKD').toLowerCase().replace(/\bst\.?(?=\s|$)/g,'state').replace(/[^a-z0-9]/g,'');
const read=f=>{try{return JSON.parse(fs.readFileSync(f,'utf8'))}catch(e){return null}};
/* the record must never be lost: if the old file can't be read, stop here and publish nothing this round */
const old=process.env.OLD?read(process.env.OLD):await get(RAW+'?t='+now),picks=(old?.picks||[]).filter(p=>now-p.at<200*864e5),B={};
const board=async(k,d)=>{const key=k+d;if(B[key])return B[key];const l=C.LG[k],q=[d?'dates='+d.replaceAll('-',''):'',l.q||(k==='cbb'?'groups=50&limit=400':'')].filter(Boolean).join('&'),j=await get(`https://site.api.espn.com/apis/site/v2/sports/${l.p}/scoreboard?${q}`);return B[key]=(j?.events||[]).map(e=>C.norm(e,k)).filter(Boolean)};
for(const p of picks)if(p.r==='open'&&p.start<now-36e5)try{const g=(await board(p.lg,day(p.start))).find(g=>g.id===p.gid),r=g&&C.grade({mk:p.mk,side:p.side,line:p.line,lg:p.lg},g).r;
 if(g&&(g.st==='dead'||(g.st==='post'&&g.done))&&/won|lost|void/.test(r||'')){p.r=r;p.pay=r==='won'?Math.round(p.stake*C.dec(p.o)*100)/100:r==='void'?p.stake:0;p.fin=`${g.a.ab} ${g.a.sc}, ${g.h.ab} ${g.h.sc}`;p.done=now}
 else if(now-p.start>4*864e5){p.r='void';p.pay=p.stake;p.done=now}}catch(e){console.log('grade failed',p.id,String(e))}
/* fifteen a week, Tuesday 5 AM to Tuesday 5 AM Eastern, spread out so the weekend still has some left */
const est=t=>new Date(new Date(t-5*36e5).toLocaleString('en-US',{timeZone:'America/New_York'})),wk=t=>{const d=est(t);d.setDate(d.getDate()-(d.getDay()+5)%7);return d.toDateString()},DAILY=[4,1,2,2,2,2,3][est(now).getDay()];
const SPL=read('splits.json'),BK=read('books.json'),mo=C.weekOf(now),bank=()=>C.balance(picks.map(p=>({at:p.at,week:C.weekOf(p.at),stake:p.stake,pay:p.pay})),mo),X=[];
if(SPL?.at&&now-SPL.at<36e5)for(const k of Object.keys(C.LG)){if(!SPL[k]?.length)continue;let L=[];try{L=[...await board(k,day(now)),...(day(now+AHEAD)!==day(now)?await board(k,day(now+AHEAD)):[])]}catch(e){console.log(k,'board failed',String(e));continue}
 const m=(t,n,ab)=>nk(t.n)===nk(n)||nk(t.ab)===nk(ab)||(nk(n)&&nk(t.f).endsWith(nk(n)));
 for(const g of L){if(g.st!=='pre'||g.start<now+12e4||g.start>now+AHEAD||picks.some(p=>p.gid===g.id))continue;const s=SPL[k].find(x=>m(g.a,x.an,x.a)&&m(g.h,x.hn,x.h));if(!s)continue;
  const b=BK?.g?.[g.id],f=b&&now-b.at<45*6e4?b:null,o={sp:f?.sp||g.o?.sp,tot:f?.tot||g.o?.tot,ml:f?.ml||g.o?.ml};
  for(const mk of ['sp','tot','ml']){const v=s[mk];if(v?.length!==4||v[0]+v[1]<90||v[2]+v[3]<90)continue;const i=v[2]-v[0]>=v[3]-v[1]?0:1,gap=v[i+2]-v[i],side=mk==='tot'?'ou'[i]:'ah'[i],q=o[mk]?.[side],od=mk==='ml'?q:q?.[1],line=mk==='ml'?null:q?.[0];
   if(gap<GAP||od==null||(mk!=='ml'&&line==null)||od>200||od<-130)continue;const T=side==='h'?g.h:g.a;
   X.push({gap,g,p:{id:g.id+mk+side,gid:g.id,lg:k,mk,side,...(line!=null?{line}:{}),o:od,at:now,start:g.start,bets:v[i],money:v[i+2],ev:`${g.a.n} at ${g.h.n}`,pick:mk==='tot'?`${side==='o'?'Over':'Under'} ${line}`:mk==='ml'?`${T.n} to win`:`${T.n} ${line>0?'+':''}${line||'PK'}`,r:'open'}})}}}
for(const x of X.sort((a,b)=>b.gap-a.gap)){if(picks.filter(p=>day(p.at)===day(now)).length>=DAILY||picks.filter(p=>p.r!=='void'&&C.dec(p.o)>=C.dec(-130)-1e-9&&wk(p.start)===wk(now)).length>=CAP)break;if(picks.some(p=>p.gid===x.p.gid))continue;const st=Math.min(STAKE,Math.floor(bank()));if(st<0)break;picks.push({...x.p,stake:st});console.log('pick',x.p.ev,x.p.pick,x.p.o,'gap',x.gap)}
fs.writeFileSync('bot.json',JSON.stringify({at:now,picks}));console.log(picks.length,'picks,',picks.filter(p=>p.r==='open').length,'open, bank',bank(),', candidates',X.length);
