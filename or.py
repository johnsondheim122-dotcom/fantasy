import json,urllib.request as u,time
K='https://api.elections.kalshi.com/trade-api/v2/'
def g(x):
    for i in range(5):
        try:return json.loads(u.urlopen(u.Request(x,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read())
        except Exception as e:time.sleep(1.3*(i+1))
    return {}
iso=lambda h:time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(time.time()+h*3600))
M=[];c=''
for _ in range(12):
    j=g(K+f'milestones?limit=500&type=esports_match&minimum_start_date={iso(-90)}{c}');M+=j.get('milestones') or []
    if not j.get('cursor'):break
    c='&cursor='+j['cursor']
now=iso(0);S={}
for m in M:
    e=m['details'].get('main_game_event_ticker') or '';S.setdefault(e.split('-')[0],[]).append((m,e))
for s,L in S.items():
    L=[x for x in L if x[0]['start_date']<now];L.sort(key=lambda x:x[0]['start_date']);sim=s in('KXEBASKETBALLGAME','KXEFOOTBALLGAME','KXESOCCERGAME');ok=bad=0;no=0;tl={}
    for m,e in L[-(25 if sim else 45):]:
        d=m['details'];x=(g(K+'live_data/batch?milestone_ids='+m['id']).get('live_datas') or [{}])[0].get('details') or {}
        mk=(g(K+f'events/{e}?with_nested_markets=true').get('event') or {}).get('markets') or []
        nm={(q.get('custom_strike') or {}).get('esports_competitor'):(q.get('yes_sub_title'),q.get('result'),q.get('yes_bid_dollars')) for q in mk}
        H,A=nm.get(d.get('home_competitor_id')),nm.get(d.get('away_competitor_id'));t=(m.get('title') or '').split(' vs ')
        to='HA' if H and len(t)==2 and H[0].strip().lower()[:6]==t[0].strip().lower()[:6] else 'AH' if A and len(t)==2 and A[0].strip().lower()[:6]==t[0].strip().lower()[:6] else '?'
        hs,as_=x.get('home_score'),x.get('away_score');w=H and A and ('h' if H[1]=='yes' else 'a' if A[1]=='yes' else '')
        r='' if not w or hs is None or hs==as_ else 'ok' if (hs>as_)==(w=='h') else 'BAD'
        tl[(to,r)]=tl.get((to,r),0)+1
        if not sim and (r=='BAD' or to!='HA' or not w)or r=='BAD':print('@@ X',s,m.get('title'),'| H',H,'A',A,'| score h-a',hs,as_,x.get('status'),'| names',d.get('home_team_name'),d.get('away_team_name'),to,r)
    print('@@ T',s,tl)
