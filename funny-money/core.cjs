/* Claude Is Sharp: pricing, slip math and grading. No page code in here, so it can be tested alone. */
const LG={
 nfl:{n:'NFL',p:'football/nfl',wk:1,sd:12.8,sdt:13.3,P:4,L:900,faces:1},
 nba:{n:'NBA',p:'basketball/nba',sd:12.4,sdt:17.5,P:4,L:720,faces:1},
 cfb:{n:'College football',p:'football/college-football',wk:1,q:'groups=80&limit=120',sd:15.5,sdt:16,P:4,L:900},
 cbb:{n:'College hoops',p:'basketball/mens-college-basketball',q:'groups=50&limit=400',sd:10.8,sdt:15.5,P:2,L:1200},
 nhl:{n:'NHL',p:'hockey/nhl',sd:2.45,sdt:2.3,P:3,L:1200,ml1:1},
 mlb:{n:'MLB',p:'baseball/mlb',sd:4.3,sdt:4.4,P:9,L:0,ml1:1},
 wnba:{n:'WNBA',p:'basketball/wnba',sd:11.8,sdt:15.5,P:4,L:600,faces:1},
 ten:{n:'Tennis',p:'',sd:5,sdt:5,P:3,L:0},
 esp:{n:'Esports',p:'',sd:5,sdt:5,P:4,L:0}};
const pkey=s=>String(s||'').normalize('NFKD').toLowerCase().replace(/[^a-z]/g,'').replace(/(jr|sr|ii|iii|iv)$/,'');
const cl=(v,a,b)=>Math.min(b,Math.max(a,v));
const Phi=z=>{const t=1/(1+.2316419*Math.abs(z)),d=.3989422804*Math.exp(-z*z/2),p=d*t*(.31938153+t*(-.356563782+t*(1.781477937+t*(-1.821255978+t*1.330274429))));return z>0?1-p:p};
const Inv=p=>{if(p<=0)return-6;if(p>=1)return 6;const t=(q)=>(((((-.007784894002430293*q-.3223964580411365)*q-2.400758277161838)*q-2.549732539343734)*q+4.374664141464968)*q+2.938163982698783)/((((.007784695709041462*q+.3224671290700398)*q+2.445134137142996)*q+3.754408661907416)*q+1);if(p<.02425)return t(Math.sqrt(-2*Math.log(p)));if(p>.97575)return-t(Math.sqrt(-2*Math.log(1-p)));const q=p-.5,r=q*q;return(((((-39.69683028665376*r+220.9460984245205)*r-275.9285104469687)*r+138.357751867269)*r-30.66479806614716)*r+2.506628277459239)*q/(((((-54.47609879822406*r+161.5858368580409)*r-155.6989798598866)*r+66.80131188771972)*r-13.28068155288572)*r+1)};
const dec=o=>o>0?1+o/100:1+100/-o, imp=o=>1/dec(o);
const amer=d=>d>=2?'+'+Math.round((d-1)*100).toLocaleString('en-US'):'-'+Math.round(100/(d-1)).toLocaleString('en-US');
const O=o=>o==null?'':(o>0?'+':'')+o, sg=n=>n>0?'+'+n:n===0?'PK':String(n);
/* fair chance -> posted price, with the usual cut for the house */
function price(p,v=.045){const q=p*(1+v);if(!(p>.012)||q>.972)return null;let a=q>=.5?-100*q/(1-q):100*(1-q)/q;const s=Math.abs(a)>=1000?50:Math.abs(a)>=300?10:Math.abs(a)>=150?5:1;a=Math.round(a/s)*s;return a===-100?100:a}
const num=s=>{if(s==null)return null;s=String(s).trim();if(/^off$/i.test(s)||s==='')return null;if(/^(even|ev)$/i.test(s))return 100;if(/^pk$/i.test(s))return 0;const v=parseFloat(s.replace(/^[ou]/i,''));return Number.isFinite(v)?v:null};
function readOdds(c){const o=(c.odds||[]).find(Boolean);if(!o)return null;
 const pick=w=>{const S=o.pointSpread||{},T=o.total||{},M=o.moneyline||{},pr=(x)=>{const l=num(x?.[w]?.line),p=num(x?.[w]?.odds);return l==null||p==null?null:[l,p]},one=x=>num(x?.[w]?.odds);
  return{sp:{h:pr(S.home),a:pr(S.away)},tot:{o:pr(T.over),u:pr(T.under)},ml:{h:one(M.home),a:one(M.away)}}};
 const r=pick('close');r.open=pick('open');
 if(!r.sp.h&&!r.sp.a&&!o.pointSpread&&Number.isFinite(o.spread)){r.sp={h:[o.spread,-110],a:[-o.spread,-110]}}
 if(!r.tot.o&&!r.tot.u&&!o.total&&o.overUnder){r.tot={o:[o.overUnder,-110],u:[o.overUnder,-110]}}
 return r.sp.h||r.sp.a||r.tot.o||r.tot.u||r.ml.h!=null||r.ml.a!=null?r:null}
function norm(ev,lg){const c=ev.competitions?.[0];if(!c)return null;const s=c.status||ev.status,ty=s?.type||{},T=w=>{const x=c.competitors.find(q=>q.homeAway===w);if(!x)return null;const t=x.team||{};
  return{id:String(t.id),n:t.shortDisplayName||t.displayName||'TBD',f:t.displayName||'',ab:t.abbreviation||'',col:t.color,alt:t.alternateColor,logo:t.logo,sc:Number(x.score?.value??x.score)||0,rec:(x.records||[]).find(r=>/total|overall/.test(r.type+r.name))?.summary||'',ls:(x.linescores||[]).map(q=>Number(q.value??q.displayValue)||0),rk:x.curatedRank?.current<26?x.curatedRank.current:0,
   ld:(x.leaders||[]).filter(l=>l.leaders?.[0]?.athlete).map(l=>({k:l.name,v:l.leaders[0].value,d:l.leaders[0].displayValue,id:String(l.leaders[0].athlete.id),n:l.leaders[0].athlete.displayName,sn:l.leaders[0].athlete.shortName,pos:l.leaders[0].athlete.position?.abbreviation||'',img:typeof l.leaders[0].athlete.headshot==='string'?l.leaders[0].athlete.headshot:l.leaders[0].athlete.headshot?.href}))}};
 const h=T('home'),a=T('away');if(!h||!a)return null;
 const dead=/POSTPONED|CANCELED|CANCELLED|FORFEIT|ABANDON/.test(ty.name||'');
 return{id:String(ev.id),lg,start:+new Date(ev.date),st:dead?'dead':ty.state||'pre',done:!!ty.completed,per:s?.period||0,clk:Number(s?.clock)||0,det:ty.shortDetail||'',h,a,o:readOdds(c),wp:c.situation?.lastPlay?.probability?.homeWinPercentage,last:c.situation?.lastPlay?.text||'',dd:c.situation?.downDistanceText||'',tv:c.broadcast||(c.broadcasts||[]).flatMap(b=>b.names||[])[0]||'',note:(c.notes||[])[0]?.headline||'',ven:c.venue?.fullName||''}}
/* share of the game still to play */
function left(g){const L=LG[g.lg];if(g.st==='pre')return 1;if(g.st!=='in')return 0;if(!LG[g.lg].p)return .5;if(g.lg==='mlb'){const top=/top|mid/i.test(g.det);return cl((9-g.per+(top?.75:.25))/9,.03,1)}
 if(g.per>L.P)return cl(g.clk/(L.P*L.L),.004,.06);return cl(((L.P-g.per)*L.L+g.clk)/(L.P*L.L),0,1)}
/* ---------- real market prices ----------
 MK: Kalshi main lines by game, DP: Kalshi props, halves and team totals by game, QK: Polymarket, asked for by this device */
const MK={},DP={},QK={};
/* sportsbook props before a game, by game, then player name, then stat: [line, over, under, book] */
const BP={};
function mkt(g){const n=Date.now(),lv=g.st==='in',ok=(x,t)=>x&&n-x.at<t?x:null,K=ok(MK[g.id],lv?9e4:54e5),D=ok(DP[g.id],lv?15e4:54e5),Q=ok(QK[g.id],lv?3e4:3e5);if(!K&&!D&&!Q)return null;
 return{w:Q?.w||K?.w,s:Q?.s?.length>1?Q.s:K?.s,t:Q?.t?.length>1?Q.t:K?.t,ot:K?.ot,th:D?.th,ta:D?.ta,z:D?.z,p:D?.p,src:Q?.w?2:K?1:0}}
