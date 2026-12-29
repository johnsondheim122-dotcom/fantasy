import urllib.request as u,csv,io,json,collections
def t(x):
    try:
        r=u.urlopen(u.Request(x,headers={'User-Agent':'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/140 Safari/537.36'}),timeout=30);return r.status,r.read().decode('utf8','ignore')
    except Exception as e:return str(e),''
for w in('atp','wta'):
    for f in(f'{w}_rankings_current.csv',):
        s,b=t(f'https://raw.githubusercontent.com/JeffSackmann/tennis_{w}/master/{f}');L=b.split('\n');d=[x.split(',')[0] for x in L if x[:2]=='20'];print('@@',w,s,len(L),min(d,default=''),max(d,default=''),L[:3])
for e in('atp','wta'):
    for q in('?limit=2000','?limit=500&page=2',''):
        s,b=t(f'https://site.api.espn.com/apis/site/v2/sports/tennis/{e}/rankings{q}')
        try:j=json.loads(b);print('@@ espn',e,q,[(x.get('name'),len(x.get('ranks') or [])) for x in j['rankings']])
        except Exception as x:print('@@ espn',e,q,s,x)
    s,b=t(f'https://sports.core.api.espn.com/v2/sports/tennis/leagues/{e}/rankings?lang=en&region=us');print('@@ core',e,s,b[:300].replace('\n',' '))
    s,b=t(f'https://sports.core.api.espn.com/v2/sports/tennis/leagues/{e}/rankings/1?limit=1000');print('@@ core1',e,s,len(b),b[:200].replace('\n',' '))
