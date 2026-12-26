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
    for r in _get(LEAGUE + f'matchups/{wk}?t={time.time():.0f}'):
        men = []
        for i in r.get('starters') or []:
            x = pl.get(i, {})
            n = x.get('full_name') or f"{x.get('first_name', '')} {x.get('last_name', '')}".strip()
            if n in P:
                men.append((n, P[n]['pos'], P[n]['team']))
        m.setdefault(r.get('matchup_id'), []).append(men)
    return [{'a': v[0], 'b': v[1]} for k, v in sorted(m.items(), key=lambda x: x[0] or 99) if k and len(v) == 2]

def titles(wk):
    D = _get(f'https://raw.githubusercontent.com/johnsondheim122-dotcom/fantasy/main/lines.json?t={int(time.time())}')
    R = [r for r in D['futures']['rows'] if r[2] is not None]
    ip = lambda o: 100 / (o + 100) if o > 0 else -o / (100 - o)
    tot, win, foe = (sum((ip(r[2]) for r in R)), {}, {})
    for g in D.get(f'fantasy{wk}') or []:
        a, b = (t['n'] for t in g['teams'])
        if a in {r[0] for r in R} and g['propsKey'] != 'tbf':
            p = g['wp'][-1][1]
            win[a], win[b], foe[a], foe[b] = (p, 1 - p, b, a)
    h = {}
    for x in (D.get('lookahead') or {}).get('games', []):
        h[x['a'], x['b']], h[x['b'], x['a']] = (x['pa'], 1 - x['pa'])
    if len(win) != 4 or len(R) != 4:
        return []
    return [{'what': f'title row {i + 1}', 'said': ip(r[2]) / tot, 'paths': [(win[r[0]] * win[q], h.get((r[0], q), 0.5)) for q in win if q not in (r[0], foe[r[0]])]} for i, r in enumerate(R)]

def desks(wk, r):
    P, out = (r['players'], {'inj': {}, 'role': {}, 'adj': {}, 'src': {}, 'flags': []})
    try:
        import auto_inj, chrome_pull as cp
        books = {n: 3 for n, v in P.items() if (v.get('src') or {}).get('market') is not None}
        j = auto_inj.read({n: (v['pos'], v['team']) for n, v in P.items() if v['pos'] != 'DEF'}, wk, books, keep=cp.C + f'inj_rows_wk{wk}.json')
        out['inj'], out['hurt'], out['role'] = (j['p'], j.get('hurt') or {}, j.get('role') or {})
        for k, v in j['src'].items():
            out['src']['Injuries ' + k] = f'{v} rows'
    except Exception as e:
        print('FAILED injuries', type(e).__name__, str(e)[:100])
    try:
        import auto_pricers
        try:
            fut = titles(wk)
        except Exception as e:
            fut = []
            print('FAILED title prices', type(e).__name__, str(e)[:100])
        z = auto_pricers.price(P, r['implied'], r['opp'], matchups(wk, P), futures=fut)
        out['adj'], out['flags'] = ({n: round(v, 2) for n, v in z['adj'].items()}, z['flags'])
        for s in z['seats']:
            out['src']['Pricer ' + str(s[0])] = f'{s[1]}, {s[2]} changes'
    except Exception as e:
        print('FAILED pricers', type(e).__name__, str(e)[:100])
    return out