/* chance of going over x on a ladder of [line, chance], filling in between two quoted lines */
function lad(L,x,gap=7){if(!L?.length)return null;for(let i=0;i<L.length;i++){if(Math.abs(L[i][0]-x)<.01)return L[i][1];if(L[i][0]>x){const p=L[i-1],q=L[i];if(!p||q[0]-p[0]>gap)return null;const u=(x-p[0])/(q[0]-p[0]);return 1-Phi(Inv(1-p[1])*(1-u)+Inv(1-q[1])*u)}}return null}
/* the average and spread of results that the ladder implies */
function fit(L,sd){const P=(L||[]).filter(r=>r[1]>.05&&r[1]<.95).map(r=>[Inv(1-r[1]),r[0]]);if(!P.length)return null;const n=P.length,mz=P.reduce((a,p)=>a+p[0],0)/n,mx=P.reduce((a,p)=>a+p[1],0)/n;let v=0,c=0;for(const p of P){v+=(p[0]-mz)**2;c+=(p[0]-mz)*(p[1]-mx)}
 if(n>2&&v>.02&&c>0)return[mx-c/v*mz,c/v];const b=P.reduce((a,p)=>Math.abs(p[0])<Math.abs(a[0])?p:a);return[b[1]-b[0]*sd,sd]}
/* the half point line closest to a coin flip */
function even(L,ok,gap){if(!L?.length)return null;let b=null;const hi=L[L.length-1][0];for(let x=Math.ceil(L[0][0]-.5)+.5;x<=hi+.01;x++){if(ok&&!ok(x))continue;const p=lad(L,x,gap);if(p!=null&&(!b||Math.abs(p-.5)<Math.abs(b[1]-.5)))b=[x,p]}return b}
/* winner chances are two more points on the margin ladder */
function marg(w,s){const L=[...(s||[]).filter(r=>Math.abs(r[0])>.6)];if(w)L.push([-.5,1-w[1]],[.5,w[0]]);L.sort((a,b)=>a[0]-b[0]);for(let i=1;i<L.length;i++)if(L[i][1]>L[i-1][1])L[i]=[L[i][0],L[i-1][1]];return L}
function made(X,sd,sdt,f,B){const S=marg(X.w,X.s),F=fit(S,sd),T=fit(X.t,sdt);if(!F)return null;return{m:F[0],sd:F[1],t:T?T[0]:B?.t??null,sdt:T?T[1]:B?.sdt??sdt,f,S,T:T?X.t:null,w:X.w,mk:1}}
/* chance the margin (S) or total (T) lands over x: the quoted price if there is one, else the curve */
const up=(M,k,x)=>lad(M[k],x)??1-Phi((x-(k==='S'?M.m:M.t))/(k==='S'?M.sd:M.sdt));
function model(g){if(!LG[g.lg].p)return null;const B=base(g),X=mkt(g);if(!X||!(X.w||X.s?.length)||(g.st!=='pre'&&g.st!=='in'))return B;const L=LG[g.lg],f=left(g),r=Math.sqrt(Math.max(f,.005));return made(X,L.sd*r,L.sdt*r,f,B)||B}
/* a full set of spread, total and winner prices out of one model */
function lines(M,lg){const r={sp:{h:null,a:null},tot:{o:null,u:null},ml:{}},puck=/nhl|mlb/.test(lg),w=M.w?M.w[0]/(M.w[0]+M.w[1]):1-Phi(-M.m/M.sd);r.ml={h:price(w),a:price(1-w)};
 let e=M.S&&(even(M.S,puck&&!M.sg?x=>Math.abs(x)===1.5:x=>Math.abs(x)>1)||null);if(M.S&&!(puck&&!M.sg)&&(!e||Math.abs(e[1]-.5)>.13))e=even(M.S)||e;const k=e?e[0]:half(M.m),p=up(M,'S',k),x=price(p),y=price(1-p);if(x!=null&&y!=null)r.sp={h:[-k,x],a:[k,y]};
 if(M.t!=null){const j=even(M.T)?.[0]??Math.max(.5,Math.floor(M.t)+.5),q=up(M,'T',j),u=price(q),v=price(1-q);if(u!=null&&v!=null)r.tot={o:[j,u],u:[j,v]}}return r}
/* expected final margin and total. Before a game it follows the posted line; during one it follows score, clock and win chance */
function base(g){const L=LG[g.lg],o=g.o;if(!o||g.st==='dead'||g.st==='post')return null;let m=null,t=(o.tot.o||o.tot.u)?.[0]??null;
 if(o.ml.h!=null&&o.ml.a!=null&&L.ml1){const x=imp(o.ml.h),y=imp(o.ml.a);m=Inv(x/(x+y))*L.sd}
 else if(o.sp.h||o.sp.a)m=o.sp.h?-o.sp.h[0]:o.sp.a[0];else if(o.ml.h!=null&&o.ml.a!=null){const x=imp(o.ml.h),y=imp(o.ml.a);m=Inv(x/(x+y))*L.sd}
 if(m==null)return null;const f=left(g);if(g.st==='pre')return{m,sd:L.sd,t,sdt:L.sdt,f};
 const sd=Math.max(L.sd*Math.sqrt(f),L.sd*.045),cur=g.h.sc-g.a.sc;let mm=cur+m*f;
 if(g.wp>0&&g.wp<1&&f>0){mm=(mm+Inv(cl(g.wp,.003,.997))*sd)/2}
 return{m:mm,sd,t:t==null?null:g.h.sc+g.a.sc+t*f,sdt:Math.max(L.sdt*Math.sqrt(f),L.sdt*.045),f}}
/* ---------- halves, quarters, periods: the slice of the game each one covers ---------- */
const SEG={nfl:'1H 2H Q1 Q2 Q3 Q4',cfb:'1H 2H Q1 Q2 Q3 Q4',nba:'1H 2H Q1 Q2 Q3 Q4',wnba:'1H 2H Q1 Q2 Q3 Q4',cbb:'1H 2H',nhl:'P1 P2 P3',mlb:'F5'};
const SEGN={'1H':'1st half','2H':'2nd half',Q1:'1st quarter',Q2:'2nd quarter',Q3:'3rd quarter',Q4:'4th quarter',P1:'1st period',P2:'2nd period',P3:'3rd period',F5:'First 5 innings'};
function seg(g,s){const P=LG[g.lg].P,a=s==='1H'?[0,P/2]:s==='2H'?[P/2,P]:s==='F5'?[0,5]:[+s[1]-1,+s[1]];return{p:a,a:a[0]/P,b:a[1]/P}}
const segPts=(g,s)=>{const [x,y]=seg(g,s).p,f=t=>(t.ls||[]).slice(x,y).reduce((q,v)=>q+v,0);return{h:f(g.h),a:f(g.a)}};
function segOver(g,s){const y=seg(g,s).p[1];return g.st==='post'||g.per>y||(g.st==='in'&&g.per===y&&/half|end/i.test(g.det)&&g.clk===0)}
function segModel(g,s){if(segOver(g,s))return null;const X=mkt(g)?.z?.[s],B=segBase(g,s);if(!X||!(X.w||X.s))return B;const L=LG[g.lg],S=seg(g,s),l=S.b-Math.max(S.a,Math.min(1-left(g),S.b)),r=Math.sqrt(Math.max(l,.01));const M=made(X,L.sd*r,L.sdt*r,l,B);return M?{...M,sg:1}:B}
function segBase(g,s){const M=model(g),L=LG[g.lg];if(!M)return null;const S=seg(g,s),el=1-M.f,left=S.b-Math.max(S.a,Math.min(el,S.b)),n=g.st==='in'?segPts(g,s):{h:0,a:0};if(left<=0||(g.st==='in'&&left<(S.b-S.a)*.06))return null;
 const f=Math.max(M.f,.001),cur=g.st==='in'?g.h.sc-g.a.sc:0,ct=g.st==='in'?g.h.sc+g.a.sc:0;return{m:n.h-n.a+(M.m-cur)/f*left,sd:L.sd*Math.sqrt(left)*1.04,t:M.t==null?null:n.h+n.a+(M.t-ct)/f*left,sdt:L.sdt*Math.sqrt(left)*1.04}}
