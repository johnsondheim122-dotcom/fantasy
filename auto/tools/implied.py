import csv, datetime as dt, glob, json, os, sys, time, urllib.request
from statistics import NormalDist
B = '/tmp/pull/'
C = B + 'closing/'
ET = dt.timezone(dt.timedelta(hours=-5))
FIX = {'LA': 'LAR', 'JAC': 'JAX', 'WSH': 'WAS'}
CODES = {'LAR': ('LAR', 'LA'), 'JAX': ('JAC', 'JAX'), 'WAS': ('WAS', 'WSH')}
N = NormalDist()

def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(4 * (i + 1))

def fetch(url, path, hours, least=1, timeout=60):
    good = lambda p: os.path.exists(p) and os.path.getsize(p) >= least
    if good(path) and time.time() - os.path.getmtime(path) <= hours * 3600:
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    spare = B + 'closing/' + os.path.basename(path)
    for i in range(3):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                b = r.read()
            if len(b) < least:
                raise ValueError(f'only {len(b)} bytes')
            for p in (path, spare) if path == GAMES else (path,):
                with open(p + '.new', 'wb') as g:
                    g.write(b)
                os.replace(p + '.new', p)
            return path
        except Exception as e:
            err = e
            if getattr(e, 'code', 0) in (401, 403, 404, 410):
                break
            time.sleep(2 * (i + 1))
    for p in (path, spare):
        if good(p):
            print(f'{os.path.basename(path)}: {str(err)[:60]}, the last good copy is used')
            return p
    raise err
GAMES = '/tmp/nfv/games_blend.csv'
games = lambda hours=6: fetch('https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv', GAMES, hours, 500000)

def schedule(week):
    p = games()
    out = []
    for r in csv.DictReader(open(p)):
        if r['season'] == '2026' and r['game_type'] == 'REG' and (r['week'] == str(week)):
            k = dt.datetime.fromisoformat(f"{r['gameday']}T{r['gametime'] or '13:00'}:00").replace(tzinfo=ET)
            out.append((FIX.get(r['away_team'], r['away_team']), FIX.get(r['home_team'], r['home_team']), k))
    return sorted(out, key=lambda g: g[2])

def ladder(series):
    out, cur = ([], '')
    while True:
        r = get(f'https://api.elections.kalshi.com/trade-api/v2/markets?series_ticker={series}&status=open&limit=1000' + (f'&cursor={cur}' if cur else ''))
        out += r.get('markets') or []
        cur = r.get('cursor')
        if not cur:
            return out
        time.sleep(1)

def mid(m):
    b, a = (float(m.get('yes_bid_dollars') or 0), float(m.get('yes_ask_dollars') or 0))
    return (a + b) / 2 if a > 0 and a - b <= 0.2 else None

def half(pts):
    pts = sorted(pts)
    for (l1, p1), (l2, p2) in zip(pts, pts[1:]):
        if (p1 - 0.5) * (p2 - 0.5) <= 0 and p1 != p2:
            return l1 + (p1 - 0.5) * (l2 - l1) / (p1 - p2)
    return min(pts, key=lambda z: abs(z[1] - 0.5))[0] if pts else None

def tickers(a, h, k):
    return [k.strftime('%y%b%d').upper() + x + y for x in CODES.get(a, (a,)) for y in CODES.get(h, (h,))]

def is_final(a, h, k):
    for e in tickers(a, h, k):
        try:
            m = get(f'https://api.elections.kalshi.com/trade-api/v2/markets?event_ticker=KXNFLGAME-{e}', 4).get('markets') or []
        except Exception as x:
            print(f'WARNING could not check whether {a}@{h} is final ({str(x)[:50]})')
            return False
        if m:
            return all((q.get('result') in ('yes', 'no') for q in m))
    return False

def kalshi(games):
    G, S, T = (ladder('KXNFLGAME'), ladder('KXNFLSPREAD'), ladder('KXNFLTOTAL'))
    out = {}
    for a, h, k in games:
        e = tickers(a, h, k)
        pick = lambda M: [m for m in M if m['event_ticker'].split('-')[1] in e and mid(m) is not None]
        tot = half([(m['floor_strike'], mid(m)) for m in pick(T)])
        ml = {FIX.get(m['ticker'].split('-')[2], m['ticker'].split('-')[2]): mid(m) for m in pick(G)}
        if tot is None or not (a in ml and h in ml):
            continue
        pa = ml[a] / (ml[a] + ml[h])
        mg = {}
        for t in (a, h):
            L = [(m['floor_strike'], mid(m)) for m in pick(S) if m['ticker'].split('-')[2].rstrip('0123456789') in CODES.get(t, (t,))]
            if L:
                mg[t] = half(L + [(0, ml[t])])
        if mg:
            t = max(mg, key=mg.get)
            margin = mg[t] if t == a else -mg[t]
        else:
            margin = 13.5 * N.inv_cdf(pa)
        out[f'{a}@{h}'] = ((tot + margin) / 2, (tot - margin) / 2)
    return out
WT = {'BettingPros': 1.5, 'OG': 0.5}

