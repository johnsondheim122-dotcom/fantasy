import json,urllib.request as u
A='https://site.api.espn.com/apis/site/v2/sports/'
def g(x,t=0):
    r=u.urlopen(u.Request(x,headers={'User-Agent':'curl/8.5.0'}),timeout=20);b=r.read();return b.decode('utf8','ignore') if t else json.loads(b)
def sh(n,x,c=900): print('@@',n,json.dumps(x)[:c])
for lg,d in(('basketball/nba','20261228'),('basketball/mens-college-basketball','20261228'),('hockey/nhl','20261228'),('football/college-football','20261228'),('football/nfl','')):
    try:
        e=g(A+lg+'/scoreboard'+(f'?dates={d}' if d else ''))['events']
        if lg=='football/nfl' : e=[x for x in e if x['status']['type']['state']!='pre'] or g(A+lg+'/scoreboard?dates=20261227')['events']
        if not e: print('@@',lg,'no events');continue
        e=e[0];s=g(A+lg+'/summary?event='+e['id']);print('@@',lg,e['id'],e['status']['type']['state'],list(s))
        v=s.get('videos') or [];sh('videos %d'%len(v),{k:v[0].get(k) for k in('id','headline','links','duration','geoRestrictions','timeRestrictions')} if v else 0,1800)
        p=s.get('plays') or [];sh('plays %d'%len(p),[x for x in p if x.get('coordinate')][-2:] or p[-2:],1800)
        D=s.get('drives') or {};sh('drives',{'cur':(D.get('current') or {}).get('plays',[])[-1:],'n':len(D.get('previous') or []),'last':(D.get('previous') or [{}])[-1].get('plays',[])[-1:]},1800)
        sh('situation',s.get('situation'))
    except Exception as x: print('@@',lg,'ERR',x)