const segLine=(M,lg)=>lines({...M,sg:1},lg);
/* winning margin bands and overtime */
const BANDS={nfl:[1,7,13,19],cfb:[1,8,15,22],nba:[1,6,11,16],wnba:[1,6,11,16],cbb:[1,6,11,16],nhl:[1,2,3],mlb:[1,2,3]};
const half=x=>Math.round(x-.5)+.5;
/* ---------- tennis model: takes the traded match price, the score and who's serving, and works out everything else ---------- */
/* chance the server wins a game from x points to y. 3-3 is deuce, 4-3 is advantage */
function tGame(p,x,y){const q=1-p,D=p*p/(p*p+q*q),f=(x,y)=>x>=4&&x-y>=2?1:y>=4&&y-x>=2?0:x>=3&&y>=3?(x===y?D:x>y?p+q*D:p*D):p*f(x+1,y)+q*f(x,y+1);return f(x,y)}
/* tiebreak to n, first player to serve is a when s is true. pa and ph are points won on their own serve */
function tBreak(pa,ph,x,y,s,n){const M={},W=pa*(1-ph),L=(1-pa)*ph,D=W/(W+L),f=(x,y)=>{if(x>=n&&x-y>=2)return 1;if(y>=n&&y-x>=2)return 0;if(x===y&&x>=n-1)return D;const k=x*64+y;if(M[k]!=null)return M[k];const t=x+y,mine=(((t+1)>>1)%2===0)===s,p=mine?pa:1-ph;if(t>2*n+8)return D;return M[k]=p*f(x+1,y)+(1-p)*f(x,y+1)};return f(x,y)}
/* every way a set can end from ga-gh: [chance, a games, h games, does a serve next] */
function tSet(pa,ph,ga,gh,s,g0,tb0){const ha=tGame(pa,0,0),hh=tGame(ph,0,0),O={},f=(a,h,s,p,now)=>{if(p<1e-7)return;if((a>=6||h>=6)&&Math.abs(a-h)>=2||a===7||h===7){const k=a*100+h*2+(s?1:0);O[k]=(O[k]||0)+p;return}
  const w=now!=null?now:a===6&&h===6?tBreak(pa,ph,0,0,s,7):s?ha:1-hh;f(a+1,h,!s,p*w);f(a,h+1,!s,p*(1-w))};f(ga,gh,s,1,ga===6&&gh===6&&tb0!=null?tb0:g0);return Object.entries(O).map(([k,p])=>[p,Math.floor(k/100),(k%100)>>1,k%2===1])}
/* the whole match. T: sets already won, the set going on, points, server */
function tMatch(pa,ph,T,full){const need=T.b===5?3:2,last=2*need-1,mtb=s=>tBreak(pa,ph,T.mp?T.mp[0]:0,T.mp?T.mp[1]:0,s,10),C={},from=s=>C[s]??=tSet(pa,ph,0,0,s);
 const g0=T.g?tGame(T.s?pa:ph,T.s?T.g[0]:T.g[1],T.s?T.g[1]:T.g[0]):null,cg=g0==null?null:T.s?g0:1-g0,tb0=T.ga===6&&T.gh===6&&T.t?tBreak(pa,ph,T.t[0],T.t[1],T.s0??T.s,7):null;
 const now=T.mt&&T.A+T.H===last-1?null:tSet(pa,ph,T.ga,T.gh,T.s,cg,tb0);let L=new Map([[[T.A,T.H,T.s?1:0,T.tot,T.dif,T.tb?1:0].join(),1]]),W=0;const E={tot:{},dif:{},sc:{},tb:0},X=(o,k,p)=>o[k]=(o[k]||0)+p;let first=true;
 for(let r=0;r<last&&L.size;r++){const N=new Map();for(const [k,p] of L){const [A,H,s,t,d,b]=k.split(',').map(Number),mt=T.mt&&A+H===last-1,O=mt?(w=>[[w,1,0,!s],[1-w,0,1,!s]])(mtb(!!s)):first&&now?now:from(!!s);
   for(const [q,ga,gh,ns] of O){const w=ga>gh,A2=A+(w?1:0),H2=H+(w?0:1),pp=p*q,t2=full?t+ga+gh:0,d2=full?d+gh-ga:0,b2=b||(!mt&&ga+gh===13)?1:0;if(A2===need||H2===need){if(A2===need)W+=pp;if(full){X(E.tot,t2,pp);X(E.dif,d2,pp);X(E.sc,(w?'a':'h')+Math.max(A2,H2)+Math.min(A2,H2),pp);E.tb+=b2*pp}}else{const k2=[A2,H2,ns?1:0,t2,d2,full?b2:0].join();N.set(k2,(N.get(k2)||0)+pp)}}}
  L=N;first=false}
 return full?{w:W,...E,set:now&&now.reduce((x,o)=>x+(o[1]>o[2]?o[0]:0),0),st:now&&now.reduce((o,x)=>X(o,x[1]+x[2],x[0])&&o||o,{}),game:tb0??cg}:W}
const tPts=v=>({0:0,15:1,30:2,40:3,Ad:4,A:4,AD:4})[v]??(+v||0),TMC={};
function tLadder(D){const K=Object.keys(D).map(Number).sort((a,b)=>a-b),L=[];let up=1;for(const k of K){L.push([k-.5,up]);up-=D[k]}return L.filter(r=>r[1]>.03&&r[1]<.97)}
/* fits the two serves so the match price comes out right, then reads every other market off it. Null when the format or the price won't support it */
function tModel(g){const X=mkt(g),T=g.ten;if(!X?.w||!/^(pre|in)$/.test(g.st)||/exhib/i.test(T.tour)||T.sets.some((s,i)=>Math.max(s.a,s.h)>7&&!(T.mt&&i===2)))return null;const w=X.w[1]/(X.w[0]+X.w[1]);if(w<.02||w>.98)return null;
 const S=T.sets.filter(s=>s.w),c=T.sets.find(s=>!s.w)||{a:0,h:0},need=T.b===5?3:2,A=S.filter(s=>s.w==='a').length,H=S.length-A,mt=T.mt&&S.length===2*need-2&&g.st==='in',pt=(T.pt||[]).map(tPts),tb=c.a===6&&c.h===6,s=T.sv?T.sv==='a':true;if(A>=need||H>=need)return null;
 const key=[w.toFixed(3),A,H,c.a,c.h,pt,T.sv,T.mt,T.b].join('|');if(TMC[g.id]?.key===key)return TMC[g.id].M;
 const G=t=>t.length===2&&!tb&&!mt&&T.sv&&t.every(v=>v<=4)?t:null,cnt=k=>S.reduce((q,x,i)=>q+(T.mt&&i===2*need-2?(x.w===k?1:0):x[k]),0),I={b:T.b,mt:T.mt,A,H,ga:mt?0:c.a,gh:mt?0:c.h,s,g:G(pt),t:tb&&pt.length===2?pt:null,mp:mt?[c.a||pt[0]||0,c.h||pt[1]||0]:null,tot:cnt('a')+cnt('h'),dif:cnt('h')-cnt('a'),tb:S.some((x,i)=>x.a+x.h===13&&!(T.mt&&i===2*need-2))};
 const B=T.ge==='w'?.56:.62,at=(d,f)=>tMatch(cl(B+d,.05,.95),cl(B-d,.05,.95),I,f);let lo=-.42,hi=.42;for(let i=0;i<16;i++){const m=(lo+hi)/2;at(m)<w?lo=m:hi=m}
 const d=(lo+hi)/2;if(Math.abs(at(d)-w)>.02)return null;const M=at(d,true);M.n=T.sets.filter(s=>s.w).length+1;M.T=tLadder(M.tot);M.S=tLadder(M.dif);M.dc=Object.entries(M.sc).reduce((q,[k,p])=>q+(+k[2]===need-1?p:0),0);M.ST=M.st?tLadder(M.st):[];M.mt=mt;TMC[g.id]={key,M};return M}
