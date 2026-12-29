import json,urllib.request as u,time,re,threading,datetime as dt
from concurrent.futures import ThreadPoolExecutor
K='https://api.elections.kalshi.com/trade-api/v2/';lk=threading.Lock();nx=[0]
def g(x,h={}):
    for i in range(5):
        with lk:
            w=nx[0]-time.time();nx[0]=max(nx[0],time.time())+.11
        if w>0:time.sleep(w)
        try:return json.loads(u.urlopen(u.Request(x,headers={'User-Agent':'Mozilla/5.0',**h}),timeout=30).read())
        except Exception as e:time.sleep(1.2*(i+1))
    return {}
iso=lambda h:time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(time.time()+h*3600))
M=[];c=''
for _ in range(14):
    j=g(K+f'milestones?limit=500&type=esports_match&minimum_start_date={iso(-150)}{c}');M+=j.get('milestones') or []
    if not j.get('cursor'):break
    c='&cursor='+j['cursor']
now=time.time();ts=lambda m:dt.datetime.fromisoformat(m['start_date'].replace('Z','+00:00')).timestamp()
KD={'KXEBASKETBALLGAME':'2k','KXEFOOTBALLGAME':'mad','KXESOCCERGAME':'fc'}
L={}
for m in M:
    e=m['details'].get('main_game_event_ticker') or '';k=KD.get(e.split('-')[0])
    if k and ts(m)<now-3600:L[m['id']]=(k,m,e)
ids=list(L);D={}
def ld(c):
    for x in g(K+'live_data/batch?'+'&'.join('milestone_ids='+i for i in c)).get('live_datas') or []:D[x['milestone_id']]=x['details']
P=ThreadPoolExecutor(8);list(P.map(ld,[ids[i:i+60] for i in range(0,len(ids),60)]))
import random
random.seed(1);pick=[]
for k,n in(('2k',420),('mad',300),('fc',420)):
    z=[i for i in ids if L[i][0]==k and (D.get(i) or {}).get('status') in('closed','complete')];random.shuffle(z);pick+=z[:n];print('@@ have',k,len(z))
MK={}
for s in KD:
    c=''
    for _ in range(12):
        j=g(K+f'markets?series_ticker={s}&status=settled&limit=1000{c}')
        for m in j.get('markets') or []:MK.setdefault(m['event_ticker'],{})[(m.get('custom_strike') or {}).get('esports_competitor')]=m['ticker']
        if not j.get('cursor'):break
        c='&cursor='+j['cursor']
def one(i):
    k,m,e=L[i];d=D[i];t=(MK.get(e) or {}).get(m['details']['home_competitor_id']);ta=(MK.get(e) or {}).get(m['details']['away_competitor_id'])
    if not t:return None
    def px(t):
        s0=int(ts(m));j=g(K+f'series/{e.split("-")[0]}/markets/{t}/candlesticks?start_ts={s0-1500}&end_ts={s0+3000}&period_interval=1');o=[]
        for c in j.get('candlesticks') or []:
            try:b,a=float(c['yes_bid']['close_dollars']),float(c['yes_ask']['close_dollars'])
            except Exception:continue
            if a-b<=.2 and a>0:o.append([round((c['end_period_ts']-s0)/60,1),round((a+b)/2,3)])
        return o
    A=d.get('away_periods') or {};H=d.get('home_periods') or {};n=len(H)
    return [k,m['details'].get('home_team_name'),m['details'].get('away_team_name'),int(d.get('home_score') or 0),int(d.get('away_score') or 0),[[H.get(f'period_{q}',0),A.get(f'period_{q}',0)] for q in range(1,n+1)],px(t),px(ta) if k=='fc' else [],int(ts(m))]
R=[x for x in P.map(one,pick) if x]
Z=[[L[i][0],L[i][1]['details'].get('home_team_name'),L[i][1]['details'].get('away_team_name'),int(D[i].get('home_score') or 0),int(D[i].get('away_score') or 0),int(ts(L[i][1]))] for i in ids if (D.get(i) or {}).get('status') in('closed','complete')]
import gzip,base64
b=base64.b64encode(gzip.compress(json.dumps({'R':R,'Z':Z},separators=(',',':')).encode())).decode()
print('@@ n',len(R),len(Z),len(b))
for i in range(0,len(b),4000):print('@@B',b[i:i+4000])
for q in('ebasketball','nba 2k','valhalla league','esoccer'):
    j=g('https://gamma-api.polymarket.com/public-search?limit_per_type=5&q='+q.replace(' ','%20'));print('@@ PM',q,[e.get('title') for e in (j.get('events') or [])][:5])
