import json,urllib.request as u,time
K='https://api.elections.kalshi.com/trade-api/v2/'
def g(x):
    for i in range(4):
        try:return json.loads(u.urlopen(u.Request(x,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read())
        except Exception as e:err=e;time.sleep(1.5*(i+1))
    print('@@ERR',x[:120],err);return {}
iso=lambda h:time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(time.time()+h*3600))
M=[];c=''
for _ in range(8):
    j=g(K+f'milestones?limit=500&type=esports_match&minimum_start_date={iso(-30)}{c}');M+=j.get('milestones') or []
    if not j.get('cursor'):break
    c='&cursor='+j['cursor']
sr=lambda m:((m.get('primary_event_tickers') or m.get('related_event_tickers') or ['?'])[0]).split('-')[0]
S={}
for m in M:S.setdefault(sr(m),[]).append(m)
print('@@ N',len(M),{k:len(v) for k,v in S.items()})
for k,v in S.items():
    v.sort(key=lambda m:m['start_date']);m=v[-1];print('@@ A',k,v[0]['start_date'],m['start_date']);print('@@ B',json.dumps({x:m[x] for x in m if x not in('notification_message',)})[:1200])
tk=lambda s:[(m['ticker'],m.get('yes_sub_title'),m.get('floor_strike'),m.get('custom_strike'),m.get('yes_bid_dollars'),m.get('yes_ask_dollars'),m.get('title')) for m in (g(K+f'markets?series_ticker={s}&limit=8{X}').get('markets') or [])]
for s in('KXESOCCERGAME','KXCS2MAP','KXCS2SPREAD','KXCS2TOTALMAPS','KXDOTA2SPREAD','KXLOLSPREAD','KXVALORANTTOTALMAPS','KXEFOOTBALLGAME'):
    for X in('&status=open','&status=settled'):
        t=tk(s)
        if t:
            print('@@ T',s,X);[print('@@  ',x) for x in t[:4]];break
for k in('KXCS2GAME','KXDOTA2GAME','KXLOLGAME','KXVALORANTGAME'):
    now=iso(0);p=[m for m in S.get(k,[]) if m['start_date']<now][-3:]
    for m in p:
        d=g(K+'live_data/batch?milestone_ids='+m['id']).get('live_datas') or [{}]
        x=d[0].get('details') or {};x={a:b for a,b in x.items() if a not in('away_stats','home_stats')};print('@@ L',k,m.get('title'),json.dumps(x)[:1100])
st={}
ids=[m['id'] for m in M if m['start_date']<iso(0)][-240:]
for i in range(0,len(ids),60):
    for x in g(K+'live_data/batch?'+'&'.join('milestone_ids='+q for q in ids[i:i+60])).get('live_datas') or []:
        d=x['details'];q=(d.get('status'),d.get('widget_status'),d.get('is_live'));st[q]=st.get(q,0)+1
        if d.get('status') not in('closed','live','unplayed'):print('@@ ODD',json.dumps(d)[:400])
print('@@ ST',st)