/* our chance for any tennis bet right now, or null */
function tProb(l,g){const X=mkt(g),M=tModel(g),n=l.n,hs=l.side==='h'||l.q==='h';if(l.mk==='ml')return X?.w?X.w[hs?0:1]/(X.w[0]+X.w[1]):null;if(l.mk==='ts'){const z=g.ten.z?.[n];if(X&&z)return z[hs?0:1]/(z[0]+z[1]);return M&&M.n===n&&M.set!=null?(hs?1-M.set:M.set):null}
 if(l.mk==='te')return X&&g.ten.x?.[l.side]||M?.sc[l.side]||null;const T=X?.t||M?.T,S=X?.s||M?.S;if(/^(a?tot)$/.test(l.mk)){const p=lad(T,l.line,1.01);return p==null?null:l.side==='o'?p:1-p}if(/^(a?sp)$/.test(l.mk)){const p=lad(S,hs?-l.line:l.line,1.01);return p==null?null:hs?p:1-p}
 if(l.mk==='st'){const p=M&&M.n===n?lad(M.ST,l.line,1.01):null;return p==null?null:l.side==='o'?p:1-p}if(l.mk==='dc'||l.mk==='tk'){const p=M?(l.mk==='dc'?M.dc:M.tb):null;return p==null?null:l.side==='y'?p:1-p}return null}
/* ---------- tennis markets. g.ten = {sets:[{h,a,w}],w,ret,z:{set:[home,away]},x:{'h20':chance}} ---------- */
function tmain(g){const X=mkt(g);if(!X?.w||!/^(pre|in)$/.test(g.st))return null;const w=X.w[0]/(X.w[0]+X.w[1]);const r={sp:{h:null,a:null},tot:{o:null,u:null},ml:{h:price(w),a:price(1-w)}},e=even(X.s),t=even(X.t);if(e){const x=price(e[1]),y=price(1-e[1]);if(x!=null&&y!=null)r.sp={h:[-e[0],x],a:[e[0],y]}}if(t){const x=price(t[1]),y=price(1-t[1]);if(x!=null&&y!=null)r.tot={o:[t[0],x],u:[t[0],y]}}return r}
function tquote(g,b,mk,sd,ln){const X=mkt(g);if(!X||!/^(pre|in)$/.test(g.st))return null;const l=+ln,V=.065,ok=(x,v,z)=>{const p=tProb({...x,mk},g),o=p==null?null:price(p,v);return o==null?null:{...b,...x,o,...z}},need=g.ten.b===5?3:2;
 if(mk==='ts'){const [n,q]=sd.split(':');if(g.ten.sets[n-1]?.w)return null;return ok({n:+n,q},g.ten.z?.[n]?.045:V,{grp:'ts'+n,pick:`${g[q].n} to win set ${n}`,kind:`Set ${n} winner`})}
 if(mk==='te')return ok({side:sd},.08,{grp:'te',pick:`${g[sd[0]].n} to win ${sd[1]}-${sd[2]}`,kind:'Set score'});
 if(mk==='asp')return ok({side:sd,line:l},X.s?.045:V,{grp:'side',pick:`${g[sd].n} ${sg(l)} games`,kind:'Games spread'});
 if(mk==='atot')return ok({side:sd,line:l},X.t?.045:V,{grp:'tot',pick:`${sd==='o'?'Over':'Under'} ${l} games`,kind:'Total games'});
 if(mk==='st'){const [n,q]=sd.split(':');if(g.ten.sets[n-1]?.w)return null;const z=ok({n:+n,side:q,line:l},V,{grp:'st'+n,ou:q,pick:`${q==='o'?'Over':'Under'} ${l} games in set ${n}`,kind:`Set ${n} games`});return z}
 if(mk==='dc')return ok({side:sd},V,{grp:'dc',pick:sd==='y'?`Goes ${2*need-1} sets`:`Doesn’t go ${2*need-1} sets`,kind:'Deciding set'});
 if(mk==='tk')return g.ten.sets.some((s,i)=>s.a+s.h===13&&!(g.ten.mt&&i===2))?null:ok({side:sd},V,{grp:'tk',pick:sd==='y'?'There’s a tiebreak':'No tiebreak',kind:'Tiebreak'});return null}
function tgrade(l,g){const T=g.ten,fin=g.st==='post',S=T.sets,last=T.b===5?4:2,big=(x,i)=>T.mt&&i===last,n=k=>S.reduce((s,x,i)=>s+(big(x,i)?(x.w===k?1:0):x[k]||0),0);
 if(l.mk==='ml')return{r:!fin?'open':!T.w?'void':T.w===l.side?'won':'lost'};
 if(l.mk==='ts'){const w=S[l.n-1]?.w;return{r:w?(w===l.q?'won':'lost'):fin?'void':'open'}}
 if(l.mk==='st'){const x=S[l.n-1];if(!x?.w)return{r:fin?'void':'open',v:x?x.a+x.h:undefined};const v=x.a+x.h,q=l.side==='o'?v-l.line:l.line-v;return{r:q>0?'won':'lost',v}}
 if(l.mk==='tk'){const y=S.some((x,i)=>x.a+x.h===13&&!big(x,i));if(y)return{r:l.side==='y'?'won':'lost'};return{r:!fin?'open':T.ret||!T.w?'void':l.side==='y'?'lost':'won'}}
 if(l.mk==='dc'){const f=S.slice(0,last).filter(x=>x.w),y=f.length===last&&f.filter(x=>x.w==='a').length===last/2;if(y)return{r:l.side==='y'?'won':'lost'};return{r:!fin?'open':T.ret||!T.w?'void':l.side==='y'?'lost':'won'}}
 const h=n('h'),a=n('a');let x,v;if(l.mk==='te'){x=T.w===l.side[0]&&S.filter(z=>z.w===l.side[0]).length===+l.side[1]&&S.filter(z=>z.w&&z.w!==l.side[0]).length===+l.side[2]?1:-1}
 else if(l.mk==='sp'||l.mk==='asp'){v=l.side==='h'?h-a:a-h;x=v+l.line}else{v=h+a;x=l.side==='o'?v-l.line:l.line-v}
 return{r:!fin?'open':T.ret||!T.w?'void':x>0?'won':x<0?'lost':'void',v}}
/* ---------- esports. g.esp = {k:game, mw:'ah' who took each map, bo, m:{map:[home,away]}, sim}. MK.w is home, away, and a draw for FC ---------- */
/* Only the winner is traded on sims, so spreads and totals come from that price, the score and how far along it is.
 The numbers below were fitted to about four days of real results: a 2K game lands within 13.5 points of the expected margin two times in three, Madden 8.5 */
const SIMS={'2k':{sd:13.5,ts:15.8,cum:[0,.245,.492,.738,1]},mad:{sd:8.5,ts:10.2,cum:[0,.154,.585,.716,1]},fc:{cum:[0,.494,1]}},EMC={};
const pois=(l,n)=>{const o=[Math.exp(-l)];for(let i=1;i<n;i++)o.push(o[i-1]*l/i);return o};
function eModel(g){const X=mkt(g),e=g.esp,w=X?.w;if(!w||!/^(pre|in)$/.test(g.st))return null;const key=[w,g.h.sc,g.a.sc,e.x,e.mw,e.bo].join('|');if(EMC[g.id]?.key===key)return EMC[g.id].M;const M=e.sim?simModel(g,w):serModel(g,w);EMC[g.id]={key,M};return M}
function simModel(g,w){const S=SIMS[g.esp.k],[pre,el]=g.esp.x||[];if(!S||!pre)return null;const f=Math.max(.02,1-el),n=S.cum.length-1,q=Math.min(n-1,Math.floor(el*n)),rem=Math.max(.02,1-(S.cum[q]+(S.cum[q+1]-S.cum[q])*(el*n-q))),d0=g.h.sc-g.a.sc,cur=g.h.sc+g.a.sc,s=w.reduce((a,b)=>a+b,0);
 if(g.esp.k==='fc'){const goal=(w[0]+.5*(w[2]||0))/s,t=pre*rem,D=m=>{const a=pois((t+m)/2,18),b=pois((t-m)/2,18),o={};a.forEach((x,i)=>b.forEach((y,j)=>{const k=d0+i-j;o[k]=(o[k]||0)+x*y}));return o},v=o=>Object.entries(o).reduce((q,[k,p])=>q+(+k>0?p:+k===0?p/2:0),0);let lo=-t*.98,hi=t*.98;for(let i=0;i<18;i++){const m=(lo+hi)/2;v(D(m))<goal?lo=m:hi=m}
  const o=D((lo+hi)/2),T=pois(t,30);return{S:L=>Object.entries(o).reduce((q,[k,p])=>q+(+k>L?p:0),0),T:L=>{let q=1;for(let i=0;i<30&&cur+i<L;i++)q-=T[i];return q},m:Object.entries(o).reduce((q,[k,p])=>q+k*p,0),t:cur+t,cur,step:1,rem,dm:(lo+hi)/2,go:t}}
 const p=w[0]/s,sd=S.sd*Math.sqrt(f);let m=sd*Inv(cl(p,.02,.98));if((p>.96||p<.04)&&d0*(p-.5)>0&&Math.abs(d0)>Math.abs(m))m=d0;const t=cur+rem*pre+(g.esp.k==='2k'?.5*f*(cur-(1-rem)*pre):0),ts=S.ts*Math.sqrt(rem);
 return{S:L=>1-Phi((L-m)/sd),T:L=>1-Phi((L-t)/ts),m,t,cur,step:3,rem,dm:m-d0,go:t-cur,f}}
