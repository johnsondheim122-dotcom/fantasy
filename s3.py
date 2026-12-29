import json,urllib.request as u,time,datetime as dt,collections
exec(open('fm.py').read().split("now=dt")[0]);now=dt.datetime.now(dt.timezone.utc);iso=lambda h:(now+dt.timedelta(hours=h)).strftime('%Y-%m-%dT%H:%M:%SZ')
C=collections.Counter();ex={}
for ty in('singles','doubles'):
    M={m['id']:m for m in g(f'milestones?limit=500&type=tennis_tournament_{ty}&minimum_start_date={iso(-24*20)}').get('milestones') or []}
    I=list(M)
    for k in range(0,len(I),60):
        for x in g('live_data/batch?'+'&'.join('milestone_ids='+i for i in I[k:k+60])).get('live_datas') or []:
            d=x['details'];A,H=d.get('competitor1_round_scores') or [],d.get('competitor2_round_scores') or [];m=M[x['milestone_id']]['details']
            if len(A)==3 and d.get('winner'):
                a,b=A[2]['score'],H[2]['score'];K='mtb' if max(a,b)>=10 else 'one' if {a,b}=={0,1} else 'full' if max(a,b)in(6,7) else 'other'
                q='Qual' if 'ual' in (m.get('round') or '') else 'Main';C[(ty,m['tour'],q,d.get('last_set_scoring_type'),d.get('last_set_tiebreak_points_to_win'),K)]+=1;ex.setdefault(K,(m['round'],[(p['score'],r['score'],p.get('tiebreak_score'),r.get('tiebreak_score')) for p,r in zip(A,H)],m['tour'],ty))
for k,v in sorted(C.items(),key=str):print('@@',k,v)
print('@@ ex',ex)
