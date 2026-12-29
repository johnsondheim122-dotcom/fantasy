import esform,json,collections,statistics as S,re
H=esform.main();json.dump(H,open('h.json','w'));print('size',len(json.dumps(H)));print(collections.Counter((v[1],v[2]) for v in H.values()).most_common(40))
R=lambda L:(round(S.mean(L),2),round(S.pstdev(L),2),len(L))
for k in('2k','mad','fc'):
    G=[v for v in H.values() if v[1]==k and v[7]];n=4 if k!='fc' else 2;G=[g for g in G if len(g[7])>=n]
    pt=collections.defaultdict(list)
    for g in G:
        for p in(g[3],g[4]):pt[p].append(g[5]+g[6])
    mu=S.mean(g[5]+g[6] for g in G);e=lambda p:(sum(pt[p])-mu*len(pt[p]))/(len(pt[p])+15);m=lambda g:mu+e(g[3])+e(g[4])
    print(k,'total',R([g[5]+g[6]-m(g) for g in G]),'margin',R([g[5]-g[6] for g in G]))
    for i in range(n):print('  period',i+1,'share',round(S.mean((g[7][i][0]+g[7][i][1])/max(1,m(g)) for g in G),3),'tot resid',R([sum(g[7][i])-m(g)*S.mean(sum(x[7][i]) for x in G)/mu for g in G]),'margin',R([g[7][i][0]-g[7][i][1] for g in G]))
    if n==4:print('  half resid',R([sum(g[7][0])+sum(g[7][1])-m(g)*S.mean(sum(x[7][0])+sum(x[7][1]) for x in G)/mu for g in G]),'hm',R([sum(x[0]-x[1] for x in g[7][:2]) for g in G]))
    print('  team',R([g[5]-m(g)/2 for g in G]+[g[6]-m(g)/2 for g in G]));print(' ex',G[0])
j=esform.get('https://api.github.com/repos/ValveSoftware/counter-strike_regional_standings/contents/live/2026');print([x['name'] for x in j][-8:] if j else j)
if j:
    f=[x for x in j if 'global' in x['name']];t=esform.get(f[-1]['download_url'],raw=True) if f else '';print(t[:1200])
t=esform.get('https://api.opendota.com/api/teams');print(t[:3] if t else t)
print([ (v[1],v[3],v[4]) for v in H.values() if v[1] in('cs2','dota')][-20:])
