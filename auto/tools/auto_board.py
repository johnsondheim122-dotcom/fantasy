import datetime as dt, json, math, os, sys, time, urllib.request
from statistics import NormalDist
B = '/tmp/pull/'
C = B + 'closing/'
sys.path.insert(0, B + 'tools')
import mlpair
API = 'https://api.sleeper.app/'
LG = API + 'v1/league/1388202906267680768/'
MAIN = 'https://raw.githubusercontent.com/johnsondheim122-dotcom/fantasy/main/lines.json'
ET = dt.timezone(dt.timedelta(hours=-5))
BAD = ('Out', 'IR', 'Doubtful', 'Sus', 'PUP', 'NA', 'DNR')
FIX = {'LA': 'LAR', 'JAC': 'JAX', 'WSH': 'WAS'}
SLOT = ['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'FX', 'FX', 'K', 'DEF']
FITS = {'QB': ('QB',), 'RB': ('RB',), 'WR': ('WR',), 'TE': ('TE',), 'K': ('K',), 'DEF': ('DEF',), 'FX': ('RB', 'WR', 'TE')}
ORDER = [0, 1, 2, 3, 4, 5, 8, 9, 6, 7]
WAIVER = {'QB': 13.0, 'RB': 6.5, 'WR': 7.5, 'TE': 7.0, 'K': 7.0, 'DEF': 5.5}
MISS = 1.3
N = NormalDist()
ts = lambda s: dt.datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()
r1 = lambda v: math.floor(v * 10 + 0.5) / 10

def get(u):
    for i in range(3):
        try:
            return json.load(urllib.request.urlopen(u, timeout=60))
        except Exception:
            if i == 2:
                raise
            time.sleep(3)

def names():
    import odds_graph
    return odds_graph.NAMES

def current(live=False):
    D = get(f'{MAIN}?t={int(time.time())}')
    L = None
    try:
        b = json.load(open(B + 'bd.json'))
        if b.get('f') and (b['wk'], b['at']) > (D['curWeek'], ts(D['checked'])):
            x = json.load(open(B + b['f']))
            D, L = (x['lines'], x['live'])
    except FileNotFoundError:
        pass
    return (D, L) if live else D

def fill(slots, pool, drop=None):
    ps = [p for p in pool if p['n'] != drop and p['pr'] > 0] + ([{'n': '_' + k, 'pos': k, 'pr': v} for k, v in WAIVER.items()] if drop else [])
    ps.sort(key=lambda p: -p['pr'])
    use = {}
    for i in ORDER:
        if i in slots:
            p = next((p for p in ps if p['pos'] in FITS[SLOT[i]] and all((p is not q for q in use.values()))), None)
            if p:
                use[i] = p
    return use
val = lambda u: sum((p['pr'] for p in u.values()))

def team(men, opp):
    can = [p for p in men if p['tm'] in opp and p['tag'] not in BAD and (p['ch'] > 0)]
    best, cut = (val(fill(range(10), can)), {})
    for p in can:
        if p['ch'] < 1:
            cut[p['n']] = (1 - p['ch']) * max(0, best - val(fill(range(10), can, p['n'])))
    use = fill(range(10), [p for p in can if p['ch'] >= 0.5])
    return {'mean': best - sum(cut.values()) - MISS, 'use': use, 'cut': cut, 'sd': [(p['pos'], p['tm'], opp[p['tm']].split()[-1], p['pr']) for p in use.values()]}

def juice(p):
    q = max(p, 1 - p)
    x = min(40, round((100 * (q + 0.0238) / (1 - q - 0.0238) - 100 * (1 - q + 0.0238) / (q - 0.0238)) / 2)) if q < 0.9 else 40
    x = 0 if x <= 1 else x
    hi, lo = (-110 - x, -110 + x if x <= 10 else 90 + x)
    return (hi, lo) if p >= 0.5 else (lo, hi)

def line(A, Z):
    import blend
    a, z = (r1(A['mean']), r1(Z['mean']))
    m, t = (a - z, a + z)
    sm, st = (blend.matchup_sd(A['sd'], Z['sd'], -1), blend.matchup_sd(A['sd'], Z['sd'], 1))
    pa, L, tot, up = (N.cdf(m / sm), round(abs(m) - 0.5) + 0.5, math.floor(t) + 0.5, m >= 0)
    jf, jd = juice(1 - N.cdf((L - abs(m)) / sm))
    jo, ju = juice(1 - N.cdf((tot - t) / st))
    sp = None if L < 1.5 or abs(m) < 1 else [[f"{('-' if up else '+')}{L}", jf if up else jd], [f"{('+' if up else '-')}{L}", jd if up else jf]]
    return {'proj': (a, z), 'pa': pa, 'sp': sp, 'tot': [[f'O {tot}', jo], [f'U {tot}', ju]], 't': tot, 'ml': list(mlpair.pair(pa))}

def ahead(wk, r, desk, ro):
    pl, who = (get(API + 'v1/players/nfl'), names())
    P, T, nm, tags = (r['players'], {}, {}, {})
    mu = {m['roster_id']: m for m in get(LG + f'matchups/{wk}?t={int(time.time())}')}
    for x in get(LG + f'rosters?t={int(time.time())}'):
        men, on = ({}, [i for i in (mu.get(x['roster_id']) or {}).get('starters') or x.get('starters') or []][:10])
        for i in dict.fromkeys(on + (x.get('players') or [])):
            if i == '0':
                continue
            q = pl.get(i, {})
            n = q.get('full_name') or f"{q.get('first_name', '')} {q.get('last_name', '')}".strip() or i
            v, tag, j = (P.get(n) or {}, q.get('injury_status') or '', desk['inj'].get(n))
            ch = 0 if tag in BAD else j[0] if j else 1
            pr = v['blend'] - (v.get('cm') or 0) + desk['adj'].get(n, 0) - ro.get(n, [0])[0] if v else 0
            men[i] = {'n': n, 'pos': q.get('position'), 'tm': FIX.get(q.get('team'), q.get('team') or ''), 'tag': tag, 'pr': 0 if tag in BAD else round(max(0, pr), 2), 'ch': 1 if ch >= 0.97 else ch, 'why': j[2] if j else 'on the injury report'}
            nm[i] = n
            if tag:
                tags[n] = tag
        T[who[x['roster_id']]] = {'men': men, 'on': on, 'ir': x.get('reserve') or []}
    out = {'at': int(time.time()), 'wk': wk, 'teams': T, 'nm': nm, 't': tags, 'i': desk['inj'], 'ro': ro, 's': {n: v['raw'] for n, v in P.items()}, 'b': {n: round(v['blend'] - (v.get('cm') or 0) + desk['adj'].get(n, 0) - ro.get(n, [0])[0], 2) for n, v in P.items()}}
    json.dump(out, open(C + 'ahead.json', 'w'), ensure_ascii=False)
    return out

def week(wk):
    import implied
    S = implied.schedule(wk)
    return (S, {t: k.isoformat() for a, h, k in S for t in (a, h)}, {t: v for a, h, _ in S for t, v in ((a, '@ ' + h), (h, 'vs ' + a))})
row = lambda p, tag='': [p['n'], p['pos'], p['tm'], tag, r1(p['pr']), 0, 0]
EMPTY = ['Empty', '', '', '', 0, 0, 0]

def cover(own, men, opp):
    out, on, got = ([], {p['n'] for p in own if p}, set())
    free = lambda i: ('RB', 'WR', 'TE') if i in (6, 7) or (0 < i < 6 and any((own[k] and own[k]['pos'] in FITS[SLOT[i]] for k in (6, 7)))) else FITS[SLOT[i]]
    for i, p in enumerate(own):
        if p and p['ch'] <= 0.9:
            q = max((q for q in men if q['n'] not in on | got and q['pos'] in free(i) and (q['tm'] in opp) and (q['tag'] not in BAD) and (q['ch'] >= 0.5)), key=lambda q: q['pr'], default=None)
            if q and q['pr'] > 0:
                got.add(q['n'])
                out.append([p['n'], q['n'], r1(q['pr']), round(p['ch'] * 100)])
    return out

def look(D, A):
    L = D.get('lookahead')
    if not L or not L.get('games') or L['week'] != A['wk']:
        return None
    _, kicks, opp = week(A['wk'])
    T, Z = ({}, {})
    for n in dict.fromkeys((x for g in L['games'] for x in (g['a'], g['b']))):
        t = A['teams'][n]
        men = [p for i, p in t['men'].items() if i not in t['ir']]
        Z[n] = team(men, opp)
        use = [Z[n]['use'].get(i) for i in range(10)]
        on = {p['n'] for p in use if p}
        T[n] = {'lineup': [row(p) if p else EMPTY for p in use], 'bench': [row(p, p['tag'] if p['tag'] in BAD else '') for p in sorted(men, key=lambda p: -p['pr']) if p['n'] not in on], 'inj': [], 'cover': cover(use, men, opp)}
    G = []
    for g in L['games']:
        x = line(Z[g['a']], Z[g['b']])
        G.append({**g, 'pa': round(x['pa'], 3), 'ma': x['proj'][0], 'mb': x['proj'][1], 'sp': x['sp'] and [s[0] for s in x['sp']], 'tot': x['t'], 'ml': x['ml']})
    return {**L, 'stamp': dt.datetime.fromtimestamp(A['at'], ET).isoformat(timespec='seconds'), 'teams': T, 'kicks': kicks, 'opp': opp, 'games': G}

def record(s, won):
    seed, r = s.split(' · ')
    w, l, *t = map(int, r.split('-'))
    w, l, t = (w + (won == 1), l + (won == 0), (t[0] if t else 0) + (won is None))
    return f'{seed} · {w}-{l}' + (f'-{t}' if t else '')

def finish(g, pts, men, gr):
    a, z = g['teams']
    sa, sz = (pts[a['n']], pts[z['n']])
    for t in (a, z):
        for r in t['lineup'] + t['bench']:
            if r[0] != 'Empty':
                r[5], r[6] = (round(men[t['n']].get(r[0], r[5] or 0), 2), 2)
                del r[7:]
        t['live'] = [pts[t['n']], 10, 10]
        if not g.get('final'):
            t['s'] = record(t['s'], None if sa == sz else int((t is a) == (sa > sz)))
    if gr:
        g['wp'] = g['wp'] + [w for w in gr['wp'] if w[0] > g['wp'][-1][0]]
        g['plays'] = (g.get('plays') or []) + [{**p, 'fin': True} for p in gr['plays'] if p['g'] not in {q['g'] for q in g.get('plays') or []}]
    end = max([ts(g['wp'][-1][0])] + [time.time()])
    g['wp'] = [w for w in g['wp'] if w[3] != 2] + [[dt.datetime.fromtimestamp(end, ET).isoformat(timespec='seconds'), float(sa > sz), f"Final: {a['n']} {sa:.2f}, {z['n']} {sz:.2f}", 2, None, None, sa, sz]]
    g.update(live=True, final=True)
    g.pop('since', None)
    return g

def sealed(g, wk):
    try:
        q = json.load(open(C + 'close.json'))
        c = q['g'].get('|'.join((t['n'] for t in g['teams']))) if q['wk'] == wk else None
        if c and ts(c['at'].replace('Z', '+00:00')) > ts((g.get('close') or {}).get('at') or g['wp'][0][0]):
            g['close'] = c
    except (OSError, ValueError, KeyError):
        pass
    return g

def past(g):
    by = {t['n']: t for t in (g.get('close') or g)['teams']}
    return {'section': g['section'], 'red': bool(g.get('red')), 'closed': (g.get('close') or {}).get('at') or g['wp'][0][0], 'teams': [{'n': t['n'], 's': t['s'], 'pts': t['live'][0], **{k: by[t['n']][k] for k in ('sp', 'tot', 'ml')}, 'pj': by[t['n']]['proj']} for t in g['teams']]}

def build(D, A, M, pl, GR=None, now=None):
    now = now or dt.datetime.now(ET)
    STAMP, wk, who = (now.isoformat(timespec='seconds'), A['wk'], names())
    D = json.loads(json.dumps(D))
    old = f'fantasy{wk - 1}'
    nm = lambda i: pl.get(i, {}).get('full_name') or f"{pl.get(i, {}).get('first_name', '')} {pl.get(i, {}).get('last_name', '')}".strip()
    pts = {who[m['roster_id']]: m['points'] for m in M}
    men = {who[m['roster_id']]: {nm(i): v for i, v in (m.get('players_points') or {}).items()} for m in M}
    GR = GR if GR and GR.get('wk') == wk - 1 and (GR.get('base') == D['checked']) else None
    for g in D[old]:
        finish(g, pts, men, GR and GR['g'].get('|'.join((t['n'] for t in g['teams']))))
    if GR and GR.get('win'):
        D.setdefault('gameWin', {})[str(wk - 1)] = GR['win']
    D.setdefault('history', {})[str(wk - 1)] = [past(sealed(g, wk - 1)) for g in D[old]]
    s = {t['n']: t['s'] for g in D[old] for t in g['teams']}
    semi = [g for g in D[old] if 'Round 2' in g['section'] and (not g['red'])]
    top = [max(g['teams'], key=lambda t: t['live'][0])['n'] for g in semi]
    low = [next((t['n'] for t in g['teams'] if t['n'] not in top)) for g in semi]
    S, kicks, opp = week(wk)
    SUN, END = (min((k for _, _, k in S if k.weekday() == 6)), max((k for _, _, k in S)))
    when = ' – '.join((f'{x:%a} {x.month}/{x.day}' for x in (S[0][2], END)))
    board, props = ([], {})
    for sec, note, (a, z), key, rot in (('Championship', 'Winner takes the title', top, 'champ', [801, 802]), ('3rd Place Game', 'Winner finishes 3rd', low, 'third', [803, 804])):
        R = []
        for n in (a, z):
            t = A['teams'][n]
            own = [t['men'].get(i) for i in (t['on'] + ['0'] * 10)[:10]]
            bench = [p for i, p in t['men'].items() if i not in t['on']]
            x = team([p for i, p in t['men'].items() if i not in t['ir'] or i in t['on']], opp)
            on = {p['n'] for p in own if p}
            inj = sorted(([p['n'], p['tm'], round(p['ch'] * 100), r1(x['cut'].get(p['n'], 0)), p['why']] for p in own + bench if p and 0 < p['ch'] < 1 and (p['tag'] not in BAD) and (p['n'] in on or x['cut'].get(p['n'], 0) >= 0.3)), key=lambda q: -q[3])
            R.append((n, x, own, bench, inj, cover(own, bench, opp)))
        L = line(R[0][1], R[1][1])
        teams = [{'n': n, 's': s[n], 'sp': L['sp'] and L['sp'][k], 'tot': L['tot'][k], 'ml': L['ml'][k], 'lineup': [row(p, p['tag']) if p else EMPTY for p in own], 'bench': [row(p, p['tag']) for p in bench], 'proj': L['proj'][k], 'inj': inj, 'cover': cov, 'live': None} for k, (n, x, own, bench, inj, cov) in enumerate(R)]
        first = min((kicks[p['tm']] for q in R for p in q[2] if p and p['tm'] in kicks), default=None)
        board.append({'section': sec, 'note': note, 'red': False, 'rot': rot, 'when': when, 'propsKey': key, 'lock': SUN.isoformat(), 'pause': first if first and first < SUN.isoformat() else None, 'reopen': None, 'teams': teams, 'wk': wk, 'live': False, 'final': False, 'wp': [[STAMP, round(L['pa'], 4), 'Lines posted', 0, *L['ml'], 0, 0, [], [], L['t']]], 'tp': [[STAMP, L['t']]], 'close': {'at': STAMP, 'teams': [{k: t[k] for k in ('n', 'sp', 'tot', 'ml', 'proj')} for t in teams]}})

        def prop(p):
            if not p or p['pr'] < 1 or p['tm'] not in kicks or (not p['pos']):
                return None
            tag = {'Questionable': 'Q', 'Doubtful': 'D', 'Out': 'O', 'IR': 'O'}.get(p['tag'])
            o = None if tag else -110
            return [p['n'], f"{p['pos']} · {opp[p['tm']]}", math.floor(p['pr'] * (0.97 if p['pos'] in ('QB', 'K', 'DEF') else 0.95)) + 0.5, o, o, tag, kicks[p['tm']]]
        props[key] = {'title': f'{a} vs {z} · Week {wk}', 'rot': f'{rot[0]}/{rot[1]}', 'sides': [{'team': n, 'start': [r for r in map(prop, own) if r], 'bench': [r for r in map(prop, bench) if r]} for n, x, own, bench, *_ in R]}
    ip = lambda o: 100 / (o + 100) if o > 0 else -o / (100 - o)
    ml = {t['n']: t['ml'] for t in board[0]['teams']}
    F = D['futures']
    F['rows'] = sorted(([r[0], s.get(r[0], r[1]), ml.get(r[0])] for r in F['rows']), key=lambda r: (r[2] is None, -ip(r[2]) if r[2] is not None else 0))
    F['updated'] = STAMP
    if D.get('tbFutures'):
        g = next((g for g in D[old] if g['propsKey'] == 'tbf'), None)
        won = g and max(g['teams'], key=lambda t: t['live'][0])['n']
        D['tbFutures']['rows'] = sorted(([r[0], s.get(r[0], r[1]), r[2] if r[0] == won or not g else None] for r in D['tbFutures']['rows']), key=lambda r: r[2] is None)
        D['tbFutures']['pauses'] = []
    D.update({f'fantasy{wk}': board, f'props{wk}': props, f'kicks{wk}': kicks, f'opp{wk}': opp, 'lookahead': None, 'curWeek': wk, 'checked': STAMP, 'analyzed': STAMP, 'close': SUN.isoformat(), 'finalClose': END.isoformat(), 'futuresLock': SUN.isoformat(), 'closeLabel': f'Sunday {SUN:%-I:%M} PM ET ({SUN.month}/{SUN.day})', 'reopenAt': None, 'futPauses': [[board[0]['pause'], None]] if board[0]['pause'] else []})
    live = {'at': STAMP, 'wk': wk, **{k: A[k] for k in ('s', 'b', 'i', 'ro', 't', 'nm')}, 'cov': json.load(open(B + 'tools/cov_2026.json'))}
    return (D, live)

def check(D, wk):
    bad, ip = ([], lambda o: 100 / (o + 100) if o > 0 else -o / (100 - o))
    for g in D[f'fantasy{wk}']:
        a, z = g['teams']
        nm = f"{a['n']} vs {z['n']}"
        if a['n'] == z['n'] or len(g['teams']) != 2:
            bad.append('teams')
        for t in (a, z):
            if len(t['lineup']) != 10 or sum((r[4] for r in t['lineup'] + t['bench'])) < 90 or (not 80 < t['proj'] < 200):
                bad.append(f"{t['n']} lineup or projection")
        if not 1.005 < ip(a['ml']) + ip(z['ml']) < 1.08 or (abs(a['proj'] - z['proj']) > 0.6 and (a['proj'] > z['proj']) != (a['ml'] < z['ml'])):
            bad.append(nm + ' moneyline')
        if a['sp'] and (abs(float(a['sp'][0])) < 1.5 or (float(a['sp'][0]) < 0) != (a['proj'] > z['proj'])) or (not a['sp'] and abs(a['proj'] - z['proj']) > 3):
            bad.append(nm + ' spread')
        if abs(float(a['tot'][0][2:]) - a['proj'] - z['proj']) > 1.5:
            bad.append(nm + ' total')
    if sum((r[2] is not None for r in D['futures']['rows'])) != 2:
        bad.append('title futures')
    H = D['history'].get(str(wk - 1)) or []
    if len(H) != len(D[f'fantasy{wk - 1}']) or any((not t['pts'] or t['ml'] is None for g in H for t in g['teams'])):
        bad.append('last week')
    return bad

def save(D, live, name=None):
    at = int(ts(D['checked']))
    f = name or f'board-{at}.json'
    json.dump({'lines': D, 'live': live}, open(B + f, 'w'), ensure_ascii=False, separators=(',', ':'))
    bd = {'at': at, 'wk': D['curWeek'], 'f': f}
    json.dump(bd, open(B + 'bd.json', 'w'))
    if os.path.exists(B + 'feed.json'):
        F = json.load(open(B + 'feed.json'))
        F['bd'] = bd
        json.dump(F, open(B + 'feed.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    return f

def over(wk):
    S = get(API + f'scores/nfl/regular/2026/{wk}?t={int(time.time())}')
    n = sum((x['status'] != 'complete' for x in S))
    return (len(S) > 9 and (not n), n)

def fix(D, L):
    wk = D['curWeek'] - 1
    pts = {names()[m['roster_id']]: m['points'] for m in get(LG + f'matchups/{wk}?t={int(time.time())}')}
    ch = []
    for g, h in zip(D[f'fantasy{wk}'], D['history'][str(wk)]):
        if h.get('hold'):
            continue
        a, z = h['teams']
        w0, w1 = (a['pts'] > z['pts'], pts[a['n']] > pts[z['n']])
        for t, u in zip(h['teams'], g['teams']):
            if abs(pts[t['n']] - t['pts']) >= 0.01:
                ch.append(f"{t['pts']} to {pts[t['n']]}")
                t['pts'] = u['live'][0] = pts[t['n']]
        if w0 != w1:
            return 'a result changed, the next full run has to look at it'
    if ch:
        for g in D[f'fantasy{wk}']:
            a, z = (t['live'][0] for t in g['teams'])
            g['wp'][-1][2], g['wp'][-1][6:8] = (f"Final: {g['teams'][0]['n']} {a:.2f}, {g['teams'][1]['n']} {z:.2f}", [a, z])
        save(D, L, f"board-{int(ts(D['checked']))}-{int(time.time())}.json")
    return f'{len(ch)} corrections' if ch else ''

def main():
    D, L = current(live=True)
    wk = D['curWeek']
    if wk >= 17:
        s = fix(D, L) if L and time.time() < ts(D['checked']) + 4 * 86400 else ''
        return print('fixed: ' + s if s else 'board is up')
    ok, n = over(wk)
    if not ok:
        return print(f'not yet: {n} games to go')
    A = json.load(open(C + 'ahead.json')) if os.path.exists(C + 'ahead.json') else {}
    if A.get('wk') != wk + 1 or time.time() - A['at'] > 25 * 60:
        return print('needs next week')
    M = get(LG + f'matchups/{wk}?t={int(time.time())}')
    try:
        import auto_graph
        auto_graph.run(C)
        if os.path.exists(C + 'graph.json'):
            open(B + 'graph.json', 'w').write(open(C + 'graph.json').read())
    except Exception as e:
        print('graph as it was:', type(e).__name__)
    GR = json.load(open(B + 'graph.json')) if os.path.exists(B + 'graph.json') else None
    D2, live = build(D, A, M, get(API + 'v1/players/nfl'), GR)
    bad = check(D2, wk + 1)
    if bad:
        return print('FAILED board: ' + ', '.join(bad))
    save(D2, live)
    print('posted: Week', wk + 1)
if __name__ == '__main__':
    main()
