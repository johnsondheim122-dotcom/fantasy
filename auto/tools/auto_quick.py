import json, os, sys, time
B = '/tmp/pull/'
C = B + 'closing/'
sys.path.insert(0, B + 'tools')
import auto_inj, inj_role

def main():
    F, R = (json.load(open(B + 'feed.json')), json.load(open(C + 'blend_wk.json')))
    P = R['players']
    wk, now, new = (F['wk'], int(time.time()), [])
    books = {n: 3 for n, v in P.items() if (v.get('src') or {}).get('market') is not None}
    j = auto_inj.read({**{n: (v['pos'], v['team']) for n, v in P.items() if v['pos'] != 'DEF'}, **R.get('men', {})}, wk, books, keep=C + f'inj_rows_wk{wk}.json', quick=C + 'sleeper_men.json')
    if j['src']:
        for k, v in (('inj', j['p']), ('hurt', j.get('hurt') or {})):
            old = F.get(k) or {}
            moved = [n for n in {*old, *v} if (old.get(n) or [None])[:3:2] != (v.get(n) or [None])[:3:2]]
            if moved:
                F[k] = v
                new.append(f'{k} {len(moved)}')
        kick = auto_inj.schedule(wk)[0]
        old, ro = (F.get('ro') or {}, inj_role.cuts(P, j.get('role') or {}, F.get('ro'), {t for t, (over, k) in kick.items() if over or (k and k < now)}))
        for n in {*old, *ro}:
            d = old.get(n, [0])[0] - ro.get(n, [0])[0]
            if n in F['p'] and abs(d) >= 0.01:
                F['p'][n][0] = round(max(0, F['p'][n][0] + d), 2)
        if old != ro:
            F['ro'] = ro
            new.append(f'snaps {sum((old.get(n) != ro.get(n) for n in {*old, *ro}))}')
        F['iat'] = now
        F['src'].update({'Injuries ' + k: [now, f'{v} rows'] for k, v in j['src'].items()})
    live = sum((bool(k) and k < now < k + 4.6 * 3600 and (not over) for over, k in auto_inj.schedule(wk)[0].values())) // 2
    print(f'on: {live}')
    try:
        import auto_props
        q = auto_props.run(wk) if live else None
    except Exception as e:
        q = None
        print('FAILED live props', type(e).__name__, str(e)[:200])
    try:
        import auto_lines
        l = auto_lines.run(wk) if live else None
        if l and (not F.get('imp')):
            F['imp'] = auto_lines.implied(wk)
    except Exception as e:
        l = None
        print('FAILED live lines', type(e).__name__, str(e)[:200])
    if l:
        F['lg'] = l
        F['src']['Live game lines'] = [l['at'], ', '.join((f'{g}: Polymarket {a}, Kalshi {b}, books {c}' for g, (a, b, c) in l['n'].items()))]
        new.append(f"live lines {len(l['n'])}")
    elif now - (F.get('lg') or {'at': now})['at'] > 300:
        F.pop('lg')
    if q:
        F['lp'] = q
        F['src']['Live player props'] = [q['at'], f"{len(q['p'])} players"]
        new.append(f"live props {len(q['p'])}")
        f = C + 'lp_log.json'
        z = json.load(open(f)) if os.path.exists(f) else {}
        z = z if z.get('wk') == wk else {'wk': wk, 'log': []}
        if not z['log'] or q['at'] - z['log'][-1][0] >= 170:
            z['log'].append([q['at'], q['g'], {n: v for n, v in q['p'].items() if n in P}, (l or {}).get('t') or {}])
            json.dump(z, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))
    elif now - (F.get('lp') or {'at': now})['at'] > 300:
        F.pop('lp')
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
