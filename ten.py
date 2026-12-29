import json,time,urllib.request as u,re,datetime as dt,collections
def get(x):
    for i in range(3):
        try:return json.load(u.urlopen(u.Request(x,headers={'User-Agent':'Mozilla/5.0'}),timeout=25))
        except u.HTTPError as e:
            if e.code!=429:return {'err':e.code,'b':e.read()[:200].decode('utf8','ignore')}
            time.sleep(1+i)
        except Exception as e:return {'err':str(e)}
K='https://api.elections.kalshi.com/trade-api/v2/';now=time.time()
iso=lambda h:dt.datetime.fromtimestamp(now+h*3600,dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
S=[(s['ticker'],s['title']) for s in get(K+'series?category=Sports')['series'] if re.match('KX(ATP|WTA|ITF|CHALL|UNITED|DAVIS|TENNIS)',s['ticker'])];print('SER',S)
A=[]
for ty in('tennis_tournament_singles','tennis_tournament_doubles'):
    for back in(12,96):
        j=get(K+f'milestones?limit=500&type={ty}&minimum_start_date={iso(-back)}');T=j.get('milestones') or [];print(ty,back,len(T),str(j)[:120] if not T else '',collections.Counter((m['details'].get('tour'),m['details'].get('status')) for m in T))
        if back==12:A+=T
A.sort(key=lambda m:m['start_date']);print('span',A[0]['start_date'],A[-1]['start_date'])
ids=[m['id'] for m in A]
b=get(K+'live_data/batch?'+'&'.join('milestone_ids='+i for i in ids[:60]));print('batch',str(b)[:300])
LD={}
for x in (b.get('live_datas') or []):LD[x['milestone_id']]=x
print('batch n',len(LD),collections.Counter((x['details'].get('status'),x['details'].get('match_status')) for x in LD.values()))
n=0
for m in A:
    x=LD.get(m['id'])
    if x and x['details'].get('status') not in('closed','ended','complete','completed',None) and n<3:n+=1;print('LIVE',json.dumps(m)[:600]);print(json.dumps(x))
M=get(K+'markets?series_ticker=KXITFMATCH&status=open&limit=1000')['markets'];g=[round(float(m['yes_ask_dollars'])-float(m['yes_bid_dollars']),2) for m in M];print('gaps',sorted(g));print(json.dumps(M[0]))
for s in('KXATPSETWINNER','KXATPGTOTAL','KXATPGSPREAD','KXATPGAMESPREAD','KXATPTOTALSETS','KXATPEXACTMATCH','KXATPMATCH','KXWTAGTOTAL','KXATPANYSET','KXITFSETWINNER','KXATPCHALLENGERMATCH','KXUNITEDCUPMATCH'):
    j=get(K+f'markets?series_ticker={s}&status=settled&limit=3');time.sleep(.1)
    for m in (j.get('markets') or [])[:3]:print(s,m['ticker'],'|',m['title'],'|',m['yes_sub_title'],'|',m.get('floor_strike'),m.get('result'),json.dumps(m.get('custom_strike')))
j=get(K+f'milestones?limit=500&type=tennis_tournament_singles&minimum_start_date={iso(-24*50)}');T=j.get('milestones') or [];print('50d',len(T),collections.Counter(m['details'].get('tour') for m in T),[m['related_event_tickers'] for m in T if m['details'].get('tour')=='ATP'][:2])
