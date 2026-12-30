// Claude Is Sharp: the opponent. Bets only when the app's price is better than the true one and most of the public is on the other side.
// The true price is every sportsbook and betting exchange with the cut taken out (sharp.mjs). One unit is $25, and the more he likes a price the more units go on it. The day's card goes in at 10 AM Eastern, and the closest misses are listed as games he's watching. No AI runs here.
import fs from 'fs';
import {createRequire} from 'module';
import {fair,edge} from './sharp.mjs';
const C=createRequire(import.meta.url)('./core.cjs'),RAW='https://raw.githubusercontent.com/johnsondheim122-dotcom/fantasy/refs/heads/funny-feed/bot.json';
const now=+(process.env.NOW||Date.now()),STAKE=25,CAP=15,AHEAD=26*36e5,WEEKEND=5*864e5,GOOD=.004,OK=-.015,NEAR=-.04,LEAN=-.025,CARD=10,SOON=3*36e5;
/* half a unit on a lean, one on a normal pick, two when the price beats the true odds, three past 1.5%, four (the max) past 2.5% */
const unit=(e,lean)=>lean?.5:e>=.025?4:e>=.015?3:e>=GOOD?2:1;
/* the order he wants: NFL, college hoops, college football, then the NBA. Every sport has to clear the same price bar. The rest only get in with a price that beats the true odds */
const TIER={nfl:3,cbb:2,cfb:1},LEAN_IN=.8,HOLD=4;let nflLeft=0;
const wait=ms=>new Promise(r=>setTimeout(r,ms)),get=async u=>{let e;for(let i=0;i<4;i++){try{const r=await fetch(u,{signal:AbortSignal.timeout(20000)});if(r.status===404)return null;if(r.ok)return await r.json();e=new Error(r.status)}catch(x){e=x}await wait(2500*(i+1))}throw e};
const day=t=>new Date(t).toLocaleDateString('en-CA',{timeZone:'America/New_York'}),nk=s=>String(s||'').normalize('NFKD').toLowerCase().replace(/\bst\.?(?=\s|$)/g,'state').replace(/[^a-z0-9]/g,'');
const read=f=>{try{return JSON.parse(fs.readFileSync(f,'utf8'))}catch(e){return null}};
/* the record must never be lost: if the old file can't be read, stop here and publish nothing this round */
const old=process.env.OLD?read(process.env.OLD):await get(RAW+'?t='+now),picks=(old?.picks||[]).filter(p=>now-p.at<200*864e5&&p.at>=C.FRESH),B={};
const board=async(k,d)=>{const key=k+d;if(B[key])return B[key];const l=C.LG[k],q=[d?'dates='+d.replaceAll('-',''):'',l.q].filter(Boolean).join('&'),j=await get(`https://site.api.espn.com/apis/site/v2/sports/${l.p}/scoreboard?${q}`);return B[key]=(j?.events||[]).map(e=>C.norm(e,k)).filter(Boolean)};
for(const p of picks)if(!p.lo&&now-p.start<9*864e5)try{const g=(await board(p.lg,day(p.start))).find(g=>g.id===p.gid);if(g)p.lo=[g.a.logo,g.h.logo]}catch(e){}
for(const p of picks)if(p.r==='open'&&p.start<now-36e5)try{const g=(await board(p.lg,day(p.start))).find(g=>g.id===p.gid),r=g&&C.grade({mk:p.mk,side:p.side,line:p.line,lg:p.lg},g).r;
 if(g&&(g.st==='dead'||(g.st==='post'&&g.done))&&/won|lost|void/.test(r||'')){p.r=r;p.pay=r==='won'?Math.round(p.stake*C.dec(p.o)*100)/100:r==='void'?p.stake:0;p.fin=`${g.a.ab} ${g.a.sc}, ${g.h.ab} ${g.h.sc}`;p.done=now}
 else if(now-p.start>4*864e5){p.r='void';p.pay=p.stake;p.done=now}}catch(e){console.log('grade failed',p.id,String(e))}
