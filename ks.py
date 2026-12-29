import json,urllib.request as U,time,collections
def g(p):
    for i in range(4):
        try:return json.load(U.urlopen(U.Request('https://api.elections.kalshi.com/trade-api/v2/'+p,headers={'User-Agent':'x'}),timeout=20))
        except Exception as e:print('ERR',p[:80],e);time.sleep(2)
S=g('series?category=Esports') or {};L=S.get('series') or []
if not L:
    S=g('series?category=Sports') or {};L=S.get('series') or []
print('series',len(L))
for s in L:
    t=(s['ticker']+' '+s['title']+' '+' '.join(s.get('tags') or []))
    if any(k in t.lower() for k in('h2h','2k','esport','ebask','madden','efoot','esocc','gg league','battle','fc ','valhalla','valkyrie')):print(s['ticker'],'|',s['title'],'|',s.get('tags'))
c=collections.Counter();cur='';now=time.time();iso=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(now-30*86400));first=None;n=0
for _ in range(60):
    j=g(f'milestones?limit=500&type=esports_match&minimum_start_date={iso}{cur}')
    if not j:break
    for m in j['milestones']:
        n+=1;d=m['details'];c[(m.get('category'),(m.get('primary_event_tickers') or m.get('related_event_tickers') or ['?'])[0].split('-')[0],d.get('tournament_name'))]+=1
        first=min(first or m['start_date'],m['start_date'])
    if not j.get('cursor'):break
    cur='&cursor='+j['cursor']
print(n,first)
for k,v in c.most_common(150):print(v,k)
