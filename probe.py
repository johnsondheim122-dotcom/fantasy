import json,time,urllib.request,collections,datetime as dt
K='https://api.elections.kalshi.com/trade-api/v2/'
def get(u,o=None):
    t=time.time()
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0','Origin':'https://johnsondheim122-dotcom.github.io'}),timeout=25);b=r.read()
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
for tag in('nba','nfl','nhl','cfb','cbb'):
    j,t,n,h=get(G+f'events?tag_slug={tag}&closed=false&limit=60&order=startTime&ascending=true&end_date_min='+(dt.datetime.utcnow()-dt.timedelta(hours=8)).strftime('%Y-%m-%dT%H:%M:%SZ'));print('==',tag,len(j or []),t,n)
    for e in(j or [])[:3]:
        print('  ',{k:e.get(k) for k in('slug','title','startTime','live','score','period','elapsed','gameId','ended')},len(e.get('markets') or []),collections.Counter(m.get('sportsMarketType') for m in e.get('markets') or []))
        for m in(e.get('markets') or [])[:2]:print('     ',{k:m.get(k) for k in('question','sportsMarketType','line','outcomes','outcomePrices','bestBid','bestAsk','clobTokenIds','groupItemTitle','acceptingOrders')})
