/* Funny Money: pricing, slip math and grading. No page code in here, so it can be tested alone. */
const LG={
 nfl:{n:'NFL',p:'football/nfl',wk:1,sd:12.8,sdt:13.3,P:4,L:900,faces:1},
 nba:{n:'NBA',p:'basketball/nba',sd:12.4,sdt:17.5,P:4,L:720,faces:1},
 cfb:{n:'College football',p:'football/college-football',wk:1,q:'groups=80&limit=120',sd:15.5,sdt:16,P:4,L:900},
 cbb:{n:'College hoops',p:'basketball/mens-college-basketball',sd:10.8,sdt:15.5,P:2,L:1200},
 nhl:{n:'NHL',p:'hockey/nhl',sd:2.45,sdt:2.3,P:3,L:1200,ml1:1},
 mlb:{n:'MLB',p:'baseball/mlb',sd:4.3,sdt:4.4,P:9,L:0,ml1:1},
 wnba:{n:'WNBA',p:'basketball/wnba',sd:11.8,sdt:15.5,P:4,L:600,faces:1}};
const cl=(v,a,b)=>Math.min(b,Math.max(a,v));
const Phi=z=>{const t=1/(1+.2316419*Math.abs(z)),d=.3989422804*Math.exp(-z*z/2),p=d*t*(.31938153+t*(-.356563782+t*(1.781477937+t*(-1.821255978+t*1.330274429))));return z>0?1-p:p};
const Inv=p=>{let a=-6,b=6;for(let i=0;i<50;i++){const m=(a+b)/2;Phi(m)<p?a=m:b=m}return(a+b)/2};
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
function left(g){const L=LG[g.lg];if(g.st==='pre')return 1;if(g.st!=='in')return 0;if(g.lg==='mlb'){const top=/top|mid/i.test(g.det);return cl((9-g.per+(top?.75:.25))/9,.03,1)}
 if(g.per>L.P)return cl(g.clk/(L.P*L.L),.004,.06);return cl(((L.P-g.per)*L.L+g.clk)/(L.P*L.L),0,1)}
