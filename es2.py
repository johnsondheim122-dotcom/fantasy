import json,urllib.request as u,collections,time,re
K='https://api.elections.kalshi.com/trade-api/v2/'
def g(x,h={}):
    for i in range(4):
        try:return json.loads(u.urlopen(u.Request(x,headers={'User-Agent':'Mozilla/5.0',**h}),timeout=30).read())
        except Exception as e:err=e;time.sleep(1.5*(i+1))
    print('@@ERR',x[:120],err);return {}
iso=lambda h:time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(time.time()+h*3600))
M=[];c=''
for _ in range(6):
    j=g(K+f'milestones?limit=500&type=esports_match&minimum_start_date={iso(-12)}{c}');M+=j.get('milestones') or []
    if not j.get('cursor'):break
    c='&cursor='+j['cursor']
P=collections.defaultdict(list)
for m in M:
    t=(m.get('primary_event_tickers') or m.get('related_event_tickers') or ['?'])[0].split('-')[0];P[t].append(m)
print('@@ N',len(M),{k:len(v) for k,v in P.items()})
for k,v in P.items():
    v.sort(key=lambda m:m['start_date']);print('@@ MS',k,v[0]['start_date'],v[-1]['start_date'],json.dumps(v[len(v)//2])[:1300])
    past=[m for m in v if m['start_date']<iso(0)][-6:]
    if past:
        d=g(K+'live_data/batch?'+'&'.join('milestone_ids='+m['id'] for m in past)).get('live_datas') or []
        for x in d[:6]:print('@@ LD',k,json.dumps(x)[:900])
for s in('KXEBASKETBALLGAME','KXEBBALLGAME','KXEFOOTBALLGAME','KXESOCCERGAME','KXVALORANTGAME','KXLOLGAME'):
    for st in('open','settled'):
        E=g(K+f'events?series_ticker={s}&status={st}&with_nested_markets=true&limit=200').get('events') or []
        if E:
            T=sorted((m.get('occurrence_datetime') or m.get('expected_expiration_time') or '',e['title'],m.get('result')) for e in E for m in e['markets'][:1]);print('@@ EV',s,st,len(E),T[0],T[-1])
            e=E[0];print('@@ EX',json.dumps(e)[:1500])
