const {chromium}=require('playwright-core'),fs=require('fs');
(async()=>{const [,,url,to]=process.argv,b=await chromium.launch({channel:'chrome'}),c=await b.newContext({viewport:{width:402,height:874},timezoneId:'America/New_York'}),p=await c.newPage(),err=[];
 p.on('pageerror',e=>err.push(String(e.message).slice(0,120)));
 await p.goto(url,{waitUntil:'load',timeout:30000});await p.waitForFunction(()=>window.fantasyGaps&&window.fantasyGaps().on,null,{timeout:25000}).catch(()=>err.push('the live numbers did not start'));
 const look=()=>p.evaluate(()=>[...document.querySelectorAll('#view .b .o')].map(e=>e.textContent).join()),seen=new Set();
 for(let i=0;i<10;i++){seen.add(await look());await p.waitForTimeout(3000)}
 // every tab opens and has something on it
 for(const t of ['futures','props','next','rules','games']){const n=await p.evaluate(t=>{const e=document.querySelector(`#tabs [data-v="${t}"]`);if(!e||e.hidden)return -1;e.click();return document.getElementById('view').innerText.trim().length},t);if(n>=0&&n<40)err.push(`the ${t} tab is empty`);await p.waitForTimeout(300)}
 const g=await p.evaluate(()=>window.fantasyGaps?window.fantasyGaps():{list:[]});await b.close();
 const o={at:Math.floor(Date.now()/1000),n:seen.size,gaps:g.list.filter(x=>x.n>1).map(x=>[x.t,x.n,x.at,x.last]).slice(0,12),err:[...new Set(err)].slice(0,5)};
 fs.writeFileSync(to+'.new',JSON.stringify(o));fs.renameSync(to+'.new',to);console.log(`gaps: ${o.gaps.length}, errors: ${o.err.length}, ${o.n} different boards`)})().catch(e=>{console.log('FAILED '+e.message.split('\n')[0]);process.exit(1)});