/* expected final margin and total. Before a game it follows the posted line; during one it follows score, clock and win chance */
function model(g){const L=LG[g.lg],o=g.o;if(!o||g.st==='dead'||g.st==='post')return null;let m=null,t=(o.tot.o||o.tot.u)?.[0]??null;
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
function segModel(g,s){const M=model(g),L=LG[g.lg];if(!M||segOver(g,s))return null;const S=seg(g,s),el=1-M.f,left=S.b-Math.max(S.a,Math.min(el,S.b)),n=g.st==='in'?segPts(g,s):{h:0,a:0};if(left<=0||(g.st==='in'&&left<(S.b-S.a)*.06))return null;
 const f=Math.max(M.f,.001),cur=g.st==='in'?g.h.sc-g.a.sc:0,ct=g.st==='in'?g.h.sc+g.a.sc:0;return{m:n.h-n.a+(M.m-cur)/f*left,sd:L.sd*Math.sqrt(left)*1.04,t:M.t==null?null:n.h+n.a+(M.t-ct)/f*left,sdt:L.sdt*Math.sqrt(left)*1.04}}
function segLine(M){const k=half(M.m),x=price(1-Phi((k-M.m)/M.sd)),y=price(Phi((k-M.m)/M.sd)),w=1-Phi(-M.m/M.sd),r={sp:{},tot:{},ml:{h:price(w),a:price(1-w)}};if(x!=null&&y!=null)r.sp={h:[-k,x],a:[k,y]};
 if(M.t!=null){const j=Math.max(.5,Math.floor(M.t)+.5),p=1-Phi((j-M.t)/M.sdt),u=price(p),v=price(1-p);if(u!=null&&v!=null)r.tot={o:[j,u],u:[j,v]}}return r}
/* winning margin bands and overtime */
const BANDS={nfl:[1,7,13,19],cfb:[1,8,15,22],nba:[1,6,11,16],wnba:[1,6,11,16],cbb:[1,6,11,16],nhl:[1,2,3],mlb:[1,2,3]};
const half=x=>Math.round(x-.5)+.5;
function main(g){if(g.st==='pre'){if(!g.o||Date.now()>=g.start+6e5)return null;return g.o}
 if(g.st!=='in')return null;const M=model(g);if(!M||M.f<.012)return null;
 const k=half(M.m),ph=1-Phi((k-M.m)/M.sd),mh=1-Phi((0-M.m)/M.sd),r={sp:{h:null,a:null},tot:{o:null,u:null},ml:{h:price(mh),a:price(1-mh)}},x=price(ph),y=price(1-ph);
 if(x!=null&&y!=null)r.sp={h:[-k,x],a:[k,y]};
 if(M.t!=null){const j=Math.floor(M.t)+.5,po=1-Phi((j-M.t)/M.sdt),u=price(po),v=price(1-po);if(u!=null&&v!=null)r.tot={o:[j,u],u:[j,v]}}
 return r}
/* player props: a line at the season average, graded off the box score */
const PS={pts:'Points',reb:'Rebounds',ast:'Assists',pyd:'Passing yards',ptd:'Passing TDs',ruy:'Rushing yards',rcy:'Receiving yards',rec:'Receptions',td:'Anytime touchdown'};
function props(g,S){const out=[],F=g.st==='in'?left(g):1;if(g.st==='in'&&(!S||F<.03))return out;let cur=0;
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
function rungs(p){const s=STEP[p.k];if(!s)return[];const b=Math.round(p.m/s)*s,o=[];for(let i=-2;i<=3;i++){const n=b+i*s;if(n<=Math.max(p.cur,0)||n<1)continue;const x=price(1-Phi((n-.5-p.m)/p.sd),.06);if(x!=null)o.push([n,x])}return o}
/* one door for every price. id = game|market|side|line */
function quote(G,id,SS){const [gid,mk,sd,ln]=id.split('|'),g=G[gid];if(!g||g.st==='post'||g.st==='dead')return null;
 const ev=`${g.a.n} at ${g.h.n}`,b={id,gid,lg:g.lg,mk,side:sd,ev,start:g.start,live:g.st==='in'},m=main(g);
 const M0=(s,x)=>s==='sp'?x.sp:s==='tot'?x.tot:x.ml;
 if(mk==='sg'){const [s,w,q]=sd.split(':'),Z=segModel(g,s);if(!Z)return null;const x=M0(w,segLine(Z))[q];if(x==null)return null;const T=g[q],nm=SEGN[s],z={...b,sg:s,w,q,grp:`sg${s}${w==='tot'?'t':'s'}`,kind:`${nm} ${w==='sp'?'spread':w==='tot'?'total':'winner'}`,logo:T?.logo};
  return w==='ml'?{...z,o:x,pick:`${T.n} to win the ${nm.toLowerCase()}`}:w==='sp'?{...z,line:x[0],o:x[1],pick:`${T.n} ${sg(x[0])}, ${nm.toLowerCase()}`}:{...z,line:x[0],ou:q,o:x[1],pick:`${q==='o'?'Over':'Under'} ${x[0]}, ${nm.toLowerCase()}`}}
 if(mk==='mg'){const M=model(g),B=BANDS[g.lg],i=+ln;if(!M||M.f<.03||!B[i])return null;const lo=B[i],hi=B[i+1]?B[i+1]-1:null,m=sd==='h'?M.m:-M.m,o=price(Phi(((hi==null?99:hi+.5)-m)/M.sd)-Phi((lo-.5-m)/M.sd),.1);return o==null?null:{...b,lo,hi,o,grp:'side',pick:`${g[sd].n} by ${hi==null?lo+' or more':hi===lo?lo:lo+' to '+hi}`,kind:'Winning margin',logo:g[sd].logo}}
 if(mk==='ot'){const M=model(g),P=LG[g.lg].P;if(!M||M.f<.03||g.per>P)return null;const w=g.lg==='nhl'||g.lg==='mlb'?.82:.95,p=(Phi((.5-M.m)/M.sd)-Phi((-.5-M.m)/M.sd))*(/football/.test(LG[g.lg].p)?1.7:1.25)*w,o=price(sd==='y'?p:1-p,.05);return o==null?null:{...b,o,grp:'ot',pick:sd==='y'?'Goes to overtime':'No overtime',kind:g.lg==='mlb'?'Extra innings':'Overtime'}}
 if(mk==='pr'){if(g.st==='pre'&&Date.now()>=g.start)return null;const [pid,k]=sd.split(':'),P=props(g,SS?.[gid]).find(x=>x.pid===pid&&x.k===k);if(!P)return null;
  if(!/^[ou]$/.test(ln)){const r=rungs(P).find(x=>x[0]===+ln);return r?{...b,line:r[0]-.5,ou:'o',alt:r[0],k,pid,o:r[1],grp:'pr'+pid+k,face:P.img,pick:`${P.n} ${r[0]}+ ${PS[k].toLowerCase()}`,kind:'Alt prop'}:null}
const o=ln==='o'?P.o:P.u;if(o==null)return null;return{...b,line:P.ln,ou:ln,k,pid,o,grp:'pr'+pid+k,face:P.img,pick:k==='td'?`${P.n} to score a TD`:`${P.n} ${ln==='o'?'over':'under'} ${P.ln}`,kind:PS[k]}}
 if(!m)return null;const T=g[sd];
 if(mk==='sp'){const x=m.sp[sd];return x&&{...b,line:x[0],o:x[1],grp:'side',pick:`${T.n} ${sg(x[0])}`,kind:'Spread',logo:T.logo}}
 if(mk==='ml'){const o=m.ml[sd];return o==null?null:{...b,o,grp:'side',pick:`${T.n} to win`,kind:'Moneyline',logo:T.logo}}
 if(mk==='tot'){const x=m.tot[sd];return x&&{...b,line:x[0],o:x[1],grp:'tot',pick:`${sd==='o'?'Over':'Under'} ${x[0]}`,kind:'Total'}}
 const M=model(g),l=+ln;if(!M)return null;
 if(mk==='asp'){const o=price(Phi(((sd==='h'?M.m:-M.m)+l)/M.sd));return o==null?null:{...b,line:l,o,grp:'side',pick:`${T.n} ${sg(l)}`,kind:'Alt spread',logo:T.logo}}
 if(M.t==null)return null;
 if(mk==='atot'){const p=1-Phi((l-M.t)/M.sdt),o=price(sd==='o'?p:1-p);return o==null?null:{...b,line:l,o,grp:'tot',pick:`${sd==='o'?'Over':'Under'} ${l}`,kind:'Alt total'}}
 if(mk==='tt'){const w=sd[0],q=sd[1],X=teamTot(g,M,w);if(l!==X.ln)return quote(G,`${gid}|tt|${sd}|${X.ln}`);const p=1-Phi((l-X.m)/X.sd),o=price(q==='o'?p:1-p);return o==null?null:{...b,line:l,o,grp:'tt'+w,w,ou:q,pick:`${g[w].n} ${q==='o'?'over':'under'} ${l}`,kind:'Team total',logo:g[w].logo}}
 return null}
function teamTot(g,M,w){const m=(M.t+(w==='h'?M.m:-M.m))/2;return{m,ln:Math.max(Math.floor(m)+.5,g[w].sc+.5),sd:Math.sqrt(M.sd**2+M.sdt**2)/2}}
/* parlays: picks from the same game are linked, so each extra one pays 12% less */
function slipMath(L){const by={};let d=1,sg=0;for(const l of L){d*=dec(l.o);by[l.gid]=(by[l.gid]||0)+1}for(const k in by)sg+=by[k]-1;d=Math.max(1.01,d*Math.pow(.88,sg));return{d,sg}}
function clash(L){const s={};for(const l of L){const k=l.gid+l.grp;if(s[k])return[s[k],l];s[k]=l}return null}
/* ---------- grading ---------- */
function boxStat(S,pid,k){const P=S?.boxscore?.players;if(!P?.length)return undefined;let seen=false,v=0;
 const want={pts:['','PTS'],reb:['','REB'],ast:['','AST'],pyd:['passing','YDS'],ptd:['passing','TD'],ruy:['rushing','YDS'],rcy:['receiving','YDS'],rec:['receiving','REC']}[k];
 for(const t of P)for(const s of t.statistics||[])for(const a of s.athletes||[]){if(String(a.athlete?.id)!==String(pid))continue;if(a.didNotPlay||!(a.stats||[]).length)continue;seen=true;
  const L=s.labels||s.names||[],nm=(s.name||'').toLowerCase(),at=x=>parseFloat(a.stats[L.indexOf(x)])||0;
  if(k==='td'){if(nm==='rushing'||nm==='receiving')v+=at('TD')}else if(want[0]===''||want[0]===nm){if(L.includes(want[1]))v=at(want[1])}}
 return seen?v:null}
/* g: {st,done,h,a} scores. S: box score, only for props. Returns won, lost, void or open, plus the number to show */
function grade(l,g,S){if(!g||g.st==='pre')return{r:'open'};if(g.st==='dead')return{r:'void'};const h=g.h.sc,a=g.a.sc,fin=g.st==='post'&&g.done;let x,v;
 if(l.mk==='pr'){v=boxStat(S,l.pid,l.k);if(v===undefined)return{r:'open'};if(v===null)return{r:fin?'void':'open',v:0};x=l.ou==='o'?v-l.line:l.line-v;if(!fin&&l.ou==='o'&&x>0)return{r:'won',v}}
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
function legP(l,g){if(l.r==='won'||l.r==='void')return 1;if(l.r==='lost')return 0;const base=imp(l.o)*.956;if(!g||!/^(sp|asp|ml|tot|atot|tt)$/.test(l.mk))return g&&g.st==='in'?null:base;const M=model(g);if(!M)return null;const m=l.side==='h'?M.m:-M.m;
 if(l.mk==='sp'||l.mk==='asp'||l.mk==='ml')return Phi((m+(l.line||0))/M.sd);if(M.t==null)return base;
 if(l.mk==='tt'){const X=teamTot(g,M,l.w),p=1-Phi((l.line-X.m)/X.sd);return l.ou==='o'?p:1-p}
 const p=1-Phi((l.line-M.t)/M.sdt);return l.side==='o'?p:1-p}
/* the play week runs Tuesday 5 AM to Tuesday 5 AM, so Monday night counts with the week it ends */
const WEEKLY=200;
function weekOf(t){const d=new Date(t-5*36e5);d.setDate(d.getDate()-(d.getDay()+5)%7);return`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`}
function nextReset(t){const [y,m,d]=weekOf(t).split('-');return new Date(+y,m-1,+d+7,5)}
const balance=(B,w)=>Math.round((WEEKLY+B.filter(b=>b.week===w).reduce((s,b)=>s-b.stake+(b.pay||0),0))*100)/100;
if(typeof module!=='undefined')module.exports={segModel,segLine,segPts,rungs,LG,Phi,Inv,dec,amer,price,num,norm,left,model,main,props,quote,slipMath,clash,boxStat,grade,settle,legP,weekOf,nextReset,balance};
