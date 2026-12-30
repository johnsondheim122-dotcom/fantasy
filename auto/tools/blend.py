from collections import Counter
import csv, datetime as dt, glob, json, math, os, re, sys, time, urllib.request
sys.path.insert(0, '/tmp/pull/tools')
import implied as _implied
import inj_role
B = '/tmp/pull/'
C = B + 'closing/'
SER = {'KXNFLRECYDS': 'cy', 'KXNFLRSHYDS': 'ry', 'KXNFLPASSYDS': 'py', 'KXNFLREC': 'rec', 'KXNFLPASSTDS': 'ptd', 'KXNFLTD': 'td'}
FIX = {'LA': 'LAR', 'JAC': 'JAX', 'WSH': 'WAS'}
OUT_F = os.environ.get('SB_BLEND', B + 'closing/blend_wk.json')
NEXT_F = B + 'tools/blend_next.json'
WAIVER = {'QB': 13.0, 'RB': 6.5, 'WR': 7.5, 'TE': 7.0, 'K': 7.0, 'DEF': 5.5}
CARRY = 0.32
MW = {'kalshi': 1, 'books': 1, 'og': 0.5, 'picks': 0.5, 'vsin': 0.25}
FPX = {'QB': 0.962, 'RB': 0.95, 'WR': 0.97, 'TE': 0.975, 'K': 1.088}
W = {'market': 0.45, 'sleeper': 0.275, 'cbs': 0.275, 'ds': 0.14, 'fp': 0.275}
INJ = {}
SDSCALE = 0.985
nk = lambda s: ' '.join((w for w in re.sub('[^a-z ]', '', s.lower()).split() if w not in ('jr', 'sr', 'ii', 'iii', 'iv')))

