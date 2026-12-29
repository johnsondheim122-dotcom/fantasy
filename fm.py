import json,urllib.request as u,time,datetime as dt,collections
B='https://api.elections.kalshi.com/trade-api/v2/'
def g(p):
    for i in range(4):
        try:return json.loads(u.urlopen(u.Request(B+p,headers={'User-Agent':'curl/8'}),timeout=25).read())
        except Exception as e:err=e;time.sleep(1.5)
    print('@@ ERR',p[:140],err);return {}
now=dt.datetime.now(dt.timezone.utc);iso=lambda h:(now+dt.timedelta(hours=h)).strftime('%Y-%m-%dT%H:%M:%SZ');t0=time.time()
M={}
for ty in('tennis_tournament_singles','tennis_tournament_doubles'):
    cur='';n=0
    for _ in range(30):
        j=g(f'milestones?limit=500&type={ty}&minimum_start_date={iso(-24*60)}{cur}');L=j.get('milestones') or [];n+=len(L)
        for m in L:M[m['id']]=m
        if not j.get('cursor') or not L:break
        cur='&cursor='+j['cursor']
    print('@@',ty,n,min((m['start_date'] for m in M.values()),default=None))
print('@@ total',len(M),round(time.time()-t0,1),'s')
c=collections.Counter()
for m in M.values():
    for k in('first_competitor_id','second_competitor_id'):c[m['details'].get(k)]+=1
print('@@ players',len(c),'5+ matches',sum(v>=5 for v in c.values()))
ids=[m['id'] for m in M.values() if m['start_date']<iso(-24*40)][:60];L=g('live_data/batch?'+'&'.join('milestone_ids='+i for i in ids)).get('live_datas') or [];print('@@ old live data',len(ids),len(L),sum(bool(x['details'].get('winner')) for x in L),json.dumps(L[0]['details'].get('competitor1_round_scores')) if L else '')
for lg,i in(('basketball/nba','401910210'),('hockey/nhl','401893012'),('football/nfl','401873140')):
    s=json.loads(u.urlopen(u.Request('https://site.api.espn.com/apis/site/v2/sports/'+lg+'/summary?event='+i,headers={'User-Agent':'curl/8.5.0'}),timeout=20).read())
    print('@@ team',lg,[(x['name'],x.get('label'),x['displayValue']) for x in s['boxscore']['teams'][0]['statistics']]);print('@@ lead',json.dumps(s.get('leaders'))[:700])
