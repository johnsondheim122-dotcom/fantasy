import json,urllib.request as u,time,datetime as dt,collections
B='https://api.elections.kalshi.com/trade-api/v2/'
def g(p):
    for i in range(4):
        try:return json.loads(u.urlopen(u.Request(B+p,headers={'User-Agent':'curl/8'}),timeout=20).read())
        except Exception as e:err=e;time.sleep(1.5)
    print('@@ ERR',p[:120],err);return {}
now=dt.datetime.now(dt.timezone.utc);iso=lambda h:(now+dt.timedelta(hours=h)).strftime('%Y-%m-%dT%H:%M:%SZ')
M=[]
for ty in('tennis_tournament_singles','tennis_tournament_doubles'):M+=g(f'milestones?limit=500&type={ty}&minimum_start_date={iso(-9)}').get('milestones') or []
print('@@ n',len(M));print('@@ MS',json.dumps(M[0])[:1500])
L=[]
for i in range(0,len(M),60):L+=g('live_data/batch?'+'&'.join('milestone_ids='+m['id'] for m in M[i:i+60])).get('live_datas') or []
K=collections.Counter();SK=collections.Counter()
for x in L:
    K.update(k for k,v in x['details'].items() if v not in(None,'',[],{}));SK.update((k,) for k,v in (x['details'].get('competitor1_statistics') or {}).items() if v not in(None,''))
print('@@ keys',dict(K));print('@@ stat keys',{k[0]:v for k,v in SK.items()})
live=[x for x in L if x['details'].get('status') in('live','inprogress','in_progress')] or [x for x in L if x['details'].get('status') not in('not_started','closed','ended',None)]
for x in live[:3]+[x for x in L if x['details'].get('status')in('closed','ended')][:1]:print('@@ LD',json.dumps(x)[:2600])
ev=[m['details'].get('main_game_event_ticker') for m in M if m['id'] in {x['milestone_id'] for x in live[:3]}];print('@@ ev',ev)
for m in M:
    if m['id'] in {x['milestone_id'] for x in live[:2]}:
        print('@@ rel',m.get('related_event_tickers'),m.get('primary_event_tickers'))
        for e in (m.get('related_event_tickers') or [])[:6]:
            j=g('events/'+e+'?with_nested_markets=true').get('event') or {};print('@@ EV',e,j.get('title'),[(k['ticker'][-22:],k.get('yes_sub_title'),k.get('yes_bid_dollars') or k.get('yes_bid'),k.get('yes_ask_dollars') or k.get('yes_ask'),k.get('volume_fp') or k.get('volume')) for k in j.get('markets') or []][:8])
        e=(m['details'].get('main_game_event_ticker') or '');s=e.split('-')[0];j=g('events/'+e+'?with_nested_markets=true').get('event') or {}
        if j.get('markets'):
            t=j['markets'][0]['ticker'];n=int(time.time());c=g(f'series/{s}/markets/{t}/candlesticks?start_ts={n-14400}&end_ts={n}&period_interval=1');print('@@ CS',t,len(c.get('candlesticks')or[]),json.dumps((c.get('candlesticks') or [None])[-1])[:700])
S=[x['ticker'] for c in('Sports',) for x in g('series?category=Sports&limit=2000').get('series') or [] if any(q in x['ticker'] for q in('ITF','ATP','WTA','CHALLENGER','TENNIS','UNITEDCUP'))];print('@@ series',S)
A='https://site.api.espn.com/apis/site/v2/sports/tennis/'
for l in('atp','wta'):
    try:
        j=json.loads(u.urlopen(u.Request(A+l+'/scoreboard',headers={'User-Agent':'curl/8.5.0'}),timeout=20).read());print('@@ espn',l,[(e['name'],e['date'],len(e.get('groupings') or [])) for e in j['events']][:6])
        r=json.loads(u.urlopen(u.Request(A+l+'/rankings',headers={'User-Agent':'curl/8.5.0'}),timeout=20).read());R=r['rankings'][0]['ranks'];print('@@ ranks',len(R),json.dumps(R[0])[:500])
    except Exception as e:print('@@ espn',l,e)
