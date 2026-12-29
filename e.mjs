import {chromium} from 'playwright-core';import fs from 'fs';
const b=await chromium.launch({channel:'chrome'}),U='https://johnsondheim122-dotcom.github.io/fantasy/funny-money/';
const cx=await b.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:1.5,timezoneId:'America/New_York'}),p=await cx.newPage();p.on('pageerror',e=>console.log('PAGEERR',e.message));p.on('response',r=>{if(r.status()>=400)console.log('HTTP',r.status(),r.url().slice(0,150))});
await p.goto(U+'?k='+Date.now());await p.waitForTimeout(9000);const T=async()=>(await p.innerText('#view')).replace(/\s+/g,' ');console.log('ALL',(await T()).slice(0,1500));await p.screenshot({path:'a1.png'});
await p.tap('[data-lg=ten]');await p.waitForTimeout(3000);console.log('TEN',(await T()).slice(0,1500));await p.screenshot({path:'a2.png'});
await p.tap('[data-tn=ATP]');await p.waitForTimeout(400);console.log('ATP',await T());await p.tap('[data-tn=ITF]');await p.waitForTimeout(400);
await p.locator('.tw .gt').first().tap();await p.waitForTimeout(1500);console.log('MATCH',(await p.innerText('#gp')).replace(/\s+/g,' '),await p.getAttribute('.wb','href'));await p.screenshot({path:'a3.png'});
const x=p.locator('#gp .b:not(.no)').first();if(await x.count()){await x.tap();await p.waitForTimeout(400);await p.tap('#sb');await p.fill('#stk','5');for(let i=0;i<4&&!await p.locator('#ov').isHidden();i++){await p.tap('#go').catch(()=>{});await p.waitForTimeout(700)}}
await p.tap('[data-a=back]');await p.waitForTimeout(500);await p.tap('[data-t=bets]');await p.waitForTimeout(1000);console.log('BETS',await T());
await p.tap('[data-t=games]');await p.tap('[data-lg=nba]');await p.waitForTimeout(12000);await p.locator('.row .gt').last().tap();await p.waitForTimeout(2500);console.log('NBA',(await p.innerText('#gp')).replace(/\s+/g,' ').slice(0,700));await p.screenshot({path:'a4.png'});
for(let i=0;i<Number(process.env.N||0);i++){await p.waitForTimeout(6e4);const s=await p.evaluate(()=>JSON.parse(localStorage.fm_bets).map(b=>[b.st,b.stake,b.pay??'',b.legs.map(l=>l.pick+' '+(l.r||'open')+' '+(l.fs||'')).join()].join(' | ')).join(' || '));if(i%8===0||!/^open/.test(s)){console.log('T',i,s);if(!/^open/.test(s))break}}
process.exit(0)