/* one team's score, or one half or quarter. How far real scores land from these numbers was measured on 937 games of 2K, 574 of Madden and 4,696 of FC */
const ESD={'2k':{team:10.9,H1:[9.3,9.9],Q1:[6.4,6.5],Q2:[6.6,6.8],Q3:[6.6,7],Q4:[6.6,7.6]},mad:{team:6.6,H1:[7.6,7.2],Q1:[4.1,4.4],Q2:[6.7,5.8],Q3:[4,3.9],Q4:[4.6,5.3]}},poisUp=(t,cur)=>{const P=pois(t,30);return L=>{let q=1;for(let i=0;i<30&&cur+i<L;i++)q-=P[i];return q}};
const eSpan=(g,s)=>{const fc=g.esp.k==='fc';return s==='H1'?[0,fc?1:2]:fc?null:[+s[1]-1,+s[1]]};
function eTeam(g,w){const M=eModel(g);if(!M||!g.esp.sim)return null;const go=(M.go+(w==='h'?M.dm:-M.dm))/2,c=g[w].sc;if(!(M.rem>.08))return null;if(g.esp.k==='fc')return{T:poisUp(Math.max(.02,go),c),t:c+go,cur:c};const sd=ESD[g.esp.k].team*Math.sqrt(M.rem);return{T:L=>1-Phi((L-c-Math.max(0,go))/sd),t:c+Math.max(0,go),cur:c}}
function eSeg(g,s){const M=eModel(g),R=M&&g.esp.sim&&eSpan(g,s);if(!R)return null;const C=SIMS[g.esp.k].cum,S0=C[R[0]],S1=C[R[1]],P=g.st==='in'?1-M.rem:0,n=g.esp.ps.length;if(n>R[1])return null;const at=n>R[0]?Math.max(P,S0):S0,rho=(S1-at)/(S1-S0);if(!(rho>.2))return null;let h=0,a=0;g.esp.ps.slice(R[0],R[1]).forEach(p=>{a+=p[0];h+=p[1]});const w=(S1-at)/M.rem,t=h+a+M.go*w,m=h-a+M.dm*w;
 if(g.esp.k==='fc')return{T:poisUp(Math.max(.02,M.go*w),h+a),t,cur:h+a};const[x,y]=ESD[g.esp.k][s],q=Math.sqrt(rho);return{S:L=>1-Phi((L-m)/(x*q)),T:L=>1-Phi((L-t)/(y*q)),m,t,cur:h+a}}
/* the even line for one of those: the half point nearest a coin flip */
function eEven(Z,k){if(!Z||!Z[k])return null;const c=k==='T'?Math.max(half(Z.t),Z.cur+.5):half(Z.m);let b=null;for(const x of[c-1,c,c+1]){if(k==='T'&&x<Z.cur+.5)continue;const p=Z[k](x);if(p>.1&&p<.9&&(b==null||Math.abs(p-.5)<Math.abs(Z[k](b)-.5)))b=x}return b}
const eSegs=g=>!g.esp?.sim?[]:g.esp.k==='fc'?['H1']:g.st==='pre'?['H1','Q1']:['H1','Q1','Q2','Q3','Q4'].filter(s=>{const i=eSpan(g,s)[0],n=g.esp.ps.length;return s==='H1'||i>=n-1&&i<=n});
/* a best of 3 or 5: finds the chance of winning one map that makes the match price come out right, then counts the ways it can end */
function serModel(g,w){const e=g.esp,need=Math.ceil((e.bo||0)/2),A0=g.a.sc,H0=g.h.sc;if(need<2||A0>=need||H0>=need||w.length>2)return null;const goal=w[0]/(w[0]+w[1]),D=q=>{const o=[],f=(a,h,p)=>{if(a===need||h===need){o.push([h-a,a+h,p]);return}f(a,h+1,p*q);f(a+1,h,p*(1-q))};f(A0,H0,1);return o};let lo=.02,hi=.98;for(let i=0;i<18;i++){const q=(lo+hi)/2;D(q).reduce((s,x)=>s+(x[0]>0?x[2]:0),0)<goal?lo=q:hi=q}
 const o=D((lo+hi)/2),F=(i,L)=>o.reduce((s,x)=>s+(x[i]>L?x[2]:0),0);return{S:L=>F(0,L),T:L=>F(1,L),m:0,t:0,ser:1,sp:need===2?[-1.5,1.5]:[-2.5,-1.5,1.5,2.5],tt:need===2?[2.5]:[3.5,4.5]}}
/* the traded number when there is one, ours when there isn't */
const eAt=(L,x)=>L?.find(r=>Math.abs(r[0]-x)<.01)?.[1]??null,eS=(g,L)=>eAt(mkt(g)?.s,L)??eModel(g)?.S(L)??null,eT=(g,L)=>eAt(mkt(g)?.t,L)??eModel(g)?.T(L)??null;
/* lines on offer, main one first. k is the home margin for spreads */
function eLines(g,tot){const M=eModel(g),X=mkt(g);if(!M)return(tot?X?.t:X?.s)?.map(r=>r[0])||[];const P=x=>tot?eT(g,x):eS(g,x),ok=x=>{const p=P(x);return p!=null&&p>.05&&p<.95},near=(a,b)=>Math.abs(P(a)-.5)-Math.abs(P(b)-.5);
 if(M.ser)return(tot?M.tt:M.sp).filter(ok).sort(near);const c=tot?Math.max(half(M.t),M.cur+.5):half(M.m),B=[c-1,c,c+1].filter(x=>!tot||x>M.cur).filter(ok).sort(near)[0];return B==null?[]:[B,...[-2,-1,1,2].map(i=>B+i*M.step).filter(x=>(!tot||x>M.cur)&&ok(x))]}
function eProb(l,g){const X=mkt(g);if(!X||!/^(pre|in)$/.test(g.st))return null;const w=X.w,hs=l.side==='h';
 if(l.mk==='ml'){const p=w?.[{h:0,a:1,d:2}[l.side]];return p==null?null:p/w.reduce((a,b)=>a+b,0)}
 if(l.mk==='ts'){const z=g.esp.m?.[l.n];return z?(l.q==='h'?z[0]:z[1])/(z[0]+z[1]):null}
 if(l.mk==='tt'){const Z=eTeam(g,l.w);if(!Z)return null;const p=Z.T(l.line);return l.ou==='o'?p:1-p}
 if(l.mk==='sg'){const Z=eSeg(g,l.sg);if(!Z)return null;const p=l.w==='tot'?Z.T(l.line):Z.S&&(l.q==='h'?Z.S(-l.line):Z.S(l.line));return p==null?null:l.w==='tot'?l.q==='o'?p:1-p:l.q==='h'?p:1-p}
 if(/^a?tot$/.test(l.mk)){const p=eT(g,l.line);return p==null?null:l.side==='o'?p:1-p}
 if(/^a?sp$/.test(l.mk)){const p=eS(g,hs?-l.line:l.line);return p==null?null:hs?p:1-p}return null}
