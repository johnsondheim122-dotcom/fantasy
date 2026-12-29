import json,time,urllib.request,collections,datetime as dt,re
from concurrent.futures import ThreadPoolExecutor
K='https://api.elections.kalshi.com/trade-api/v2/'
def get(u):
    for i in range(4):
        try:return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=25))
        except urllib.error.HTTPError as e:
            if e.code!=429:return {'err':e.code}
            time.sleep(1+i)
        except Exception as e:return {'err':str(e)}
    return {'err':429}
S=[s['ticker'] for s in get(K+'series?category=Sports')['series']]
S=[s for s in S if re.match('KX(NFL|NBA|NHL|NCAAF|NCAAMB)',s) and not re.search('DRAFT|WINS|EXACT|AWARD|QUAL|COACH|CHAMP|CONF|NEXT|MVP|CAREER|SEASON|SERIES|FINAL|PLAYOFF|REG$|TOP$|LEADER|RECORD|STREAK|DELAY|COMPETE|EXPAN|ALLSTAR|PROT$|CUP|TEAM$|RETIRE|TRADE|ANYGOAL-',s)]
print(len(S),'series to look at');t0=time.time();hit={}
def one(s):
    j=get(K+f'markets?series_ticker={s}&status=open&limit=1000');return s,[m for m in j.get('markets') or [] if '26DEC28' in m['event_ticker']],j.get('err')
with ThreadPoolExecutor(5) as p:
    for s,M,e in p.map(one,S):
        if e:print('err',s,e)
        if M:hit[s]=M
print(round(time.time()-t0),'s')
for s,M in hit.items():
    m=M[len(M)//2];print(f"{s} {len(M)} ev {len({x['event_ticker'] for x in M})} | {m['ticker']} | {m['title'][:70]} | {m['yes_sub_title'][:40]} | {m.get('floor_strike')} {m['yes_bid_dollars']}/{m['yes_ask_dollars']}")
print('#names')
for s in hit:
    if s.endswith('GAME'):print(s,'; '.join(f"{m['ticker'].split('-',1)[1]}={m['yes_sub_title']}" for m in hit[s])[:2500])
for p in('basketball/nba','football/nfl','hockey/nhl','football/college-football','basketball/mens-college-basketball'):
    j=get(f'https://site.api.espn.com/apis/site/v2/sports/{p}/scoreboard?dates=20261228');print('espn',p,'; '.join(e['id']+' '+' @ '.join(f"{c['team']['abbreviation']}={c['team'].get('location')}|{c['team'].get('shortDisplayName')}" for c in sorted(e['competitions'][0]['competitors'],key=lambda c:c['homeAway'])) for e in j.get('events',[]))[:2500])