def money(week, now):
    fresh = lambda f: os.path.exists(f) and time.time() - os.path.getmtime(f) < 20 * 3600
    f = C + f'public_wk{week}.json'
    S, out = (json.load(open(f))['src'] if fresh(f) else {}, {})
    e = lambda g: 0 if abs(g) <= 10 else max(-0.5, min(0.5, (abs(g) - 10) * 0.025 * (1 if g > 0 else -1)))
    for g in {g for v in S.values() for g in v}:
        r = [v[g] for v in S.values() if g in v and None not in v[g]]
        if r:
            out[g] = tuple((e(sum((x[i + 1] - x[i] for x in r)) / len(r)) for i in (0, 2)))
    f = C + f'vsin_wk{week}.json'
    for x in json.load(open(f))['rows'] if fresh(f) else []:
        a, h = x['game'].split('@')
        z = {'pick': 0.1}.get(x['kind'], 0) * (1 if x['way'] == 'up' else -1)
        if z and x['who'] in (a, h, 'total'):
            s, t = out.get(x['game'], (0, 0))
            s, t = (s, t + z) if x['who'] == 'total' else (s + (z if x['who'] == a else -z), t)
            out[x['game']] = tuple((max(-0.5, min(0.5, v)) for v in (s, t)))
    return out

def newest(pattern):
    f = sorted(glob.glob(C + pattern), key=os.path.getmtime)
    return (f[-1], (time.time() - os.path.getmtime(f[-1])) / 3600) if f else (None, None)

def implied(week, now=None, write=True):
    now = now or dt.datetime.now(ET)
    games, warn = (schedule(week), [])
    out_f = C + f'w{week}_inputs/implied{week}.json'
    old = json.load(open(out_f)) if os.path.exists(out_f) else {}
    ahead = [g for g in games if g[2] > now]
    src = {}
    if ahead:
        try:
            src['Kalshi'] = kalshi(ahead)
        except Exception as e:
            warn.append(f'Kalshi game lines failed ({str(e)[:60]})')
        f, h = newest(f'polymarket_wk{week}_*.txt')
        if f:
            src['Polymarket'] = {r.split()[0]: (float(r.split()[1]), float(r.split()[2])) for r in open(f) if len(r.split()) == 3}
            if h > 20:
                warn.append(f'Polymarket game lines are {h:.0f} hours old')
        else:
            warn.append('Polymarket game lines MISSING')
        f, h = newest(f'books_wk{week}_*.json')
        if f:
            src['BettingPros'] = {k: ((t - s) / 2, (t + s) / 2) for k, (s, t) in json.load(open(f))['games'].items()}
            if h > 20:
                warn.append(f'BettingPros game lines are {h:.0f} hours old')
        else:
            warn.append('BettingPros game lines MISSING')
        og = {}
        for f in glob.glob(C + f'og_wk{week}_*.json'):
            if time.time() - os.path.getmtime(f) < 20 * 3600:
                og.update({k: tuple(v) for k, v in json.load(open(f))['games'].items()})
        if og:
            src['OG'] = og
    out, none, pub, said = (dict(old), [], money(week, now), [])
    for a, h, k in ahead:
        g = f'{a}@{h}'
        v = {n: s[g] for n, s in src.items() if g in s}
        if not v:
            none.append(g)
            continue
        ds, dt_ = pub.get(g, (0, 0))
        if ds or dt_:
            said.append(f'{g}' + (f' {(a if ds > 0 else h)} {abs(ds):.2f}' if ds else '') + (f" {('over' if dt_ > 0 else 'under')} {abs(dt_):.2f}" if dt_ else ''))
        for i, t in enumerate((a, h)):
            x = [p[i] for p in v.values()]
            out[t] = round(sum((p[i] * WT.get(n, 1) for n, p in v.items())) / sum((WT.get(n, 1) for n in v)) + (dt_ + (ds if i == 0 else -ds)) / 2, 2)
            if max(x) - min(x) >= 2.5:
                warn.append(f'{g}: sources disagree on {t}, ' + ', '.join((f'{n} {p[i]:.1f}' for n, p in v.items())))
    if none:
        warn.append('No market has a spread and total yet for ' + ', '.join(none))
    print(f'implied totals week {week}: {len(ahead)} games still to play | ' + ', '.join((f'{n} {len(s)} games' for n, s in src.items())))
    print('  ' + ' '.join((f'{a} {out.get(a, 0):.1f}@{h} {out.get(h, 0):.1f}' for a, h, _ in games)))
    if said:
        print('  money against the public, moved that way:', '; '.join(said))
    moved = {t: f'{old[t]:.1f}->{v:.1f}' for t, v in out.items() if t in old and abs(v - old[t]) >= 0.5}
    if moved:
        print('  moved half a point or more:', moved)
    print('\n'.join(('WARNING ' + w for w in warn)) or '  every source fresh')
    if write:
        os.makedirs(os.path.dirname(out_f), exist_ok=True)
        json.dump(out, open(out_f, 'w'))
    return (out, warn)
if __name__ == '__main__':
    implied(int(sys.argv[1]), write='--dry' not in sys.argv)