const ESN={H1:'1st half',Q1:'1st quarter',Q2:'2nd quarter',Q3:'3rd quarter',Q4:'4th quarter'};
function equote(g,b,mk,sd,ln){const l=+ln,sim=g.esp.sim,u=sim?'':' maps',ok=(x,z,v=.045)=>{const p=eProb({...x,mk},g),o=p==null?null:price(p,v);return o==null?null:{...b,...x,o,...z}};
 if(mk==='ml')return ok({side:sd},{grp:'side',pick:sd==='d'?'Draw':`${g[sd].n} to win`,kind:'Match winner',logo:g[sd]?.logo},mkt(g)?.w?.length>2?.07:.045);
 if(mk==='ts'){const [n,q]=sd.split(':');if(g.esp.mw?.length>=+n)return null;return ok({n:+n,q},{grp:'ts'+n,pick:`${g[q].n} to win map ${n}`,kind:`Map ${n} winner`,logo:g[q].logo})}
 if(mk==='tt'){const w=sd[0],q=sd[1],x=eEven(eTeam(g,w),'T');return x==null||!g[w]?null:ok({side:sd,line:x,w,ou:q},{grp:'tt'+w,pick:`${g[w].n} ${q==='o'?'over':'under'} ${x}`,kind:'Team total',logo:g[w].logo})}
 if(mk==='sg'){const [k,w,q]=sd.split(':'),Z=ESN[k]&&eSeg(g,k),t=w==='tot',L=eEven(Z,t?'T':'S');if(L==null)return null;const x=t?L:q==='h'?-L:L,nm=ESN[k].toLowerCase();return ok({side:sd,sg:k,ek:g.esp.k,w,q,line:x,...(t?{ou:q}:{})},{grp:`sg${k}${w}`,pick:t?`${q==='o'?'Over':'Under'} ${x}, ${nm}`:`${g[q].n} ${sg(x)}, ${nm}`,kind:`${ESN[k]} ${t?'total':'spread'}`,logo:t?undefined:g[q].logo})}
 if(/^a?(tot|sp)$/.test(mk)){const t=/tot/.test(mk),L=mk[0]==='a'?null:eLines(g,t)[0];if(mk[0]!=='a'&&L==null)return null;const x=mk[0]==='a'?l:t?L:sd==='h'?-L:L;
  return t?ok({side:sd,line:x},{grp:'tot',pick:`${sd==='o'?'Over':'Under'} ${x}${u}`,kind:sim?'Total':'Total maps'}):ok({side:sd,line:x},{grp:'side',pick:`${g[sd].n} ${sg(x)}${u}`,kind:sim?'Spread':'Maps spread',logo:g[sd].logo})}return null}
function egrade(l,g){const fin=g.st==='post',h=g.h.sc,a=g.a.sc;let x,v;
 if(l.mk==='ts'){const w=g.esp.mw?.[l.n-1];return{r:w&&w!=='?'?(w===l.q?'won':'lost'):fin?'void':'open'}}
 if(l.mk==='tt'){v=g[l.w].sc;x=l.ou==='o'?v-l.line:l.line-v;return{r:!fin?'open':x>0?'won':x<0?'lost':'void',v}}
 if(l.mk==='sg'){const R=eSpan(g,l.sg),P=g.esp.ps||[],over=fin||P.length>R[1];if(over&&P.length<R[1])return{r:'void'};let H=0,A=0;P.slice(R[0],R[1]).forEach(p=>{A+=p[0];H+=p[1]});v=l.w==='tot'?H+A:l.q==='h'?H-A:A-H;x=l.w==='tot'?l.q==='o'?v-l.line:l.line-v:v+l.line;return{r:!over?'open':x>0?'won':x<0?'lost':'void',v}}
 if(l.mk==='ml'){if(!fin)return{r:'open'};const w=h===a?'d':h>a?'h':'a';return{r:w===l.side?'won':w==='d'&&g.esp.k!=='fc'?'void':'lost'}}
 if(/tot/.test(l.mk)){v=h+a;x=l.side==='o'?v-l.line:l.line-v}else{v=l.side==='h'?h-a:a-h;x=v+l.line}
 return{r:!fin?'open':x>0?'won':x<0?'lost':'void',v}}
function main(g){if(g.lg==='ten')return tmain(g);if(g.lg==='esp')return null;if(g.st==='pre'){if(Date.now()>=g.start+6e5)return null;if(g.o)return g.o;const M=model(g);return M?lines(M,g.lg):null}
 if(g.st!=='in')return null;const M=model(g);return!M||M.f<(M.mk?.002:.012)?null:lines(M,g.lg)}
/* player props: a line at the season average, graded off the box score */
const PS={td:'Anytime touchdown',ftd:'First touchdown',pyd:'Passing yards',ptd:'Passing TDs',int:'Interceptions thrown',cmp:'Completions',att:'Pass attempts',ruy:'Rushing yards',car:'Rush attempts',rcy:'Receiving yards',rec:'Receptions',rry:'Rushing and receiving yards',lrc:'Longest catch',lru:'Longest run',
 pts:'Points',reb:'Rebounds',ast:'Assists','3pm':'Threes',pra:'Points, rebounds, assists',stl:'Steals',blk:'Blocks',stk:'Steals and blocks',dd:'Double-double',g:'Goals',hp:'Points',ha:'Assists',sv:'Saves'};PS.g='Anytime goal';
const YES={g:'to score a goal',td:'to score a TD',ftd:'to score first',dd:'to get a double-double'},MULT={td:1,g:1},RN={td:'TDs',g:'goals',ptd:'passing TDs'};
const MEM={};
function mprops(g,S,P){const c=MEM[g.id];if(c&&c.P===P&&c.S===S&&c.st===g.st&&c.B===BP[g.id])return c.r;const r=mprops0(g,S,P);MEM[g.id]={P,S,B:BP[g.id],st:g.st,r};return r}
function mprops0(g,S,P){const out=[],lv=g.st==='in',tk=g.lg;for(const q of P){const img=/nfl|nba|wnba|nhl/.test(tk)?`https://a.espncdn.com/i/headshots/${tk}/players/full/${q.i}.png`:'';
 const X=lv?null:BP[g.id]?.[pkey(q.n)];for(const k of new Set([...Object.keys(q.k),...Object.keys(X||{})])){if(!PS[k])continue;const L=(q.k[k]||[]).map(r=>[r[0]-.5,r[1]]),v=lv&&S?boxStat(S,q.i,k):null,cur=v??null,b={t:q.t,pid:q.i,n:q.n,pos:q.x,img,k,cur,L,mk:1},F=X?.[k];
  if(F&&(F[2]!=null||YES[k])){out.push({...b,ln:YES[k]?.5:F[0],o:F[1],u:YES[k]?null:F[2],bk:F[3]});continue}
  if(YES[k]){const x=price(lad(L,.5)??0,.07);if((x!=null||L.length>1)&&!(cur>0&&!MULT[k]))out.push({...b,ln:.5,o:cur>0?null:x,u:null});continue}
  const e=even(L,x=>cur==null||x>cur,1e9);if(!e)continue;const x=price(e[1]),y=price(1-e[1]);out.push({...b,ln:e[0],o:x!=null&&y!=null&&Math.abs(e[1]-.5)<.36?x:null,u:x!=null&&y!=null&&Math.abs(e[1]-.5)<.36?y:null})}}
 return out.filter(p=>p.o!=null||p.u!=null||rungs(p).length)}
function props(g,S){const X=mkt(g)?.p;if(X?.length)return mprops(g,S,X);const out=[],F=g.st==='in'?left(g):1;if(g.st==='in'&&(!S||F<.03))return out;let cur=0;
 const add=(t,l,k,mean,sd)=>{if(g.st==='in'){const v=boxStat(S,l.id,k);if(v==null)return;cur=v;mean=v+mean*F;sd=Math.max(sd*Math.sqrt(F),.45)}const ln=Math.max(half(mean),cur+.5);if(ln<.5)return;const p=1-Phi((ln-mean)/sd),x=price(p),y=price(1-p);if(x!=null&&y!=null)out.push({t,pid:l.id,n:l.n,pos:l.pos,img:l.img,k,ln,o:x,u:y,av:mean,m:mean,sd,cur})};
 for(const t of['a','h']){const T=g[t],gp=Math.max(1,((T.rec0||T.rec).match(/\d+/g)||[1]).reduce((a,b)=>a+ +b,0));for(const l of T.ld||[]){
  if(/basketball/.test(LG[g.lg].p)){const k={pointsPerGame:'pts',reboundsPerGame:'reb',assistsPerGame:'ast'}[l.k];if(k&&l.v>0)add(t,l,k,l.v,k==='pts'?1.6+.25*l.v:.7+.33*l.v)}
  else if(/football/.test(LG[g.lg].p)){const n=r=>+(l.d.replace(/,/g,'').match(r)||[])[1]||0,yd=n(/(\d+) YDS/),td=n(/(\d+) TD/);if(gp<3||!yd)continue;
   if(/passing/.test(l.k)){const at=n(/\/(\d+)/),q=cl(Math.round(at/32),1,gp);add(t,l,'pyd',yd/q*.98,66);add(t,l,'ptd',td/q+.02,1.12)}
   else{const ru=/rushing/.test(l.k),c=n(ru?/(\d+) CAR/:/(\d+) REC/),q=gp,m=yd/q*.95;add(t,l,ru?'ruy':'rcy',m,8+.46*m);if(!ru&&c)add(t,l,'rec',c/q,1+.3*c/q);
    const v=g.st==='in'?boxStat(S,l.id,'td'):0;if(v==null||v>0)continue;const p=1-Math.exp(-Math.max(td,.8)/q*F),x=price(p,.07);if(x!=null)out.push({t,pid:l.id,n:l.n,pos:l.pos,img:l.img,k:'td',ln:.5,o:x,u:null,av:td/q,m:td/q*F,cur:0})}}}}
 return out}
