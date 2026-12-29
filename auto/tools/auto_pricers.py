import csv, io, json, math, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from statistics import median
OWN_W = 0
OWN_GAP, OWN_MAX = (0.8, 1.0)
FAR_SHARE, FAR_PTS = (0.35, 3.0)
W = {'market': 0.45, 'sleeper': 0.275, 'cbs': 0.275, 'ds': 0.14, 'fp': 0.275}
SAY = {'market': 'betting markets', 'sleeper': 'Sleeper', 'cbs': 'CBS', 'ds': 'Draft Sharks', 'fp': 'fantasy-point lines'}
HALF, OPP_SHRINK, TEAM_ELAST, MIN_GAMES = (4.0, 0.25, 0.5, 3)
FIX = {'LA': 'LAR', 'JAC': 'JAX', 'WSH': 'WAS'}
HERE = os.path.dirname(os.path.abspath(__file__))
API = 'https://api.sleeper.app'
SKILL = ('QB', 'RB', 'WR', 'TE')

def _get(url, raw=False, limit=30):
    try:
        with urllib.request.urlopen(url, timeout=limit) as r:
            body = r.read()
        return body.decode() if raw else json.loads(body)
    except Exception:
        return None

def load_form(week=None, weeks_proj=()):
    state = None if week else _get(API + '/v1/state/nfl')
    week = week or int((state or {}).get('week') or 0)
    pos = '&'.join((f'position[]={p}' for p in SKILL + ('K',)))
    urls = {'players': (API + '/v1/players/nfl', False), 'games': ('https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv', True)}
    urls.update({('st', w): (f'{API}/v1/stats/nfl/regular/2026/{w}', False) for w in range(1, week)})
    urls.update({('pr', w): (f'{API}/projections/nfl/2026/{w}?season_type=regular&{pos}', False) for w in set(weeks_proj) | ({week} if week else set())})
    ex = ThreadPoolExecutor(12)
    jobs = {k: ex.submit(_get, *v) for k, v in urls.items()}
    end, got = (time.time() + 45, {})
    for k, j in jobs.items():
        try:
            got[k] = j.result(timeout=max(0.1, end - time.time()))
        except Exception:
            got[k] = None
    ex.shutdown(wait=False, cancel_futures=True)
    sched = {}
    for r in csv.DictReader(io.StringIO(got.get('games') or '')):
        if r['season'] != '2026' or r['game_type'] != 'REG':
            continue
        a, h, w = (FIX.get(r['away_team'], r['away_team']), FIX.get(r['home_team'], r['home_team']), int(r['week']))
        line = (float(r['total_line']), float(r['spread_line'])) if r['total_line'] and r['spread_line'] else None
        for t, o, sc, sign in ((a, h, r['away_score'], -1), (h, a, r['home_score'], 1)):
            sched[w, t] = (o, float(sc) if sc else None, (line[0] + sign * line[1]) / 2 if line else None)
    return {'week': week, 'players': got.get('players') or {}, 'sched': sched, 'stats': {w: got['st', w] for w in range(1, week) if got.get(('st', w))}, 'proj': {k[1]: v for k, v in got.items() if isinstance(k, tuple) and k[0] == 'pr' and v}}

def _index(form):
    if '_ix' not in form:
        ix = {}
        for i, x in form['players'].items():
            n = x.get('full_name') or f"{x.get('first_name', '')} {x.get('last_name', '')}".strip()
            if x.get('position') in SKILL + ('K', 'DEF') and (n not in ix or (x.get('team') and (not form['players'][ix[n]].get('team')))):
                ix[n] = i
        form['_ix'] = ix
    return form['_ix']

def _allowed(form, week):
    tot, seen = ({}, {})
    for w, st in form['stats'].items():
        if w >= week:
            continue
        for i, s in st.items():
            x = form['players'].get(i) or {}
            g = form['sched'].get((w, FIX.get(x.get('team'), x.get('team'))))
            if g and x.get('position') in SKILL and s.get('off_snp'):
                tot[g[0], x['position']] = tot.get((g[0], x['position']), 0) + float(s.get('pts_ppr') or 0)
                seen.setdefault(g[0], set()).add(w)
    per = {k: v / len(seen[k[0]]) for k, v in tot.items()}
    avg = {p: sum((v for k, v in per.items() if k[1] == p)) / max(1, sum((k[1] == p for k in per))) for p in SKILL}
    return {k: v / avg[k[1]] for k, v in per.items() if avg[k[1]] > 0}

