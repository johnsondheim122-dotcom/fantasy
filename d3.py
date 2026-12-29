import sys;sys.argv=['x'];src=open('funny-money/form.py').read()
g={};exec(src,g)
EL,GE,NAME,POS,LV=g['EL'],g['GE'],g['NAME'],g['POS'],g['LV']
for k in 'mw':
    L=sorted((p for p in POS if GE[p]==k),key=lambda p:POS[p][0]);print('@@',k,len(L),[(NAME[p],round(EL[p])) for p in L[:25]],[(NAME[p],round(EL[p])) for p in L[300:304]])
import collections;print('@@ tn',collections.Counter((m['details'].get('tournament_name') or '')[:14]+'|'+g['tour'](m) for m in g['S1']).most_common(45))
print('@@ mil',__import__('json').dumps(g['S1'][-1])[:900])
print('@@ ex',__import__('json').dumps(list(g['out'].items())[:1]))