const STEP={pts:5,reb:2,ast:2,pyd:25,ptd:1,ruy:20,rcy:20,rec:1};
/* 25+, 30+ and so on, around the main number */
function rungs(p){if(p.L)return YES[p.k]&&!MULT[p.k]?[]:p.L.filter(r=>r[0]+.5>Math.max(p.cur||0,MULT[p.k]?1:0)).map(r=>[r[0]+.5,price(r[1],.06)]).filter(r=>r[1]!=null);const s=STEP[p.k];if(!s)return[];const b=Math.round(p.m/s)*s,o=[];for(let i=-2;i<=3;i++){const n=b+i*s;if(n<=Math.max(p.cur,0)||n<1)continue;const x=price(1-Phi((n-.5-p.m)/p.sd),.06);if(x!=null)o.push([n,x])}return o}
/* one door for every price. id = game|market|side|line */
function quote(G,id,SS){const [gid,mk,sd,ln]=id.split('|'),g=G[gid];if(!g||g.st==='post'||g.st==='dead')return null;
 const ev=`${g.a.n} ${LG[g.lg].p?'at':'vs'} ${g.h.n}`,b={id,gid,lg:g.lg,mk,side:sd,ev,start:g.start,live:g.st==='in'},m=main(g);
 if(g.lg==='esp')return equote(g,b,mk,sd,ln);
 if(g.lg==='ten'&&/^(ts|te|asp|atot|st|dc|tk)$/.test(mk))return tquote(g,b,mk,sd,ln);if(g.lg==='ten'&&!/^(sp|ml|tot)$/.test(mk))return null;
 const M0=(s,x)=>s==='sp'?x.sp:s==='tot'?x.tot:x.ml;
 if(mk==='sg'){const [s,w,q]=sd.split(':'),Z=segModel(g,s);if(!Z)return null;const x=M0(w,segLine(Z,g.lg))[q];if(x==null)return null;const T=g[q],nm=SEGN[s],z={...b,sg:s,w,q,grp:`sg${s}${w==='tot'?'t':'s'}`,kind:`${nm} ${w==='sp'?'spread':w==='tot'?'total':'winner'}`,logo:T?.logo};
  return w==='ml'?{...z,o:x,pick:`${T.n} to win the ${nm.toLowerCase()}`}:w==='sp'?{...z,line:x[0],o:x[1],pick:`${T.n} ${sg(x[0])}, ${nm.toLowerCase()}`}:{...z,line:x[0],ou:q,o:x[1],pick:`${q==='o'?'Over':'Under'} ${x[0]}, ${nm.toLowerCase()}`}}
 if(mk==='mg'){const M=model(g),B=BANDS[g.lg],i=+ln;if(!M||M.f<.03||!B[i])return null;const lo=B[i],hi=B[i+1]?B[i+1]-1:null,U=x=>up(M,'S',x),o=price(sd==='h'?U(lo-.5)-(hi==null?0:U(hi+.5)):1-U(.5-lo)-(hi==null?0:1-U(-hi-.5)),.1);return o==null?null:{...b,lo,hi,o,grp:'side',pick:`${g[sd].n} by ${hi==null?lo+' or more':hi===lo?lo:lo+' to '+hi}`,kind:'Winning margin',logo:g[sd].logo}}
 if(mk==='ot'){const M=model(g),P=LG[g.lg].P;if(!M||M.f<.03||g.per>P)return null;const w=g.lg==='nhl'||g.lg==='mlb'?.82:.95,p=(Phi((.5-M.m)/M.sd)-Phi((-.5-M.m)/M.sd))*(/football/.test(LG[g.lg].p)?1.7:1.25)*w,z=mkt(g)?.ot??p,o=price(sd==='y'?z:1-z,.05);return o==null?null:{...b,o,grp:'ot',pick:sd==='y'?'Goes to overtime':'No overtime',kind:g.lg==='mlb'?'Extra innings':'Overtime'}}
 if(mk==='pr'){if(g.st==='pre'&&Date.now()>=g.start)return null;const [pid,k]=sd.split(':'),P=props(g,SS?.[gid]).find(x=>x.pid===pid&&x.k===k);if(!P)return null;
  if(!/^[ou]$/.test(ln)){const r=rungs(P).find(x=>x[0]===+ln);return r?{...b,line:r[0]-.5,ou:'o',alt:r[0],k,pid,o:r[1],grp:'pr'+pid+k,face:P.img,pick:`${P.n} ${r[0]}+ ${RN[k]||PS[k].toLowerCase()}`,kind:'Alt prop'}:null}
const o=ln==='o'?P.o:P.u;if(o==null)return null;return{...b,line:P.ln,ou:ln,k,pid,o,grp:'pr'+pid+k,face:P.img,pick:YES[k]?`${P.n} ${YES[k]}`:`${P.n} ${ln==='o'?'over':'under'} ${P.ln}`,kind:PS[k]}}
 if(!m)return null;const T=g[sd];
 if(mk==='sp'){const x=m.sp[sd];return x&&{...b,line:x[0],o:x[1],grp:'side',pick:`${T.n} ${sg(x[0])}`,kind:'Spread',logo:T.logo}}
 if(mk==='ml'){const o=m.ml[sd];return o==null?null:{...b,o,grp:'side',pick:`${T.n} to win`,kind:g.lg==='ten'?'Match winner':'Moneyline',logo:T.logo}}
 if(mk==='tot'){const x=m.tot[sd];return x&&{...b,line:x[0],o:x[1],grp:'tot',pick:`${sd==='o'?'Over':'Under'} ${x[0]}`,kind:'Total'}}
 const M=model(g),l=+ln;if(!M)return null;
 if(mk==='asp'){const o=price(sd==='h'?up(M,'S',-l):1-up(M,'S',l));return o==null?null:{...b,line:l,o,grp:'side',pick:`${T.n} ${sg(l)}`,kind:'Alt spread',logo:T.logo}}
 if(M.t==null)return null;
 if(mk==='atot'){const p=up(M,'T',l),o=price(sd==='o'?p:1-p);return o==null?null:{...b,line:l,o,grp:'tot',pick:`${sd==='o'?'Over':'Under'} ${l}`,kind:'Alt total'}}
 if(mk==='tt'){const w=sd[0],q=sd[1],X=teamTot(g,M,w);if(l!==X.ln)return quote(G,`${gid}|tt|${sd}|${X.ln}`);const p=up(X,'T',l),o=price(q==='o'?p:1-p);return o==null?null:{...b,line:l,o,grp:'tt'+w,w,ou:q,pick:`${g[w].n} ${q==='o'?'over':'under'} ${l}`,kind:'Team total',logo:g[w].logo}}
 return null}