def own_call(form, pid, pos, team, opp, expected, week, allowed):
    h = []
    for w, st in form['stats'].items():
        s = st.get(pid) or {}
        if w < week and s.get('off_snp') and s.get('tm_off_snp'):
            h.append((w, float(s.get('pts_ppr') or 0), s['off_snp'] / s['tm_off_snp']))
    if len(h) < MIN_GAMES:
        return None
    usual = median((x[2] for x in h))
    h = [x for x in h if x[2] >= 0.6 * usual]
    if len(h) < MIN_GAMES:
        return None
    wt = [0.5 ** ((week - 1 - w) / HALF) for w, _, _ in h]
    v = sum((a * p for a, (_, p, _) in zip(wt, h))) / sum(wt)
    scored = [g[1] for (w, t), g in form['sched'].items() if t == team and w < week and (g[1] is not None)]
    if expected and scored and sum(scored):
        v *= 1 + TEAM_ELAST * (min(1.25, max(0.8, expected / (sum(scored) / len(scored)))) - 1)
    v *= 1 + OPP_SHRINK * (min(1.4, max(0.6, allowed.get((opp, pos), 1))) - 1)
    return (v, len(h))

def _calc(src, pos, share):
    base = {k: v for k, v in src.items() if k != 'fp'}
    if not base:
        return src.get('fp')
    if pos in ('K', 'DEF'):
        v, w = (sum(base.values()) / len(base), 0.55 if pos == 'K' else len(base))
    else:
        ws = {k: W[k] * (share if k == 'market' else 1) for k in base}
        w = sum(ws.values())
        if w <= 0:
            return None
        v = sum((base[k] * ws[k] for k in base)) / w
    if 'fp' in src and pos != 'DEF':
        v = (v * w + src['fp'] * W['fp']) / (w + W['fp'])
    return v

def without(p, us, key):
    src, pos = (p['src'], p.get('pos'))
    shares = [x / 200 for x in range(1, 201)] if 'market' in src and pos not in ('K', 'DEF') else [1]
    fits = [(abs(c - us), s) for s in shares if (c := _calc(src, pos, s)) is not None]
    if not fits or min(fits)[0] > 0.15:
        return None
    share = min(fits)[1]
    new = _calc({k: v for k, v in src.items() if k != key}, pos, share)
    return None if new is None else new - _calc(src, pos, share)

def outlier(src):
    far = []
    for k, v in src.items():
        rest = [x for j, x in src.items() if j != k]
        if len(rest) >= 2 and abs(v - median(rest)) > max(FAR_PTS, FAR_SHARE * median(rest)):
            far.append((k, v, median(rest)))
    return far[0] if len(far) == 1 else None

def _cov():
    with open(os.path.join(HERE, 'cov_2026.json')) as f:
        return json.load(f)

def simulate(a, b, opp, gap=0.0, runs=100000):
    import numpy as np
    from scipy.stats import gamma, norm
    C = _cov()
    P = [(*p, 1) for p in a] + [(*p, -1) for p in b]
    n = len(P)
    sd = np.array([C['k_sd'] if p == 'K' else C['def_sd'] if p == 'DEF' else max(4.0, C['var'][p][0] + C['var'][p][1] * m) ** 0.5 for p, _, m, _ in P])
    R = np.eye(n)
    for i in range(n):
        for j in range(i):
            rel = 'same' if P[i][1] == P[j][1] else 'opp' if opp.get(P[i][1]) == P[j][1] else None
            if rel:
                c, k = C['cor'].get('|'.join([rel] + sorted([P[i][0], P[j][0]])), (0, 0))
                R[i, j] = R[j, i] = c * k / (k + 250)
    w, v = np.linalg.eigh(R)
    A = v * np.sqrt(np.clip(w, 0.0001, None))
    A /= np.sqrt((A ** 2).sum(1))[:, None]
    R = A @ A.T
    sign = np.array([p[3] for p in P])
    mean = sum((p[2] * p[3] for p in P)) + gap
    s = sign * sd
    normal = float(norm.cdf(mean / (0.985 * math.sqrt(s @ R @ s))))
    X = np.random.default_rng(16).standard_normal((runs, n)) @ A.T
    q = np.linspace(-4.5, 4.5, 901)
    total = np.full(runs, float(gap))
    for i, (pos, _, mu, sg) in enumerate(P):
        x = sd[i] * 0.985 * X[:, i]
        if pos in ('K', 'DEF') or mu <= 0.5:
            x = mu + x
        else:
            d = sd[i] * 0.985
            x = np.interp(X[:, i], q, gamma.ppf(norm.cdf(q), (mu / d) ** 2, scale=d * d / mu))
        total += sg * x
    return (float((total > 0).mean()), normal)

