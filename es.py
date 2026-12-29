import json,urllib.request as u,collections,time
K='https://api.elections.kalshi.com/trade-api/v2/'
def g(x):
    for i in range(4):
        try:return json.loads(u.urlopen(u.Request(x,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read())
        except Exception as e:err=e;time.sleep(1.5*(i+1))
    print('@@ERR',x[:120],err);return {}
S=g(K+'series?category=Sports').get('series') or [];print('@@ sports series',len(S))
import re
E=[s for s in S if re.search(r'esport|counter|cs2|csgo|league of legends|\blol\b|valorant|dota|rocket league|overwatch|call of duty|\bcod\b|2k|madden|ebasket|esoccer|efoot|cyber|fifa e|ea sports|h2h|rainbow|starcraft|mobile legends|honor of',' '.join([s.get('title',''),s.get('ticker',''),*(s.get('tags') or [])]),re.I)]
print('@@ matched',len(E));
for s in E:print('@@ S',s['ticker'],'|',s['title'],'|',s.get('tags'))
T=collections.Counter(t for s in S for t in (s.get('tags') or []));print('@@ TAGS',T.most_common(60))
for s in E:
    j=g(K+f'events?series_ticker={s["ticker"]}&status=open&with_nested_markets=true&limit=100');L=j.get('events') or []
    if L:
        e=L[0];m=(e.get('markets') or [{}])[0];print('@@ O',s['ticker'],len(L),e['title'],'|',e.get('sub_title'),'|',{k:m.get(k) for k in('ticker','yes_sub_title','yes_bid_dollars','yes_ask_dollars','volume_24h_fp','expected_expiration_time','occurrence_datetime','open_time')},len(e.get('markets') or []))
for t in ('esports_match','cs2_match','league_of_legends_match','ebasketball','esports','lol_match','valorant_match','dota2_match'):
    j=g(K+f'milestones?limit=3&type={t}');print('@@ M',t,json.dumps(j)[:500])
j=g(K+'milestones?limit=500&minimum_start_date='+time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(time.time()-6*3600)));print('@@ MT',collections.Counter(m.get('type') for m in j.get('milestones') or []))