/* fifteen a week, Tuesday 5 AM to Tuesday 5 AM Eastern, spread out so the weekend still has some left */
const est=t=>new Date(new Date(t-5*36e5).toLocaleString('en-US',{timeZone:'America/New_York'})),wk=t=>{const d=est(t);d.setDate(d.getDate()-(d.getDay()+5)%7);return d.toDateString()},DAILY=[4,1,2,2,2,2,3][est(now).getDay()];
const SPL=read('splits.json'),BK=read('books.json'),FR=read('fair.json'),LN=read('lines.json')||{},hour=+new Date(now).toLocaleString('en-US',{timeZone:'America/New_York',hour:'numeric',hourCycle:'h23'}),units=()=>picks.reduce((s,p)=>s+(p.r==='won'||p.r==='lost'?(p.pay/p.stake-1)*(p.u||1):0),0),X=[],Y=[];
const fresh=FR?.at&&now-FR.at<40*6e4,first=s=>s==='h'||s==='o',bk=(b,mk)=>({FD:'10',DK:'12'})[b?.b?.[mk[0]]];
/* was the price good? Keep checking against the true price until the game starts. The last check is the closing number */
if(fresh)for(const p of picks)if(p.r==='open'&&p.start>now){const f=fair(p.lg,p.mk,FR.g[p.gid]?.[p.mk],p.mk==='sp'&&p.side==='a'?-p.line:p.line||0,null);if(f)p.cl=Math.round(((first(p.side)?f.p:1-f.p)*C.dec(p.o)-1)*1e4)/1e4}
let seen=0,priced=0;
if(fresh&&SPL?.at&&now-SPL.at<36e5)for(const k of Object.keys(C.LG)){if(!SPL[k]?.length)continue;const L=[];try{for(const d of C.LG[k].wk?[day(now),'']:new Set([0,.5,1].map(x=>day(now+x*AHEAD))))for(const g of await board(k,d))if(!L.some(x=>x.id===g.id))L.push(g)}catch(e){console.log(k,'board failed',String(e));continue}
 const m=(t,n,ab)=>nk(t.n)===nk(n)||nk(t.ab)===nk(ab)||(nk(n)&&nk(t.f).endsWith(nk(n)));
 if(k==='nfl')nflLeft=L.filter(g=>g.st==='pre'&&g.start>now&&wk(g.start)===wk(now)).length;
 for(const g of L){if(g.st!=='pre'||g.start<now+12e4||g.start>now+(C.LG[k].wk?WEEKEND:AHEAD)||picks.some(p=>p.gid===g.id))continue;const s=SPL[k].find(x=>m(g.a,x.an,x.a)&&m(g.h,x.hn,x.h)),b=BK?.g?.[g.id];if(!s||!b||now-b.at>45*6e4)continue;seen++;
  for(const mk of ['sp','tot','ml']){const v=s[mk],R=FR.g[g.id]?.[mk],q=b[mk];if(!R||!q||v?.length!==4||v[0]+v[1]<90||v[2]+v[3]<90)continue;
   for(const side of mk==='tot'?'ou':'ah'){const i='ao'.includes(side)?0:1,od=mk==='ml'?q[side]:q[side]?.[1],line=mk==='ml'?null:q[side]?.[0];if(od==null||(mk!=='ml'&&line==null)||od>130||od<-130)continue;
    const f=fair(k,mk,R,mk==='ml'?0:mk==='sp'&&side==='a'?-line:line,bk(b,mk));if(!f)continue;priced++;const e=edge(f,first(side),od),bets=v[i],money=v[i+2];if(bets>=50||e<NEAR)continue;
    /* the line moving toward the side fewer people are on is what sharp money looks like */
    const H=LN[g.id]?.H||[],o=H[0],z=H[H.length-1],mv=o&&z?mk==='sp'?(o[1]-z[1])*(side==='h'?1:-1):mk==='tot'?(z[2]-o[2])*(side==='o'?1:-1):0:0,T=side==='h'?g.h:g.a;
    (e>=OK&&(day(g.start)===day(now)||g.start-now<SOON)?X:Y).push({e,sc:(TIER[k]||0)*LEAN_IN-(mk==='tot'?2:0)+e*100+Math.max(-20,Math.min(30,money-bets))/30+(50-bets)/40+(mv>=1?.7:mv<=-1?-.4:0),g,p:{id:g.id+mk+side,gid:g.id,lg:k,mk,side,...(line!=null?{line}:{}),o:od,at:now,start:g.start,bets,money,edge:Math.round(e*1e4)/1e4,fp:Math.round((first(side)?f.p:1-f.p)*1e4)/1e4,n:f.n,...(mv>=1?{mv}:{}),lo:[g.a.logo,g.h.logo],ev:`${g.a.n} at ${g.h.n}`,pick:mk==='tot'?`${side==='o'?'Over':'Under'} ${line}`:mk==='ml'?`${T.n} to win`:`${T.n} ${line>0?'+':''}${line||'PK'}`,r:'open'}})}}}}