def price(players, implied, opp, games, form=None, futures=None):
    flags, adj, why, seats = ([], {}, {}, [])
    flag = lambda t: t in flags or flags.append(t)
    try:
        form = form or load_form()
    except Exception as e:
        form = {'week': 0, 'players': {}, 'sched': {}, 'stats': {}, 'proj': {}}
        flag(f'Results and player list not loaded ({type(e).__name__})')
    week = form.get('week') or 0
    ix = _index(form)
    ready = week > 1 and len(form['stats']) >= week - 2 and form['sched'] and ix
    if not ready:
        flag('Own call skipped: game results, schedule or player list did not load')
    allowed = _allowed(form, week) if ready else {}
    now = {x['player_id']: (x.get('stats') or {}).get('pts_ppr') for x in form['proj'].get(week, [])}
    base = lambda n: players[n]['blend'] - players[n].get('cm', 0)
    moves, sides = ({}, [])

    def move(n, by, text):
        moves.setdefault(n, []).append((by, text))
    for num, g in enumerate(games, 1):
        men = [m for s in ('a', 'b') for m in g[s]]
        sides.append(g)
        nm = npj = no = 0
        for n, pos, tm in men:
            p = players.get(n)
            if not p or p.get('blend') is None or (not p.get('src')):
                continue
            src, us = (p['src'], base(n))
            far = outlier(src)
            fixed = us
            if far:
                k, v, mid = far
                by = without(p, us, k)
                if by is None:
                    flag(f'{n}: {SAY.get(k, k)} has {v:.1f}, the others sit around {mid:.1f}; the blend could not be rebuilt, so nothing moved')
                elif abs(by) >= 0.1:
                    move(n, by, f'{SAY.get(k, k)} at {v:.1f} is far from the other sources (around {mid:.1f}) and is left out')
                    fixed += by
                    nm += k == 'market'
                    npj += k != 'market'
            pj = [src[k] for k in ('sleeper', 'cbs', 'ds') if k in src]
            if 'market' in src and pj and (not far):
                avg = sum(pj) / len(pj)
                if abs(src['market'] - avg) > max(FAR_PTS, 0.25 * avg):
                    flag(f"{n}: betting markets {src['market']:.1f} against projections {avg:.1f}")
            pid = ix.get(n)
            if ready and pid and (pos in SKILL) and (fixed >= 5):
                call = own_call(form, pid, pos, tm, opp.get(tm), implied.get(tm), week, allowed)
                if not call:
                    continue
                f, used = call
                has = ([src['market']] if 'market' in src else []) + ([sum(pj) / len(pj)] if pj else [])
                if has and abs(f - fixed) >= OWN_GAP and (not min(has) - 0.3 <= f <= max(has) + 0.3):
                    by = max(-OWN_MAX, min(OWN_MAX, (f - fixed) * OWN_W))
                    if abs(by) >= 0.1:
                        move(n, by, f"recent results ({used} full games) point to {f:.1f}, {('above' if f > fixed else 'below')} both markets and projections")
                        no += 1
                    elif not OWN_W and abs(f - fixed) >= 4:
                        flag(f'{n}: {used} full games point to {f:.1f}, the board has {fixed:.1f} (for information: moving on this did not help in testing)')
        seats += [[f'Matchup {num}: betting markets', f"{sum(('market' in (players.get(m[0]) or {}).get('src', {}) for m in men))} players with a market number, against the other sources", nm], [f'Matchup {num}: projections', f'{sum((m[0] in players for m in men))} players, one projection far from the rest', npj], [f'Matchup {num}: own call', f"""recent full games, team expected points and opponent ({(('flags only' if not OWN_W else 'ready') if ready else f"no results loaded: week {week}, {len(form['stats'])} weeks of results, {len(form['sched'])} schedule rows, {len(ix)} names")})""", no]]
    for n, m in moves.items():
        by = round(max(-2.0, min(2.0, sum((x for x, _ in m)))), 2)
        if abs(by) >= 0.1:
            adj[n], why[n] = (by, '; '.join((t for _, t in m)))
    final = lambda n: base(n) + adj.get(n, 0) if n in players and players[n].get('blend') is not None else 0.0
    counted, spare = ({m[0] for g in games for s in ('a', 'b') for m in g[s]}, 0)
    for n, p in players.items() if games else ():
        far = outlier(p.get('src') or {})
        if n in counted or not far or p.get('blend') is None:
            continue
        k, v, mid = far
        by = without(p, base(n), k)
        if by is not None and abs(by) >= 0.1:
            adj[n] = round(max(-2.0, min(2.0, by)), 2)
            why[n] = f'{SAY.get(k, k)} at {v:.1f} is far from the other sources (around {mid:.1f}) and is left out'
            spare += 1
    done = 0
    for num, g in enumerate(sides, 1):
        try:
            a, b = [[(pos, tm, max(0, final(n))) for n, pos, tm in g[s]] for s in 'ab']
            mc, nf = simulate(a, b, opp, g.get('pts_a', 0) - g.get('pts_b', 0))
            done += 1
            if abs(mc - nf) > 0.015:
                flag(f'Matchup {num}: 100,000 runs give the first side {mc * 100:.1f}%, the normal formula {nf * 100:.1f}%')
        except Exception as e:
            flag(f'Matchup {num}: simulation did not run ({type(e).__name__})')
    seats.append(['Simulation', f'{done} matchups, 100,000 runs each, against the normal formula', 0])
    pts = {}
    for x in form['proj'].get(week, []):
        s, t = (x.get('stats') or {}, FIX.get(x.get('team'), x.get('team')))
        pts[t] = pts.get(t, 0) + 6 * ((s.get('rush_td') or 0) + (s.get('rec_td') or 0)) + (s.get('xpm') or 0) + 3 * (s.get('fgm') or 0)
    d = {t: pts[t] - implied[t] for t in implied if pts.get(t)}
    if d:
        usual = median(d.values())
        for t, v in sorted(d.items()):
            if abs(v - usual) > 5:
                flag(f"{t}: projected touchdowns and kicks come to {pts[t]:.0f} points against a game line of {implied[t]:.1f}, {('more over' if v > usual else 'further under')} than for other teams")
    seats.append(['Team totals', f'{len(d)} NFL teams: projected touchdowns and kicks against the game line', 0])
    for f in futures or []:
        p = sum((a * b for a, b in f['paths']))
        if abs(p - f['said']) > 0.02:
            flag(f"{f['what']}: posted chance {f['said'] * 100:.1f}%, the matchup chain gives {p * 100:.1f}%")
    seats.append(['Title chances', f'{len(futures)} title prices against the matchup chain' if futures else 'no title prices given', 0])
    men = [m for g in games for s in ('a', 'b') for m in g[s]]
    hurt = 0
    for n, pos, tm in men:
        x = form['players'].get(ix.get(n)) or {}
        st = x.get('injury_status')
        if st and pos != 'DEF':
            hurt += 1
            flag(f'{n}: Sleeper lists him as {st}; check that the backup behind him is right')
    seats.append(['Backups', f'injury tags on {len(men)} counted players' + (f', {hurt} tagged' if ix else ' (player list did not load)') + '; far sources among the others', spare])
    seen = 0
    for n in sorted({m[0] for m in men} or players):
        p = players.get(n)
        seen += 1
        if not p or p.get('blend') is None:
            flag(f'{n}: counted in a matchup but has no projection')
            continue
        src = p.get('src') or {}
        if len(src) == 1:
            flag(f'{n}: only one source ({SAY.get(next(iter(src)), next(iter(src)))} {next(iter(src.values())):.1f})')
        if final(n) <= 0.5:
            flag(f'{n}: projected {final(n):.1f}')
        s = now.get(ix.get(n))
        if s is not None and p.get('raw') is not None and (abs(s - p['raw']) >= 2):
            flag(f"{n}: Sleeper now says {s:.1f}, the board was built on {p['raw']:.1f}")
        for k, v in src.items():
            rest = [x for j, x in src.items() if j != k]
            if len(rest) >= 2 and abs(v - median(rest)) > max(FAR_PTS, FAR_SHARE * median(rest)) and (n not in adj):
                flag(f'{n}: {SAY.get(k, k)} {v:.1f} is far from the middle of the others {median(rest):.1f}')
    seats.append(['Auditor', f'{seen} players: far sources, old numbers, one source, zeros', 0])
    return {'adj': adj, 'why': why, 'seats': seats, 'flags': flags}

