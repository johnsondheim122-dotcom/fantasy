import json,time,urllib.request as u,re,datetime as dt,collections
def get(x,h={}):
    for i in range(3):
        try:return json.load(u.urlopen(u.Request(x,headers={'User-Agent':'Mozilla/5.0',**h}),timeout=25))
        except u.HTTPError as e:
            if e.code!=429:return {'err':e.code,'b':e.read()[:200].decode('utf8','ignore')}
            time.sleep(1+i)
        except Exception as e:return {'err':str(e)}
K='https://api.elections.kalshi.com/trade-api/v2/'
S=[s for s in get(K+'series?category=Sports')['series'] if re.search('ATP|WTA|ITF|TENNIS|CHALLENGER|UNITEDCUP|DAVIS',s['ticker']+s['title'].upper())]
print(len(S),[(s['ticker'],s['title']) for s in S][:150]);now=time.time()
for s in S:
    M=get(K+f"markets?series_ticker={s['ticker']}&status=open&limit=1000").get('markets') or []
    time.sleep(.09)
    if M and not re.search('WINNER|CHAMP|RANK|GRAND',s['ticker']):
        E={m['event_ticker'] for m in M};print('OPEN',s['ticker'],len(E),'ev',len(M),'mk')
        for m in M[:3]:print('   ',m['ticker'],'|',m['title'][:110],'|',m['yes_sub_title'],'|',m.get('floor_strike'),m['yes_bid_dollars'],m['yes_ask_dollars'],m['expected_expiration_time'],m.get('occurrence_datetime'))
        e=get(K+'events/'+M[0]['event_ticker']).get('event');print('   EV',json.dumps(e)[:500])
j=get(K+'milestones?limit=100&minimum_start_date='+dt.datetime.fromtimestamp(now-6*3600,dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')+'&category=Sports');print('MS',str(j)[:300])
T=[m for m in j.get('milestones',[]) if 'tennis' in json.dumps(m).lower()];print('tennis ms',len(T),collections.Counter(m['type'] for m in j.get('milestones',[])))
j=get(K+'milestones?limit=100&type=tennis_tournament_singles&minimum_start_date='+dt.datetime.fromtimestamp(now-8*3600,dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'));T=T or j.get('milestones',[]);print('typed',str(j)[:200],len(j.get('milestones',[])))
for m in T[:4]:
    print(json.dumps(m)[:900]);print('LD',json.dumps(get(K+f"live_data/{m['type']}/milestone/{m['id']}"))[:900])
P='https://gamma-api.polymarket.com/'
iso=lambda h:dt.datetime.fromtimestamp(now+h*3600,dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
for t in('tennis','atp','wta','itf','challenger'):
    j=get(P+f'events/keyset?tag_slug={t}&closed=false&limit=20&start_time_min={iso(-8)}&start_time_max={iso(24)}');E=j.get('events') or [];print('PM',t,len(E),j.get('err'))
    for e in E[:5]:print('  ',e['slug'],'|',e['title'],e.get('startTime'),e.get('live'),e.get('score'),e.get('period'),collections.Counter(m.get('sportsMarketType') for m in e['markets']),[x['slug'] for x in e.get('tags',[])])
for t in('atp','wta','itf','challenger'):
    j=get(f'https://site.api.espn.com/apis/site/v2/sports/tennis/{t}/scoreboard');print('ESPN',t,j.get('err'),[(e['name'],e['date'],e.get('endDate'),sum(len(g['competitions']) for g in e.get('groupings',[]))) for e in j.get('events',[])])
    for e in j.get('events',[])[:1]:
        for g in e.get('groupings',[])[:1]:print(json.dumps(g['competitions'][-1])[:2500])
