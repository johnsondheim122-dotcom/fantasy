const {chromium}=require('playwright-core'),fs=require('fs');
(async()=>{const [,,url,to]=process.argv,b=await chromium.launch({channel:'chrome'}),c=await b.newContext({viewport:{width:402,height:874},timezoneId:'America/New_York'}),p=await c.newPage();
 await p.goto(url,{waitUntil:'load',timeout:30000});await p.waitForFunction(()=>window.fantasyClose&&window.fantasyClose(),null,{timeout:25000});await p.waitForTimeout(3500);
 const z=await p.evaluate(()=>window.fantasyClose()),at=new Date().toISOString();await b.close();if(!z)throw Error('no live numbers');
 let O={};try{O=JSON.parse(fs.readFileSync(to,'utf8'))}catch(e){}if(O.wk!==z.wk)O={wk:z.wk,g:{}};let n=0;
 for(const g of z.g)if(!g.b&&g.teams.every(t=>t.ml&&t.tot&&t.proj>0)){O.g[g.k]={at,teams:g.teams};n++}
 fs.writeFileSync(to+'.new',JSON.stringify(O));fs.renameSync(to+'.new',to);console.log(`closing lines: ${n} of ${z.g.length} still open`)})().catch(e=>{console.log('FAILED closing lines '+e.message.split('\n')[0]);process.exit(1)});
