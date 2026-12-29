import json,urllib.request as u
def g(x):return json.loads(u.urlopen(u.Request(x,headers={'User-Agent':'Mozilla/5.0'}),timeout=25).read())
for p,l in(('basketball/nba','nba'),('football/nfl','nfl'),('hockey/nhl','nhl')):
    import datetime as D
    for back in range(1,6):
        d=(D.datetime.utcnow()-D.timedelta(days=back)).strftime('%Y%m%d');E=[e for e in g(f'https://site.api.espn.com/apis/site/v2/sports/{p}/scoreboard?dates={d}').get('events',[]) if e['status']['type']['completed']]
        if E:break
    if not E:print('@@',l,'none');continue
    s=g(f'https://site.api.espn.com/apis/site/v2/sports/{p}/summary?event={E[0]["id"]}')
    print('@@',l,'T',json.dumps([(x['name'],x.get('displayValue'),x.get('label')) for x in s['boxscore']['teams'][0]['statistics']]))
    for t in s['boxscore']['players'][:1]:
        for q in t['statistics'][:3]:print('@@',l,'P',q.get('name'),q.get('labels'),q['athletes'][0]['stats'] if q['athletes'] else None,{k:v for k,v in q['athletes'][0].items() if k!='athlete' and k!='stats'} if q['athletes'] else None)
    pl=s.get('plays') or [];print('@@',l,'PLAY',json.dumps(pl[-3] if pl else (s.get('drives',{}).get('previous') or [{}])[-1].get('plays',[{}])[-1])[:700]);print('@@',l,'sit',json.dumps(E[0]['competitions'][0].get('situation'))[:300], list(s.get('drives',{}).keys()), json.dumps({k:v for k,v in ((s.get('drives',{}).get('previous') or [{}])[-1]).items() if k!='plays'})[:400])
