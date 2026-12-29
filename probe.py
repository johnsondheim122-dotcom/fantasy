import json,time,urllib.request,collections,datetime as dt
K='https://api.elections.kalshi.com/trade-api/v2/'
def get(u,o=None):
    t=time.time()
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=25);b=r.read()
        return json.loads(b),round(time.time()-t,2),len(b),dict(r.headers)
    except Exception as e:return None,str(e)[:120],0,{}
j,t,n,_=get(K+'series?category=Sports');S=[s['ticker'] for s in (j or {}).get('series') or []]
print('series',len(S),t,n)
import re
for p in('KXNFL','KXNBA','KXNHL','KXNCAAF','KXNCAAMB','KXMLB','KXWNBA'):print(p,' '.join(sorted(x for x in S if x.startswith(p)))[:3500])
for s in('KXNBAGAME','KXNBASPREAD','KXNBATOTAL','KXNBAPTS','KXNFLGAME','KXNFLSPREAD','KXNFLTOTAL','KXNFLPASSYDS','KXNHLGAME','KXNHLSPREAD','KXNHLTOTAL','KXNCAAFGAME','KXNCAAMBGAME','KXNCAAMBSPREAD','KXNCAAMBTOTAL','KXNBA1HSPREAD','KXNFL1HTOTAL'):
    j,t,n,h=get(K+f'markets?series_ticker={s}&status=open&limit=1000');M=(j or {}).get('markets') or []
    print('==',s,len(M),t,n,'cursor',bool((j or {}).get('cursor')))
    for m in M[:2]:print('  ',json.dumps({k:m.get(k) for k in('ticker','event_ticker','title','yes_sub_title','floor_strike','cap_strike','strike_type','yes_bid_dollars','yes_ask_dollars','last_price_dollars','open_time','close_time','expected_expiration_time','occurrence_datetime','volume_fp','status')}))
    time.sleep(.3)
print('#### polymarket')
G='https://gamma-api.polymarket.com/'
j,t,n,h=get(G+'sports');print('sports',t,json.dumps(j)[:1500]);print({k:v for k,v in h.items() if 'access' in k.lower() or 'cache' in k.lower()})

now=dt.datetime.now(dt.timezone.utc);f=lambda h:(now+dt.timedelta(hours=h)).strftime('%Y-%m-%dT%H:%M:%SZ')
for u in ('events/keyset?tag_slug=nba&closed=false&limit=20','events?tag_slug=nba&closed=false&limit=20','events/keyset?tag_slug=nba&closed=false&limit=50&start_time_min='+f(-6)+'&start_time_max='+f(30)):
    j,t,n,h=get(G+u);print('try',u[:80],t,n,list(j)[:4] if isinstance(j,dict) else type(j).__name__,h.get('Cache-Control'),h.get('Age'))
for tag in('nba','nfl','nhl','cfb','ncaab','cbb'):
    j,t,n,h=get(G+f'events/keyset?tag_slug={tag}&closed=false&limit=100&start_time_min={f(-6)}&start_time_max={f(30)}');E=(j or {}).get('events') or (j or {}).get('data') or [] if isinstance(j,dict) else j or []
    print('==',tag,len(E),t,n)
    for e in E[:3]:
        M=e.get('markets') or []
        print('  ',{k:e.get(k) for k in('slug','title','startTime','live','score','period','elapsed','gameId','ended','volume')},len(M),dict(collections.Counter(m.get('sportsMarketType') for m in M)))
        seen=set()
        for m in M:
            if m.get('sportsMarketType') in seen:continue
            seen.add(m.get('sportsMarketType'));print('     ',{k:m.get(k) for k in('question','sportsMarketType','line','outcomes','outcomePrices','bestBid','bestAsk','clobTokenIds','acceptingOrders')})