/* the card goes in at 10 AM on the day of the game: late enough that the lines and the bet counts mean something, early enough to follow. Anything that turns good later the same day can still be added */
const wkN=x=>picks.filter(p=>p.r!=='void'&&wk(p.start)===wk(x.p.start)).length,open=x=>hour>=CARD||x.p.start-now<SOON,hold=x=>x.p.lg!=='nfl'&&nflLeft>0&&wk(x.p.start)===wk(now)&&wkN(x)>=CAP-Math.min(HOLD,nflLeft),main=x=>TIER[x.p.lg]&&x.p.mk!=='tot'||x.e>=GOOD;
for(const x of X.sort((a,b)=>b.sc-a.sc)){const td=picks.filter(p=>!p.lean&&day(p.at)===day(now)).length;if(picks.some(p=>p.gid===x.p.gid)||wkN(x)>=CAP||!open(x)||hold(x)||!main(x))continue;if(!(td<DAILY||x.e>=GOOD&&td<DAILY+2))continue;
 const u=unit(x.e);picks.push({...x.p,u,stake:u*STAKE});console.log('pick',x.p.ev,x.p.pick,x.p.o,'edge',x.p.edge,'bets',x.p.bets,'money',x.p.money)}
/* a pick every day: if nothing made the card by 11, take the one with the best price among today's games, marked as a lean. Still never the public side, and past LEAN he passes */
if(hour>CARD&&!picks.some(p=>day(p.at)===day(now))){const x=[...X,...Y].filter(x=>x.e>=LEAN&&day(x.p.start)===day(now)&&x.p.start>now+18e5&&!picks.some(p=>p.gid===x.p.gid)&&wkN(x)<CAP&&!hold(x)).sort((a,b)=>(a.p.mk==='tot')-(b.p.mk==='tot')||(TIER[a.p.lg]?0:1)-(TIER[b.p.lg]?0:1)||b.sc-a.sc)[0];if(x){picks.push({...x.p,u:unit(x.e,1),stake:unit(x.e,1)*STAKE,lean:1});console.log('lean',x.p.ev,x.p.pick,x.p.o,'edge',x.p.edge,'bets',x.p.bets)}}
/* what he's watching: the best sides that didn't make it, one per game, and the price that would change his mind */
const am=d=>d>=2?Math.ceil((d-1)*100-1e-6):-Math.floor(100/(d-1)+1e-6),eye=[];
for(const x of [...X,...Y].sort((a,b)=>b.sc-a.sc)){if(eye.length>=5)break;if(picks.some(p=>p.gid===x.p.gid)||eye.some(p=>p.gid===x.p.gid)||x.p.mk==='tot'&&eye.some(p=>p.mk==='tot')||eye.filter(p=>p.lg===x.p.lg).length>=(TIER[x.p.lg]?3:1)||x.p.start<now+18e5)continue;const need=am(C.dec(x.p.o)*(1+OK)/(1+x.e)),why=x.e<OK?'price':wkN(x)>=CAP?'full':hold(x)?'hold':!main(x)?'low':day(x.p.start)===day(now)&&open(x)?'spots':'early';if(why==='price'&&need>130)continue;const {r,at,...p}=x.p;eye.push({...p,why,...(why==='price'?{need}:{})})}
console.log('looked at',seen,'games,',priced,'prices,',X.length,'good today,',eye.length,'watching:',[...X,...Y].slice(0,8).map(x=>`${x.p.ev} ${x.p.pick} ${x.p.o} edge ${(x.e*100).toFixed(1)} bets ${x.p.bets}`).join(' | '));
fs.writeFileSync('bot.json',JSON.stringify({at:now,picks,eye}));console.log(picks.length,'picks,',picks.filter(p=>p.r==='open').length,'open,',units().toFixed(2),'units');for(const p of eye)console.log('eye',p.why,p.ev,p.pick,p.o,p.need??'',p.edge)
