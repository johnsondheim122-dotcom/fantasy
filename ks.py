import esform as e,json,collections,time
iso=lambda h:time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(time.time()-h*3600))
cur='';P=[];c=collections.Counter()
for _ in range(60):
    j=e.get(f"{e.K}milestones?limit=500&type=esports_match&minimum_start_date={iso(720)}{cur}")
    if not j:break
    for m in j['milestones']:
        k=e.kind(m);c[(k,(m.get('primary_event_tickers') or ['-'])[0].split('-')[0])]+=1
        if k and k not in e.SIM:P.append(m)
    if not j.get('cursor'):break
    cur='&cursor='+j['cursor']
print(c);print(len(P))
D={}
for i in range(0,len(P),60):
    j=e.get(e.K+'live_data/batch?'+'&'.join('milestone_ids='+m['id'] for m in P[i:i+60]))
    for x in (j or {}).get('live_datas') or []:D[x['milestone_id']]=x.get('details') or {}
print(len(D),collections.Counter((e.kind(m),str(D.get(m['id'],{}).get('status')),bool(D.get(m['id'],{}).get('away_score')) or bool(D.get(m['id'],{}).get('home_score'))) for m in P).most_common(40))
for k in('cs2','dota','val','lol','rl'):
    for m in P:
        if e.kind(m)==k and m['id'] in D and m['start_date']<iso(20):print(k,json.dumps(m)[:900]);print('   ',json.dumps(D[m['id']])[:900]);break
import urllib.request
for u in('https://api.opendota.com/api/teams','https://api.opendota.com/api/teams?page=0'):
    try:print(u,len(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'x'}),timeout=30).read()))
    except Exception as x:print(u,x)
