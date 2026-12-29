import json,urllib.request as u,collections
A='https://site.api.espn.com/apis/site/v2/sports/'
def g(x):
    r=u.urlopen(u.Request(x,headers={'User-Agent':'curl/8.5.0'}),timeout=20);return json.loads(r.read())
def sm(p): 
    q={k:p.get(k) for k in('text','shootingPlay','scoringPlay','scoreValue','pointsAttempted','coordinate','type','wallclock','awayScore','homeScore','shortDescription','statYardage','start','end')};q['team']=(p.get('team') or {}).get('id');q['pt']=[(a.get('athlete') or {}).get('id') for a in p.get('participants') or []];return q
for lg,i in(('basketball/nba','401910207'),('basketball/mens-college-basketball','401921814'),('hockey/nhl','401893012')):
    s=g(A+lg+'/summary?event='+i);c=s['header']['competitions'][0]['competitors'];print('@@',lg,[(x['homeAway'],x['id']) for x in c])
    S=[p for p in s['plays'] if p.get('shootingPlay')]
    for k in {(p['period']['number'],(p.get('team') or {}).get('id')) for p in S}:
        X=[p['coordinate'] for p in S if p.get('coordinate') and (p['period']['number'],(p.get('team') or {}).get('id'))==k and abs(p['coordinate']['x'])<999]
        if X: print('@@ per,team',k,len(X),'x',min(a['x'] for a in X),max(a['x'] for a in X),sum(a['x'] for a in X)//len(X),'y',min(a['y'] for a in X),max(a['y'] for a in X))
    for p in s['plays'][60:66]+[p for p in S if p.get('scoringPlay')][:3]: print('@@ P',json.dumps(sm(p))[:700])
s=g(A+'football/college-football/summary?event=401915453');d=s['drives']['previous'][3];print('@@ DR',json.dumps({k:v for k,v in d.items() if k!='plays'})[:900])
for p in d['plays'][:3]: print('@@ P',json.dumps(sm(p))[:700])
print('@@ comp',[(x['homeAway'],x['id']) for x in s['header']['competitions'][0]['competitors']])
for x in('https://www.espn.com/core/video/iframe?id=50905372&endcard=false','https://www.espn.com/core/video/iframe/_/id/50905372/endcard/false'):
    try: r=u.urlopen(u.Request(x,headers={'User-Agent':'curl/8.5.0'}),timeout=20);print('@@ IF',r.status,{k:v[:300] for k,v in r.headers.items() if k.lower() in('x-frame-options','content-security-policy','content-type')},len(r.read()))
    except Exception as e: print('@@ IF',e)
