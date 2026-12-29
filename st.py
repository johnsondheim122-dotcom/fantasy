import urllib.request as u,re,json
UA={'User-Agent':'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 Version/18.5 Mobile/15E148 Safari/604.1'}
def t(x):
    try:
        r=u.urlopen(u.Request(x,headers=UA),timeout=25);return r.status,dict((k.lower(),v) for k,v in r.headers.items()),r.read().decode('utf8','ignore')
    except Exception as e:return str(e),dict((k.lower(),v) for k,v in getattr(e,'headers',{}).items()) if getattr(e,'headers',None) else {},''
for x in ('https://www.world.tennis/en/world-tennis-tour-live/','https://www.itftennis.com/en/world-tennis-tour-live/','https://www.atptour.com/en/atp-challenger-tour/challenger-tv','https://www.tennistv.com/','https://www.wtatennis.com/','https://video.worldtennistourjuniors.com/en'):
    s,h,b=t(x);c=h.get('content-security-policy','');print('@@ FRAME',x,s,'xfo=',h.get('x-frame-options'),'fa=',re.findall(r'frame-ancestors[^;]*',c)[:1])
CH={'World Tennis':'UCsyvlpbK0BTEc3jec6nhPyQ'}
for n in ('atpchallengertennis','WTA','tennistv','TennisAustralia','australianopen'):
    s,h,b=t(f'https://www.youtube.com/@{n}');m=re.search(r'channel_id=(UC[\w-]{22})',b) or re.search(r'"externalId":"(UC[\w-]{22})"',b);CH[n]=m[1] if m else None;print('@@ id',n,s,CH[n])
for n,c in CH.items():
    if not c:continue
    s,h,b=t('https://www.youtube.com/feeds/videos.xml?channel_id='+c);print('@@ RSS',n,s,re.findall(r'<title>([^<]*)</title>',b)[1:8],re.findall(r'<published>([^<]*)',b)[1:3])