function teamTot(g,M,w){const L=mkt(g)?.['t'+w],z=Math.sqrt(M.sd**2+M.sdt**2)/2,F=fit(L,z),e=F&&even(L,x=>x>g[w].sc);if(e)return{t:F[0],sdt:F[1],T:L,ln:e[0]};const m=(M.t+(w==='h'?M.m:-M.m))/2;return{t:m,sdt:z,m,ln:Math.max(Math.floor(m)+.5,g[w].sc+.5),sd:Math.sqrt(M.sd**2+M.sdt**2)/2}}
/* parlays: picks from the same game are linked, so each extra one pays 12% less */
function slipMath(L){const by={};let d=1,sg=0;for(const l of L){d*=dec(l.o);by[l.gid]=(by[l.gid]||0)+1}for(const k in by)sg+=by[k]-1;d=Math.max(1.01,d*Math.pow(.88,sg));return{d,sg}}
function clash(L){const s={};for(const l of L){const k=l.gid+(LG[l.lg]?.p===''?'':l.grp);if(s[k])return[s[k],l];s[k]=l}return null}
/* ---------- grading ---------- */
function boxStat(S,pid,k){const P=S?.boxscore?.players;if(!P?.length)return undefined;let seen=false,v=0;
 const SUM={stk:['stl','blk'],pra:['pts','reb','ast'],rry:['ruy','rcy'],hp:['g','ha']}[k];if(SUM){const V=SUM.map(x=>boxStat(S,pid,x));return V.every(x=>x==null)?null:V.reduce((a,b)=>a+(b||0),0)}
 if(k==='dd'){const V=['pts','reb','ast','stl','blk'].map(x=>boxStat(S,pid,x));return V.every(x=>x==null)?null:+(V.filter(x=>x>=10).length>1)}
 const want={pts:['','PTS'],reb:['','REB'],ast:['','AST'],'3pm':['','3PT'],stl:['','STL'],blk:['','BLK'],g:['','G'],ha:['','A'],sv:['','SV'],pyd:['passing','YDS'],ptd:['passing','TD'],int:['passing','INT'],cmp:['passing','C/ATT'],att:['passing','C/ATT',1],ruy:['rushing','YDS'],car:['rushing','CAR'],lru:['rushing','LONG'],rcy:['receiving','YDS'],rec:['receiving','REC'],lrc:['receiving','LONG'],td:0,ftd:0}[k];
 for(const t of P)for(const s of t.statistics||[])for(const a of s.athletes||[]){if(String(a.athlete?.id)!==String(pid))continue;if(a.didNotPlay||!(a.stats||[]).length)continue;const L=s.labels||s.names||[],nm=(s.name||'').toLowerCase(),at=(x,i=0)=>+(/^(-?[\d.]+)(?:[/-](\d+))?/.exec(a.stats[L.indexOf(x)]||'')||[])[i+1]||0;if(L.includes('TOI')&&/^0?0:00$/.test(a.stats[L.indexOf('TOI')]))continue;seen=true;
  if(k==='ftd'){if(firstTd(S)?.startsWith(a.athlete.displayName))v=1}else if(!want){if(nm==='rushing'||nm==='receiving')v+=at('TD')}else if(want[0]===''||want[0]===nm){if(L.includes(want[1]))v=at(want[1],want[2])}}
 return seen?v:null}
const firstTd=S=>(S?.scoringPlays||[]).find(p=>/touchdown|return|recovery/i.test(p.type?.text||'')&&!/two.point|2pt|safety/i.test(p.type?.text||''))?.text;
/* g: {st,done,h,a} scores. S: box score, only for props. Returns won, lost, void or open, plus the number to show */
function grade(l,g,S){if(!g||g.st==='pre')return{r:'open'};if(g.st==='dead')return{r:'void'};if(g.lg==='ten')return tgrade(l,g);if(g.lg==='esp')return egrade(l,g);const h=g.h.sc,a=g.a.sc,fin=g.st==='post'&&g.done;let x,v;
 if(l.mk==='pr'){v=boxStat(S,l.pid,l.k);if(v===undefined)return{r:'open'};if(v===null)return{r:fin?'void':'open',v:0};x=l.ou==='o'?v-l.line:l.line-v;if(!fin&&l.ou==='o'&&x>0)return{r:'won',v};if(!fin&&l.k==='ftd'&&firstTd(S))return{r:'lost',v}}
 else if(l.mk==='sp'||l.mk==='asp'){v=l.side==='h'?h-a:a-h;x=v+l.line}
 else if(l.mk==='ml'){v=l.side==='h'?h-a:a-h;x=v}
 else if(l.mk==='sg'){const n=segPts(g,l.sg);if(g.st==='post'&&!(g.h.ls||[]).length)return{r:'open'};const over=segOver(g,l.sg);v=l.w==='tot'?n.h+n.a:l.q==='h'?n.h-n.a:n.a-n.h;x=l.w==='tot'?(l.q==='o'?v-l.line:l.line-v):v+(l.line||0);return{r:over?(x>0?'won':x<0?'lost':'void'):'open',v,x}}
 else if(l.mk==='mg'){v=l.side==='h'?h-a:a-h;x=v>=l.lo&&(l.hi==null||v<=l.hi)?1:-1}
 else if(l.mk==='ot'){const o=g.per>LG[l.lg].P;if(o)return{r:l.side==='y'?'won':'lost'};x=l.side==='y'?-1:1}
 else if(l.mk==='tt'){v=g[l.w].sc;x=l.ou==='o'?v-l.line:l.line-v}
 else{v=h+a;x=l.side==='o'?v-l.line:l.line-v}
 return{r:!fin?'open':x>0?'won':x<0?'lost':'void',v,x}}
/* legs carry .r once graded. A void leg drops out; one lost leg loses the ticket */
function settle(b){const L=b.legs;if(L.some(l=>l.r==='lost'))return{r:'lost',pay:0};if(L.some(l=>!l.r||l.r==='open'))return null;const on=L.filter(l=>l.r==='won');if(!on.length)return{r:'void',pay:b.stake};return{r:'won',pay:Math.round(b.stake*slipMath(on).d*100)/100}}
/* chance a leg lands from here, for cash out */
function legP(l,g){if(l.r==='won'||l.r==='void')return 1;if(l.r==='lost')return 0;if(g?.lg==='ten'){return tProb(l,g)}if(g?.lg==='esp')return eProb(l,g);const base=imp(l.o)*.956;if(g&&l.mk==='sg'){const Z=segModel(g,l.sg);if(Z?.mk){if(l.w==='ml'){const w=Z.w?Z.w[0]/(Z.w[0]+Z.w[1]):null;return w==null?null:l.q==='h'?w:1-w}const p=l.w==='tot'?up(Z,'T',l.line):l.q==='h'?up(Z,'S',-l.line):1-up(Z,'S',l.line);return l.w==='tot'&&l.q==='u'?1-p:p}}
 if(g&&l.mk==='pr'){const L=mkt(g)?.p?.find(q=>q.i===l.pid)?.k[l.k],p=L&&lad(L.map(r=>[r[0]-.5,r[1]]),l.line,1e9);if(p!=null)return l.ou==='o'?p:1-p}
 if(!g||!/^(sp|asp|ml|tot|atot|tt)$/.test(l.mk))return g&&g.st==='in'?null:base;const M=model(g);if(!M)return null;
 if(l.mk==='ml'&&M.w){const w=M.w[0]/(M.w[0]+M.w[1]);return l.side==='h'?w:1-w}
 if(l.mk==='sp'||l.mk==='asp'||l.mk==='ml')return l.side==='h'?up(M,'S',-(l.line||0)):1-up(M,'S',l.line||0);if(M.t==null)return base;
 if(l.mk==='tt'){const X=teamTot(g,M,l.w),p=up(X,'T',l.line);return l.ou==='o'?p:1-p}
 const p=up(M,'T',l.line);return l.side==='o'?p:1-p}
/* play money runs by the month and starts over on the 1st at 5 AM. weekOf names the month a bet belongs to */
/* the bank dropped to $100 on Dec 29 2026, and everyone started fresh then: older bets no longer touch the balance */
const BANK=100,FRESH=1798573510921;
function weekOf(t){const d=new Date(t-5*36e5);return`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-01`}
function nextReset(t){const [y,m]=weekOf(t).split('-');return new Date(+y,+m,1,5)}
const balance=(B,w)=>Math.round((BANK+B.filter(b=>b.week===w&&!(b.at<FRESH)).reduce((s,b)=>s-b.stake+(b.pay||0),0))*100)/100;
if(typeof module!=='undefined')module.exports={eTeam,eSeg,eSegs,eEven,egrade,FRESH,eModel,eLines,tModel,tMatch,tGame,tBreak,tSet,tProb,BP,pkey,YES,MK,DP,QK,mkt,lad,fit,even,lines,teamTot,segModel,segLine,segPts,rungs,LG,Phi,Inv,dec,amer,price,num,norm,left,model,main,props,quote,slipMath,clash,boxStat,grade,settle,legP,weekOf,nextReset,balance,BANK,FRESH};
