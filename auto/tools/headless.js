const {chromium}=require('playwright-core');
const J=JSON.parse(require('fs').readFileSync(0,'utf8'));
(async()=>{const b=await chromium.launch({channel:'chrome'}),c=await b.newContext({viewport:{width:1280,height:900},timezoneId:'America/New_York'});
 const one=async u=>{const p=await c.newPage(),r=await p.goto(u,{waitUntil:'domcontentloaded',timeout:45000}).catch(e=>({status:()=>e.message.split('\n')[0]}));
  if(r&&r.status()!==200)return [`FAILED ${new URL(u).host} answered ${r.status()}`];
  await p.waitForLoadState('load',{timeout:12000}).catch(()=>{});
  const s=await c.newCDPSession(p);let v=[],all=[];
  for(let k=0;k<11;k++){const x=await s.send('Runtime.evaluate',{expression:J.js,awaitPromise:true,returnByValue:true,replMode:true,timeout:90000});
   if(x.exceptionDetails)return [`FAILED ${new URL(u).host}: ${(x.exceptionDetails.exception||{}).description||x.exceptionDetails.text}`.split('\n')[0]];
   v=[].concat(x.result.value||[]);if(/^MORE TEXT/.test(v[v.length-1]||'')){all.push(...v.slice(0,-1));continue}if(!/^STILL GOING/.test(v[0]||''))break}
  v=all.concat(v);
  await p.close();return v};
 const out=await Promise.all(J.urls.map(one));await b.close();console.log(out.flat().join('\n'))})().catch(e=>{console.log('FAILED '+e.message.split('\n')[0]);process.exit(1)});
