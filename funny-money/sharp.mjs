// The true price of a bet: every sportsbook and betting exchange on the odds page with its cut taken out, exchanges counted three times as much.
import {createRequire} from 'module';
const C=createRequire(import.meta.url)('./core.cjs');
export const EX=new Set(['38','60','68','73','75']);const W=i=>EX.has(i)?3:i==='77'?2:1,KEY=[3,7],lg=p=>Math.log(p/(1-p));
/* rows for one market: [book, line for the home side or the total, price on home or over, price on away or under] */
export function rows(m,A,B){const R=[],now=Date.now(),get=(s,i)=>(s.books||[]).find(b=>b.id===i)?.lines?.find(l=>l.main&&l.active&&!l.is_off&&!l.replaced);
 for(const {id} of A.books||[]){const x=get(A,id),y=get(B,id);if(!id||!x?.cost||!y?.cost)continue;if(m!=='moneyline'&&(m==='spread'?x.line!==-y.line:x.line!==y.line))continue;R.push([String(id),m==='moneyline'?0:x.line,x.cost,y.cost])}return R}
/* chance that home or over wins at `line`. skip = the book whose price is being judged */
export function fair(lgk,mk,R,line,skip){const L=C.LG[lgk],o=[];for(const [i,l,a,b] of R||[]){if(i===skip)continue;const h=1/C.dec(a)+1/C.dec(b);if(h<.985||h>1.09)continue;let p=1/C.dec(a)/h;
  if(mk!=='ml'){const d=l-line;if(d){if(L.ml1||Math.abs(d)>1)continue;if(mk==='sp'&&L.L===900){const lo=Math.min(Math.abs(l),Math.abs(line)),hi=Math.max(Math.abs(l),Math.abs(line));if(KEY.some(k=>k>=lo&&k<=hi))continue}p=C.Phi(C.Inv(p)+(mk==='sp'?-d:d)/(mk==='sp'?L.sd:L.sdt))}}
  if(p>.01&&p<.99)o.push([p,W(i),EX.has(i)])}
 const avg=q=>{let s=0,w=0;for(const [p,k] of q){s+=lg(p)*k;w+=k}return 1/(1+Math.exp(-s/w))};if(o.length<6)return null;const mid=[...o].sort((a,b)=>a[0]-b[0])[o.length>>1][0],ok=o.filter(x=>Math.abs(x[0]-mid)<.06),e=ok.filter(x=>x[2]);if(ok.length<6||e.length<2)return null;
 return{p:avg(ok),x:avg(e),n:ok.length,e:e.length}}
/* how much better the offered price is than the true one. Both the whole market and the exchanges alone have to agree */
export function edge(f,first,odds){const q=v=>(first?v:1-v)*C.dec(odds)-1;return Math.min(q(f.p),q(f.x)+.004)}
