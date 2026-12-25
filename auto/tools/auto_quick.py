import json, os, sys, time
B = '/tmp/pull/'
C = B + 'closing/'
sys.path.insert(0, B + 'tools')
import auto_inj

def main():
    F, P = (json.load(open(B + 'feed.json')), json.load(open(C + 'blend_wk.json'))['players'])
    wk, now, new = (F['wk'], int(time.time()), [])
    books = {n: 3 for n, v in P.items() if (v.get('src') or {}).get('market') is not None}
    j = auto_inj.read({n: (v['pos'], v['team']) for n, v in P.items() if v['pos'] != 'DEF'}, wk, books, keep=C + f'inj_rows_wk{wk}.json', quick=C + 'sleeper_men.json')
    if j['src']:
        for k, v in (('inj', j['p']), ('hurt', j.get('hurt') or {})):
            old = F.get(k) or {}
            moved = [n for n in {*old, *v} if (old.get(n) or [None])[:3:2] != (v.get(n) or [None])[:3:2]]
            if moved:
                F[k] = v
                new.append(f'{k} {len(moved)}')
        F['iat'] = now
        F['src'].update({'Injuries ' + k: [now, f'{v} rows'] for k, v in j['src'].items()})
    live = sum((bool(k) and k < now < k + 4.6 * 3600 and (not over) for over, k in auto_inj.schedule(wk)[0].values())) // 2
    print(f'on: {live}')
    if live:
        try:
            import auto_graph
            keep = C + 'graph.json'
            was = json.load(open(keep))['g'] if os.path.exists(keep) else None
            said = auto_graph.run(C)
            if os.path.exists(keep):
                G = json.load(open(keep))
                if G['g'] != was:
                    open(B + 'graph.json', 'w').write(open(keep).read())
                    F['gat'] = G['at']
                    new.append('graph ' + said[-40:])
        except Exception as e:
            print('FAILED graph', type(e).__name__, str(e)[:200])
    json.dump(F, open(B + 'feed.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print('new: ' + ', '.join(new) if new else 'nothing new')
if __name__ == '__main__':
    main()
