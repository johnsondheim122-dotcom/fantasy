const {chromium}=require('playwright-core'),fs=require('fs');
(async()=>{const [,,url,to]=process.argv,b=await chromium.launch({channel:'chrome'}),c=await b.newContext({viewport:{width:402,height:874},timezoneId:'America/New_York'}),p=await c.newPage(),err=[];
 p.on('pageerror',e=>err.push(String(e.message).slice(0,120)));
 await p.goto(url,{waitUntil:'load',timeout:30000});await p.waitForFunction(()=>window.fantasyGaps&&window.fantasyGaps().on,null,{timeout:25000}).catch(()=>err.push('the live numbers did not start'));
 const look=()=>p.evaluate(()=>[...document.querySelectorAll('#view .b .o')].map(e=>e.textContent).join()),seen=new Set();
 for(let i=0;i<10;i++){seen.add(await look());await p.waitForTimeout(3000)}
 // every tab opens and has something on it
 for(const t of ['futures','props','next','rules','games']){const n=await p.evaluate(t=>{const e=document.querySelector(`#tabs [data-v="${t}"]`);if(!e||e.hidden)return -1;e.click();return document.getElementById('view').innerText.trim().length},t);if(n>=0&&n<25)err.push(`the ${t} tab is empty`);await p.waitForTimeout(300)}
 // what the screen really says (Sonds 12/28: "there r gaps wtf, look at futures and champ line"): a title price a few cents beside the championship line, a price past +3000 that no ticket takes
 const scr=await p.evaluate(()=>{const out=[],tab=t=>{const e=document.querySelector(`#tabs [data-v="${t}"]`);if(e&&!e.hidden)e.click();return !!e&&!e.hidden},num=e=>e?+e.textContent.replace('\u2212','-'):NaN,ip=o=>o>0?100/(o+100):-o/(100-o),T={};
  for(const t of ['futures','props','next','games'])if(tab(t)){for(const e of document.querySelectorAll('#view button.b[data-id] .o'))if(num(e)>3000)out.push(`Price: ${e.closest('[data-id]').dataset.id} shows ${e.textContent}, no ticket takes that`);
   if(t==='futures')for(const r of document.querySelectorAll('#futures .fut')){const n=r.querySelector('[data-tn]'),o=num(r.querySelector('button.b .o'));if(n&&o)T[n.dataset.tn]??=o}
   if(t==='next')for(const r of document.querySelectorAll('#next .champ .row')){const n=(r.querySelector('.tn b')||{}).textContent,o=num([...r.querySelectorAll('.b .o')].pop()),x=T[n];if(o&&x&&x!==o&&Math.abs(ip(x)-ip(o))<.012)out.push(`Title: ${n} ${x} in futures, ${o} on the championship line`)}}
  return [...new Set(out)]}).catch(e=>{err.push('screen check: '+String(e.message).slice(0,80));return []});
 const g=await p.evaluate(()=>window.fantasyGaps?window.fantasyGaps():{list:[]});await b.close();
 const o={at:Math.floor(Date.now()/1000),n:seen.size,gaps:g.list.filter(x=>x.n>1).map(x=>[x.t,x.n,x.at,x.last]).concat(scr.map(t=>[t,2,Date.now(),Date.now()])).slice(0,12),err:[...new Set(err)].slice(0,5)};
 fs.writeFileSync(to+'.new',JSON.stringify(o));fs.renameSync(to+'.new',to);console.log(`gaps: ${o.gaps.length}, errors: ${o.err.length}, ${o.n} different boards`)})().catch(e=>{console.log('FAILED '+e.message.split('\n')[0]);process.exit(1)});