def backtest(first=6, last=15, verbose=True):
    form = load_form(last + 1, range(first, last + 1))
    miss = [w for w in range(1, last + 1) if w not in form['stats']] + [w for w in range(first, last + 1) if w not in form['proj']]
    if miss or not form['sched'] or (not form['players']):
        sys.exit(f'data missing, weeks {miss}; run again')
    S = form['sched']
    rows = []
    for w in range(first, last + 1):
        allowed = _allowed(form, w)
        for x in form['proj'][w]:
            i, s = (x['player_id'], (x.get('stats') or {}).get('pts_ppr') or 0)
            pos = (x.get('player') or {}).get('position')
            real = form['stats'][w].get(i) or {}
            if pos not in SKILL or s < 5 or (not (real.get('gp') or real.get('off_snp'))):
                continue
            tm = FIX.get(x.get('team'), x.get('team'))
            g = S.get((w, tm))
            if not g:
                continue
            opp, exp = (g[0], g[2])
            call = own_call(form, i, pos, tm, opp, exp, w, allowed)
            avg = lambda t, k: [S[v, t][k] if k == 1 else S[v, S[v, t][0]][1] for v in range(1, w) if (v, t) in S and S[v, t][1] is not None]
            pf, pa = (avg(tm, 1), avg(opp, 0))
            cal = s
            if exp and pf and pa:
                cal *= 1 + 0.32 * (min(1.25, max(0.8, exp / ((sum(pf) / len(pf) + sum(pa) / len(pa)) / 2))) - 1)
            cal = cal - 0.6 if pos == 'TE' else 17 + 0.93 * (cal - 17) if pos == 'QB' else cal
            rows.append((w, pos, s, cal, call[0] if call else None, float(real.get('pts_ppr') or 0)))

    def score(R, col, wgt):
        out = []
        for r in R:
            b, f, y = (r[col], r[4], r[5])
            by = max(-OWN_MAX, min(OWN_MAX, (f - b) * wgt)) if f is not None and abs(f - b) >= OWN_GAP else 0
            out.append((r[0], by, abs(b + by - y) - abs(b - y), (b + by - y) ** 2 - (b - y) ** 2, abs(b - y), (b - y) ** 2))
        return out

    def line(name, R, col, wgt=1 / 3):
        o = score(R, col, wgt)
        N = len(o)

        def se(k):
            m = sum((x[k] for x in o)) / N
            wk = {}
            for x in o:
                wk[x[0]] = wk.get(x[0], 0) + x[k] - m
            G = len(wk)
            return (m, math.sqrt(G / (G - 1) * sum((v * v for v in wk.values()))) / N)
        (da, ea), (ds, es) = (se(2), se(3))
        print(f'{name:26} n={N:5} moved {sum((x[1] != 0 for x in o)):5} | MAE {sum((x[4] for x in o)) / N:.3f} change {da:+.4f} +- {ea:.4f} | MSE {sum((x[5] for x in o)) / N:.2f} change {ds:+.3f} +- {es:.3f}')
        return (da, ea, ds, es)
    res = {}
    for col, label in ((3, "board's Sleeper number"), (2, 'raw Sleeper projection')):
        if verbose:
            print(f'\nbase: {label}, Weeks {first}-{last}, projected 5+, played')
        res[col] = line('all', rows, col)
        for p in SKILL:
            line(p, [r for r in rows if r[1] == p], col)
    print('\nother weights, board base (change below zero = better)')
    for wgt in (0.1, 0.2, 0.5):
        line(f'weight {wgt}', rows, 3, wgt)
    line('weeks 6-10', [r for r in rows if r[0] <= 10], 3)
    line('weeks 11-15', [r for r in rows if r[0] > 10], 3)
    have = [r for r in rows if r[4] is not None]
    for col, label in ((3, 'board base'), (4, 'own call alone')):
        print(f'{label:16} on {len(have)} with a call: MAE {sum((abs(r[col] - r[5]) for r in have)) / len(have):.3f}, MSE {sum(((r[col] - r[5]) ** 2 for r in have)) / len(have):.2f}, average miss {sum((r[col] - r[5] for r in have)) / len(have):+.2f}')
    return res
if __name__ == '__main__':
    if '--backtest' in sys.argv:
        backtest()
    else:
        with open(os.path.join(HERE, 'blend_wk.json')) as fh:
            B = json.load(fh)
        r = price(B['players'], B['implied'], B['opp'], [])
        print(json.dumps(r, indent=1, ensure_ascii=False))
