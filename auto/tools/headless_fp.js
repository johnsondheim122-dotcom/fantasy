const {chromium}=require('playwright-core');
const J=JSON.parse(require('fs').readFileSync(0,'utf8')),KEEP=J.keep.split(','),key=n=>{const w=n.toLowerCase().replace(/[^a-z ]/g,'').split(' ').filter(x=>x&&!['jr','sr','ii','iii','iv'].includes(x));return w[0][0]+' '+w.slice(1).join('')};
const HH=a=>a.map((p,i)=>p+'#'+(i+1)+'/'+a.length+'/'+[...p.replace(/ /g,'')].reduce((s,c)=>(s*31+c.charCodeAt(0))%9973,7));
(async()=>{const t0=Date.now(),b=await chromium.launch({channel:'chrome'}),c=await b.newContext({viewport:{width:1280,height:900},timezoneId:'America/New_York'}),p=await c.newPage(),got={},books={};let total=0,seen=0,last=Date.now();
 await c.route('**/*',r=>/image|media|font/.test(r.request().resourceType())||!/(bettingpros|fantasypros)\.com$/.test(new URL(r.request().url()).host)?r.abort():r.continue());
 await c.route(/v3\/offers\?/,async r=>{try{const x=await r.fetch(),j=await x.json();total=(j._pagination||{}).total_items||total;seen+=(j.offers||[]).length;last=Date.now();for(const o of j.offers||[]){got[o.id]={participants:o.participants,selections:(o.selections||[]).map(s=>({selection:s.selection,books_:s.books||[]}))}}
   if(j.offers)j.offers=j.offers.slice(0,1);
   await r.fulfill({response:x,json:j})}catch(e){await r.continue().catch(()=>{})}});
 p.on('response',async r=>{if(/v3\/books/.test(r.url())){const j=await r.json().catch(()=>null);for(const x of j&&(j.books||j)||[])books[x.id]=x.name||x.short_name}});
 const r=await p.goto(J.urls[0],{waitUntil:'domcontentloaded',timeout:45000}).catch(e=>({status:()=>e.message.split('\n')[0]}));if(r.status()!==200)throw Error('FAILED bettingpros answered '+r.status());
 await p.waitForFunction(()=>document.querySelector('.odds-offer'),null,{timeout:20000});
 // the first 5 rows come with the page itself
 const first=await p.evaluate(()=>{const T=e=>e.innerText.trim().split(/[^!-~]+/).join(' '),H=[...document.querySelector('.odds-offers-header').children].map(c=>(c.querySelector('img')||{alt:''}).alt.replace('Logo for ','').trim());return {wk:(document.title.match(/Week ([0-9]+)/)||[])[1],rows:[...document.querySelectorAll('.odds-offer')].slice(0,5).map(r=>{const k=[...r.children];return [T(k[0]),...['PrizePicks','Underdog'].map(b=>{const e=k[H.indexOf(b)];return e?T(e):''})]})}});
 while(Date.now()-t0<170e3&&(!total||seen+5<total)&&Date.now()-last<20e3)await p.evaluate(async()=>{const W=ms=>new Promise(r=>setTimeout(r,ms));for(let i=0;i<5;i++){const s=document.getElementById('offersIntersectionObserver');if(!s)return;s.scrollIntoView({block:'end'});await W(90);window.scrollBy(0,-900);await W(40)}});
 const id=n=>Object.keys(books).find(i=>books[i]===n),rows=[],add=(n,t,ps,a)=>{if(KEEP.includes(key(n))&&(a[0]||a[1])&&/^(QB|RB|WR|TE|K)$/.test(ps))rows.push([n.replace(/[.]/g,''),t,ps,...a].join('|'))};
 for(const x of first.rows){const m=x[0].match(/^[A-Z]+ at [A-Z]+ (.+) ([A-Z]{2,3}) - (QB|RB|WR|TE|K)$/);if(m)add(m[1],m[2],m[3],x.slice(1).map(s=>{const z=s.match(/^O ([0-9.]+) [(]([^)]+)[)] U [0-9.]+ [(]([^)]+)[)]/);return z?z.slice(1).join(' '):''}))}
 for(const o of Object.values(got)){const q=((o.participants||[])[0]||{}).player;if(!q)continue;const side=(w,i)=>{const s=(o.selections||[]).find(s=>s.selection===w),k=s&&s.books_.find(k=>String(k.id)===String(i));return k&&(k.lines||[]).find(l=>l.active&&!l.is_off&&l.main!==false)},P=v=>v>0?'+'+v:''+v;
  add(q.short_name||q.first_name+' '+q.last_name,q.team,q.position,['PrizePicks','Underdog'].map(n=>{const i=id(n),u=i&&side('over',i),d=i&&side('under',i);return u&&d?[u.line,P(u.cost),P(d.cost)].join(' '):''}))}
 const all=[...new Set(rows)];console.error(`${seen+5} of ${total} rows, ${all.length} kept, ${Math.round((Date.now()-t0)/1000)} s, books ${id('PrizePicks')} ${id('Underdog')}`);
 if(total&&seen+5<.9*total)throw Error(`FAILED only ${seen+5} of ${total} rows`);
 console.log(HH(['FP wk '+first.wk+' '+(seen+5)+' rows on the page'].concat(all.join(';').match(/.{1,950}/g)||[])).join('\n'));await b.close()})().catch(e=>{console.log((/^FAILED/.test(e.message)?'':'FAILED ')+e.message.split('\n')[0]);process.exit(1)});
