import json, os, time, urllib.request
LEAGUE = 'https://api.sleeper.app/v1/league/1388202906267680768/'
FIX = {'LA': 'LAR', 'JAC': 'JAX', 'WSH': 'WAS'}
_get = lambda u: json.load(urllib.request.urlopen(u, timeout=40))

def vsin(wk, folder, sched):
    import auto_vsin
    now = time.time()
    rows, found = auto_vsin.read(wk, {(a, h): k.timestamp() for a, h, k in sched if k.timestamp() > now})
    if rows:
        json.dump({'pulled': time.strftime('%Y-%m-%dT%H:%M'), 'rows': rows}, open(folder + f'vsin_wk{wk}.json', 'w'), ensure_ascii=False)
    return f'{len(rows)} bets and numbers from {len(found)} articles'

def matchups(wk, P):
    pl, m = (_get('https://api.sleeper.app/v1/players/nfl'), {})
    for r in _get(LEAGUE + f'matchups/{wk}'):
        men = []
        for i in r.get('starters') or []:
            x = pl.get(i, {})
            n = x.get('full_name') or f"{x.get('first_name', '')} {x.get('last_name', '')}".strip()
            if n in P:
                men.append((n, P[n]['pos'], P[n]['team']))
        m.setdefault(r.get('matchup_id'), []).append(men)
    return [{'a': v[0], 'b': v[1]} for k, v in sorted(m.items(), key=lambda x: x[0] or 99) if k and len(v) == 2]

def desks(wk, r):
    P, out = (r['players'], {'inj': {}, 'adj': {}, 'src': {}, 'flags': []})
    try:
        import auto_inj
        books = {n: 3 for n, v in P.items() if (v.get('src') or {}).get('market') is not None}
        j = auto_inj.read({n: (v['pos'], v['team']) for n, v in P.items() if v['pos'] != 'DEF'}, wk, books)
        out['inj'] = j['p']
        for k, v in j['src'].items():
            out['src']['Injuries ' + k] = f'{v} rows'
    except Exception as e:
        print('FAILED injuries', type(e).__name__, str(e)[:100])
    try:
        import auto_pricers
        z = auto_pricers.price(P, r['implied'], r['opp'], matchups(wk, P))
        out['adj'], out['flags'] = ({n: round(v, 2) for n, v in z['adj'].items()}, z['flags'])
        for s in z['seats']:
            out['src']['Pricer ' + str(s[0])] = f'{s[1]}, {s[2]} changes'
    except Exception as e:
        print('FAILED pricers', type(e).__name__, str(e)[:100])
    return out