def get(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(4 * (i + 1))

def hours_old(path):
    return (time.time() - os.path.getmtime(path)) / 3600 if os.path.exists(path) else None

def kalshi(ser=None, week=None):
    L = {}
    own = {x for g in _implied.schedule(week) for x in _implied.tickers(*g)} if week else set()
    for s, k in (ser or SER).items():
        cur = ''
        while True:
            r = get(f'https://api.elections.kalshi.com/trade-api/v2/markets?series_ticker={s}&status=open&limit=1000' + (f'&cursor={cur}' if cur else ''))
            for m in r.get('markets') or []:
                b, a = (float(m.get('yes_bid_dollars') or 0), float(m.get('yes_ask_dollars') or 0))
                if a <= 0 or a - b > 0.2 or (own and m['ticker'].split('-')[1] not in own):
                    continue
                t = re.search(': (\\d+)\\+', m['title'])
                x = float(t.group(1)) if t else float(m.get('floor_strike') or 0) + 0.5
                L.setdefault(nk(m['title'].split(':')[0]), {}).setdefault(k, []).append((x, (a + b) / 2))
            cur = r.get('cursor')
            if not cur:
                break
        time.sleep(1.2)
    return L

def ladder_mean(rungs):
    from scipy.optimize import minimize
    from scipy.stats import gamma
    import numpy as np
    rungs = sorted(rungs)
    x = np.array([r[0] for r in rungs])
    p = np.minimum.accumulate(np.array([r[1] for r in rungs]))
    ok = (p > 0.03) & (p < 0.97)
    if ok.sum() < 3:
        return None
    x, p = (x[ok], p[ok])
    w = np.sqrt(p * (1 - p))
    med = float(np.interp(0.5, p[::-1], x[::-1]))
    f = lambda t: float((w * (gamma.sf(x - 0.5, math.exp(t[0]), scale=math.exp(t[1])) - p) ** 2).sum())
    fits = [minimize(f, [a, math.log(max(med, 0.3) / math.exp(a))], method='Nelder-Mead') for a in (0.3, 1.2)]
    best = min(fits, key=lambda r: r.fun)
    return math.exp(best.x[0]) * math.exp(best.x[1])

def ladder_stats(lad):
    M = {k: ladder_mean(lad[k]) for k in ('cy', 'ry', 'py', 'rec') if k in lad}
    if lad.get('td'):
        M['td'] = sum((p for x, p in lad['td'] if x in (1, 2)))
    if 'ptd' in lad:
        M['ptd'] = sum((p for _, p in lad['ptd']))
    return {k: v for k, v in M.items() if v is not None}

def _imp(o):
    if isinstance(o, float):
        return o
    o = int(str(o).replace('+', '')) if str(o).strip('+-').isdigit() else None
    return None if o is None else 100 / (o + 100) if o > 0 else -o / (100 - o)

def _lam(line, p):
    lo, hi = (0.0001, 15.0)
    for _ in range(50):
        m = (lo + hi) / 2
        over = 1 - sum((math.exp(-m) * m ** i / math.factorial(i) for i in range(int(line) + 1)))
        lo, hi = (m, hi) if over < p else (lo, m)
    return (lo + hi) / 2

def book_stats(m):
    M = {}
    m = dict(m)
    if 'TDS' in m:
        ln, ov, un = m.pop('TDS')
        if _imp(ov) and _imp(un) and (0.98 < _imp(ov) + _imp(un) < 1.25):
            m['TD'] = (ln, ov, un)
    for mk, (ln, ov, un) in m.items():
        o, u = (_imp(ov), _imp(un))
        if o and u and (not 0.98 < o + u < 1.25):
            o = None
        if o is None:
            if mk not in ('CY', 'RY', 'PY', 'R'):
                continue
            p = 0.5
        else:
            p = o / (o + u) if u else o / 1.07
        if mk in ('CY', 'RY', 'PY'):
            med = ln + (p - 0.5) * ln * 0.9
            M[mk.lower()] = med * 1.02 if mk == 'PY' else med + 4
        elif mk == 'R':
            M['rec'] = _lam(ln, p)
        elif mk == 'PT':
            M['ptd'] = _lam(ln, p)
        elif mk == 'TD' and ln < 1:
            M['td'] = -math.log(1 - min(p, 0.95))
    return M

def market_points(pos, st, M):
    g = lambda k: float(st.get(k) or 0)
    if {'QB': 'py', 'RB': 'ry', 'WR': 'cy', 'TE': 'cy'}[pos] not in M:
        return None
    pick = lambda m, k: M[m] if m in M else g(k)
    rec = 0 if pos == 'QB' else M['rec'] if 'rec' in M else M['cy'] * (g('rec') / g('rec_yd') if g('rec_yd') > 0 else 0.1) if 'cy' in M else g('rec')
    tds = M['td'] if 'td' in M else g('rush_td') + g('rec_td')
    part = {'cy': 0.1 * pick('cy', 'rec_yd'), 'rec': rec, 'ry': 0.1 * pick('ry', 'rush_yd'), 'td': 6 * tds, 'py': 0.04 * pick('py', 'pass_yd'), 'ptd': 4 * pick('ptd', 'pass_td')}
    real = sum((v for k, v in part.items() if k in M or (k == 'rec' and 'cy' in M)))
    return (sum(part.values()) - g('pass_int') - 2 * g('fum_lost') + 2 * (g('rec_2pt') + g('rush_2pt') + g('pass_2pt')), min(1, real / max(0.1, sum(part.values()))))
PICK = {'fantasy_points': 'FP', 'kicking_points': 'FP', 'receptions': 'R', 'receiving_yards': 'CY', 'rushing_yards': 'RY', 'passing_yards': 'PY', 'passing_touchdowns': 'PT', 'anytime_touchdowns': 'TD'}

def sleeper_picks(week, fresh=False):
    f = C + f'sleeper_lines_wk{week}.json'
    if not fresh and (hours_old(f) or 99) < 1 / 6:
        return {n: {k: tuple(x) for k, x in v.items()} for n, v in json.load(open(f)).items()}
    pl, out, raw = (get('https://api.sleeper.app/v1/players/nfl'), {}, {})
    for l in get(f'https://api.sleeper.app/lines/available?sports%5B%5D=nfl&t={int(time.time())}'):
        o = l.get('options') or []
        k = PICK.get(o[0].get('wager_type')) if o else None
        if not k or o[0].get('line_type') != 'normal' or o[0].get('season_type') != 'regular' or (str(o[0].get('game_id'))[5:7] != f'{week:02d}'):
            continue
        s = {x['outcome']: x for x in o}
        if not {'over', 'under'} <= set(s) or not float(s['over']['payout_multiplier'] or 0) or (not float(s['under']['payout_multiplier'] or 0)):
            continue
        a, b = (1 / float(s['over']['payout_multiplier']), 1 / float(s['under']['payout_multiplier']))
        x = pl.get(o[0]['subject_id'], {})
        n = x.get('full_name') or f"{x.get('first_name', '')} {x.get('last_name', '')}".strip()
        out.setdefault(n, {})[k] = (float(s['over']['outcome_value']), a / (a + b), b / (a + b))
        raw.setdefault(n, {})[o[0]['wager_type']] = [float(s['over']['outcome_value']), round(a / (a + b), 4)]
    json.dump(raw, open(C + f'sleeper_book_wk{week}.json', 'w'), ensure_ascii=False)
    json.dump(out, open(f, 'w'), ensure_ascii=False)
    return out

def og(week, warn, limit=20):
    out = {}
    for f in glob.glob(C + f'og_wk{week}_*.json'):
        if hours_old(f) < limit:
            for n, v in json.load(open(f))['players'].items():
                out[n] = {k: (ln, p, 1 - p) for k, (ln, p) in v.items() if 0.28 <= p <= 0.72 or k == 'TD'}
    if not out:
        warn.append(f'OG and ROLR prices: none saved for Week {week} in the last {limit} hours')
    return out

def fp_mean(line, p, pos):
    mu = line = line + (p - 0.5) * 2.5 * _sd(pos, line)
    for _ in range(6):
        k = max(0.8, (mu / _sd(pos, mu)) ** 2)
        mu = line / (1 - 1 / (9 * k)) ** 3
    return mu

def bettingpros(week, warn, limit=20):
    fs = sorted(glob.glob(C + f'bp_props_wk{week}_*.txt'), key=os.path.getmtime)
    if not fs:
        warn.append(f'BettingPros player props: none saved for Week {week} (books usually post them Tue/Wed)')
        return {}
    if hours_old(fs[-1]) > limit:
        warn.append(f'BettingPros player props: STALE, {hours_old(fs[-1]):.0f} hours old')
    D = {}
    for r in open(fs[-1]).read().replace('\n', '').split(';'):
        if r.strip():
            n, tm, mk, ln, o = r.split('|')
            D.setdefault((short(n), FIX.get(tm, tm)), {})[mk] = (float(ln), *o.split('/'))
    return D

def short(n):
    w = nk(n.replace('-', '')).split()
    return w[0][0] + ' ' + ''.join(w[1:])

def nflverse(week):
    p = _implied.games()
    PF, PA, IMP, OPP = ({}, {}, {}, {})
    for r in csv.DictReader(open(p)):
        if r['season'] != '2026' or r['game_type'] != 'REG':
            continue
        a, h = (FIX.get(r['away_team'], r['away_team']), FIX.get(r['home_team'], r['home_team']))
        if int(r['week']) == week:
            OPP[a], OPP[h] = (h, a)
            if r['spread_line'] and r['total_line']:
                s, t = (float(r['spread_line']), float(r['total_line']))
                IMP[a], IMP[h] = ((t - s) / 2, (t + s) / 2)
        elif r['home_score'] and int(r['week']) < week:
            for t, f, g in ((h, r['home_score'], r['away_score']), (a, r['away_score'], r['home_score'])):
                PF.setdefault(t, []).append(float(f))
                PA.setdefault(t, []).append(float(g))
    return (PF, PA, IMP, OPP)

def blend(week, verbose=True, write=True):
    warn = []
    pl = get('https://api.sleeper.app/v1/players/nfl')
    pos = '&'.join((f'position[]={p}' for p in ('QB', 'RB', 'WR', 'TE', 'K', 'DEF')))
    P = {x['player_id']: x.get('stats') or {} for x in get(f'https://api.sleeper.app/projections/nfl/2026/{week}?season_type=regular&{pos}')}
    ros = get('https://api.sleeper.app/v1/league/1388202906267680768/rosters?t=%d' % time.time())
    ids = {p for r in ros for p in r.get('players') or []}

    def load(name, label, limit=20):
        f = C + f'{name}_wk{week}.json'
        h = hours_old(f)
        if h is None:
            warn.append(f'{label}: MISSING ({f})')
            return {}
        if h > limit:
            warn.append(f'{label}: STALE, {h:.0f} hours old')
        return json.load(open(f))
    cbs = load('cbs', 'CBS projections')
    ds = load('ds', 'Draft Sharks projections')
    CB, DS, DST = ({nk(k): v for k, v in cbs.get('pts', {}).items()}, {nk(k): v for k, v in ds.get('pts', {}).items()}, cbs.get('dst', {}))
    try:
        f = C + f'kalshi_ladders_wk{week}.json'
        if (hours_old(f) or 99) < 1 / 6:
            K = json.load(open(f))
        else:
            K = kalshi(week=week)
            json.dump(K, open(f, 'w'))
    except Exception as e:
        f = C + f'kalshi_ladders_wk{week}.json'
        K = json.load(open(f)) if os.path.exists(f) else {}
        warn.append(f'Kalshi ladders: live pull failed ({str(e)[:60]}), ' + ('used the last saved pull' if K else 'NO DATA'))
    BK = bettingpros(week, warn)
    OG = og(week, warn)
    try:
        SP = sleeper_picks(week)
    except Exception as e:
        SP = {}
        warn.append(f"Sleeper's own lines: pull failed ({str(e)[:60]})")
    f = C + f'fp_wk{week}.json'
    FP = json.load(open(f))['rows'] if os.path.exists(f) and hours_old(f) < 20 else {}
    if not FP:
        warn.append(f'PrizePicks and Underdog fantasy-point lines: none saved for Week {week} in the last 20 hours')
    f, VS = (C + f'vsin_wk{week}.json', {})
    for x in json.load(open(f))['rows'] if os.path.exists(f) and hours_old(f) < 20 else []:
        k = {'PY': 'py', 'RY': 'ry', 'CY': 'cy', 'R': 'rec', 'PT': 'ptd', 'TD': 'td'}.get(x['kind'].split()[0])
        if k == 'ry' and 'receiving' in x['what'] and ('rush' not in x['what']):
            k = 'cy'
        if k:
            VS.setdefault(x['who'], {})[k] = float(x['kind'].split()[1])
    PF, PA, NV, OPP = nflverse(week)
    begun = {t for a, h, k in _implied.schedule(week) if k <= dt.datetime.now(k.tzinfo) for t in (a, h)}
    prev = json.load(open(OUT_F)) if os.path.exists(OUT_F) else {}
    prev = prev['players'] if prev.get('week') == week else {}
    ip = C + f'w{week}_inputs/implied{week}.json'
    IMP = json.load(open(ip)) if os.path.exists(ip) else {}
    if not IMP:
        IMP = NV
        warn.append('Implied totals: market blend MISSING, used nflverse lines only')
    elif hours_old(ip) > 20:
        warn.append(f'Implied totals: STALE, {hours_old(ip):.0f} hours old')
    off = {t: round(IMP[t] - NV[t], 1) for t in IMP if t in NV and abs(IMP[t] - NV[t]) >= 1.5}
    if off:
        warn.append(f'Implied totals differ from nflverse by 1.5+: {off}')
    mean = lambda v: sum(v) / len(v)
    base = lambda t, o: (mean(PF[t]) + mean(PA[o])) / 2
    noline = sorted((t for t, o in OPP.items() if t not in IMP))
    if noline:
        warn.append(f'No market line yet for {noline}: used season scoring averages')
        IMP = {**{t: round(base(t, OPP[t]), 2) for t in noline}, **IMP}
    dst_mu = mean(list(DST.values())) if DST else 0
    dst_sd = mean([(v - dst_mu) ** 2 for v in DST.values()]) ** 0.5 if DST else 1
    out, books, fl, cnt, men = ({}, set(), {}, Counter(), {})
    try:
        USUAL = inj_role.usual(week, C)
    except Exception as e:
        USUAL = {}
        warn.append(f'Usual projections (for snap counts) not read: {str(e)[:60]}')
    for i in ids:
        x = pl.get(i, {})
        ps, st = (x.get('position'), P.get(i, {}))
        s0 = st.get('pts_ppr') or 0
        n = x.get('full_name') or f"{x.get('first_name', '')} {x.get('last_name', '')}".strip()
        tm = FIX.get(i, i) if ps == 'DEF' else FIX.get(x.get('team'), x.get('team'))
        o = OPP.get(tm)
        if tm in begun and n in prev:
            out[n] = prev[n]
            continue
        if o and ps in ('QB', 'RB', 'WR', 'TE', 'K'):
            men[n] = [ps, tm, bool(s0)]
        if not s0 or not o or ps not in ('QB', 'RB', 'WR', 'TE', 'K', 'DEF'):
            continue
        src = {}
        if ps == 'DEF':
            src = {'sleeper': s0, 'market': 6.5 + 0.44 * (23.1 - IMP[o])}
            if tm in DST:
                src['cbs'] = 7.0 + 1.5 * (DST[tm] - dst_mu) / dst_sd
            v = mean(list(src.values()))
        elif ps == 'K':
            src = {'sleeper': 8.36 + 0.49 * (s0 - 7.75)}
            if nk(n) in CB:
                src['cbs'] = CB[nk(n)]
            v = mean(list(src.values()))
        else:
            r = min(1.25, max(0.8, IMP[tm] / base(tm, o)))
            s = s0 * (1 + CARRY * (r - 1))
            if ps == 'TE':
                s -= 0.6
            if ps == 'QB':
                s = 17 + 0.93 * (s - 17)
            src['sleeper'] = s
            if CB.get(nk(n)):
                src['cbs'] = CB[nk(n)]
            if DS.get(nk(n)):
                src['ds'] = DS[nk(n)]
            a, b = (ladder_stats(K.get(nk(n), {})), book_stats(BK.get((short(n), tm), {})))
            c, e = (book_stats(OG.get(n, {})), book_stats({k: x for k, x in SP.get(n, {}).items() if k != 'FP'}))
            v = market_points(ps, st, b) if b else None
            seen = max([s0, src.get('cbs') or 0, src.get('ds') or 0] + [w[0] for w in (market_points(ps, st, x) if x else None for x in (a, c, e)) if w])
            if v and v[0] > s0 + 6 and (v[0] > 1.6 * s0) and (v[0] > 1.4 * seen):
                warn.append(f'BettingPros line for {n} looks like someone else ({v[0]:.1f} vs {s0:.1f}), ignored')
                b = {}
            q = [(v, MW[k]) for k, v in (('kalshi', a), ('books', b), ('og', c), ('picks', e), ('vsin', VS.get(n))) if v]
            m = market_points(ps, st, {k: sum((v[k] * z for v, z in q if k in v)) / sum((z for v, z in q if k in v)) for k in {k for v, _ in q for k in v}}) if q else None
            cnt.update((k for k, v in (('og', c), ('picks', e), ('vsin', VS.get(n))) if v))
            if m:
                src['market'] = m[0]
            if b:
                books.add(n)
            hurt = [k for k in ('sleeper', 'cbs', 'ds') if k in src and src[k] < 0.6 * max((src[x] for x in src if x != 'market'))]
            if hurt and x.get('injury_status') and ('market' not in src) and (len(hurt) < len(src)):
                for k in hurt:
                    warn.append(f'{n}: {k} ({src.pop(k):.1f}) already counts his injury, left out')
            w = {k: W[k] * (m[1] if k == 'market' else 1) for k in src}
            v = sum((src[k] * w[k] for k in src)) / sum(w.values())
        if ps != 'DEF':
            x, z = ([fp_mean(SP[n]['FP'][0], SP[n]['FP'][1], ps)] if 'FP' in SP.get(n, {}) else [], FP.get(f'{short(n)}|{tm}', {}))
            x += [fp_mean(z['pp'], 0.5, ps)] if 'pp' in z else []
            x += [fp_mean(z['ud'] + 0.5 * float(st.get('rec') or 0), 0.5, ps)] if 'ud' in z else []
            if x and mean(x) < 1.7 * s0 + 4:
                fl[n] = (mean(x), sum(w.values()) if ps != 'K' else 0.55, len(x))
        out[n] = {'pos': ps, 'team': tm, 'raw': round(s0, 2), 'blend': round(v, 2), 'src': {k: round(a, 1) for k, a in src.items()}}
        if ps in ('QB', 'RB', 'WR', 'TE'):
            out[n]['pj'] = [[round(src[k], 2), round(w[k] / sum(w.values()), 4)] for k in ('sleeper', 'cbs', 'ds') if k in src]
            if USUAL.get(i):
                out[n]['us'] = USUAL[i]
    for ps in ('QB', 'RB', 'WR', 'TE', 'K'):
        L = [n for n in fl if n in out and out[n]['pos'] == ps]
        f = min(1.12, max(0.88, sum((out[n]['blend'] for n in L)) / sum((fl[n][0] for n in L)))) if len(L) >= 6 else FPX[ps]
        for n in L:
            v, w, _ = fl[n]
            out[n]['src']['fp'] = round(v * f, 1)
            out[n]['blend'] = round((out[n]['blend'] * w + v * f * W['fp']) / (w + W['fp']), 2)
            for x in out[n].get('pj', ()):
                x[1] = round(x[1] * w / (w + W['fp']), 4)
        if L:
            cnt[f'fp{ps}'] = round(f, 3)
    res = {'week': week, 'at': dt.datetime.now().isoformat(timespec='minutes'), 'warnings': warn, 'men': men, 'players': out, 'opp': OPP, 'implied': IMP}
    if write:
        json.dump(res, open(OUT_F, 'w'), ensure_ascii=False, indent=0)
    if verbose:
        n = lambda k: sum((k in v['src'] for v in out.values()))
        print(f"blended {len(out)} rostered players: Sleeper {n('sleeper')}, CBS {n('cbs')}, Draft Sharks {n('ds')}, markets {n('market')} (BettingPros on {len(books)}, OG on {cnt['og']}, Sleeper's lines on {cnt['picks']}), fantasy-point lines {n('fp')} (scaled {', '.join((f'{k[2:]} {v}' for k, v in cnt.items() if k.startswith('fp')))}), {len(begun)} teams already kicked off")
        print('\n'.join(('WARNING ' + w for w in warn)) or 'every source fresh')
    return res
_B = None

def data():
    global _B
    if _B is None:
        _B = json.load(open(OUT_F)) if os.path.exists(OUT_F) else {'week': None, 'players': {}}
    return _B
_N = None

def ahead(week):
    global _N
    if _N is None:
        _N = json.load(open(NEXT_F)) if os.path.exists(NEXT_F) and time.time() - os.path.getmtime(NEXT_F) < 72 * 3600 else {}
    return _N['players'] if _N.get('week') == week else {}

def points(name, proj, week):
    d = data()
    p = d['players'].get(name)
    x = ahead(week).get(name)
    if x and d['week'] == week - 1:
        return x['blend'] * (2 / 3 if p else 1) + (p['blend'] / 3 if p else 0) if proj else 0
    if not p or not proj or d['week'] is None:
        return proj
    m = p['blend'] / p['raw']
    if week == d['week']:
        return proj * m
    if week == d['week'] + 1:
        return 0.5 * proj * min(1.2, max(0.8, 1 + 0.5 * (m - 1))) + 0.5 * p['blend']
    return proj
_COV = None

def _cov():
    global _COV
    if _COV is None:
        _COV = json.load(open(B + 'tools/cov_2026.json'))
    return _COV

def _sd(pos, mu):
    c = _cov()
    if pos in ('K', 'DEF'):
        return c['k_sd'] if pos == 'K' else c['def_sd']
    a, b = c['var'][pos]
    return max(4.0, a + b * mu) ** 0.5

def _cor(p, q):
    if p[1] == q[1]:
        rel = 'same'
    elif p[2] == q[1]:
        rel = 'opp'
    else:
        return 0
    c, n = _cov()['cor'].get('|'.join((rel,) + tuple(sorted((p[0], q[0])))), (0, 0))
    return c * n / (n + 250)

def matchup_sd(A, Bt, sign):
    P = [(p, 1) for p in A] + [(p, sign) for p in Bt]
    sd = lambda p: _sd(p[0], p[3]) * (p[4] ** 0.5 if len(p) > 4 else 1)
    v = sum((sp * sq * (1 if p is q else _cor(p, q)) * sd(p) * sd(q) for p, sp in P for q, sq in P))
    return SDSCALE * math.sqrt(max(v, 0))
if __name__ == '__main__':
    wk = int(sys.argv[1]) if len(sys.argv) > 1 else 16
    r = blend(wk)
    if '--check' not in sys.argv:
        for n, v in sorted(r['players'].items(), key=lambda z: -z[1]['blend'])[:200]:
            print(f"{n:24}{v['pos']:4}{v['team']:4} sleeper {v['raw']:5.1f} -> {v['blend']:5.1f}  {v['src']}")
