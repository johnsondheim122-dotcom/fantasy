import calendar, csv, json, math, os, re, subprocess, sys, time
from statistics import NormalDist, median
B = '/tmp/pull/'
C = B + 'closing/'
sys.path.insert(0, B + 'tools')
from auto_props import A, FX, get
N = NormalDist()
CITY = {'ARI': 'arizona-cardinals', 'ATL': 'atlanta-falcons', 'BAL': 'baltimore-ravens', 'BUF': 'buffalo-bills', 'CAR': 'carolina-panthers', 'CHI': 'chicago-bears', 'CIN': 'cincinnati-bengals', 'CLE': 'cleveland-browns', 'DAL': 'dallas-cowboys', 'DEN': 'denver-broncos', 'DET': 'detroit-lions', 'GB': 'green-bay-packers', 'HOU': 'houston-texans', 'IND': 'indianapolis-colts', 'JAX': 'jacksonville-jaguars', 'KC': 'kansas-city-chiefs', 'LAC': 'los-angeles-chargers', 'LAR': 'los-angeles-rams', 'LV': 'las-vegas-raiders', 'MIA': 'miami-dolphins', 'MIN': 'minnesota-vikings', 'NE': 'new-england-patriots', 'NO': 'new-orleans-saints', 'NYG': 'new-york-giants', 'NYJ': 'new-york-jets', 'PHI': 'philadelphia-eagles', 'PIT': 'pittsburgh-steelers', 'SEA': 'seattle-seahawks', 'SF': 'san-francisco-49ers', 'TB': 'tampa-bay-buccaneers', 'TEN': 'tennessee-titans', 'WAS': 'washington-commanders'}
code = lambda t: {'la': 'LAR', 'jac': 'JAX', 'wsh': 'WAS'}.get(t.lower(), t.upper())

def average(r):
    r = sorted(((x, (b + a) / 2) for x, b, a in r if 0 < b and a < 1 and (a - b <= 0.06)))
    if len(r) < 5:
        return None
    z, p = ([], 1.0)
    for x, q in r:
        p = min(p, q)
        z.append((x, p))
    return z[0][0] - (1 - z[0][1]) * 3.5 + sum(((b - a) * (p + q) / 2 for (a, p), (b, q) in zip(z, z[1:]))) + z[-1][1] * 5

def middle(r):
    r = sorted(((x, (b + a) / 2) for x, b, a in r if 0 < b and a < 1 and (a - b <= 0.06)))
    for (x, p), (y, q) in zip(r, r[1:]):
        if p >= 0.5 >= q and p > q:
            return x + (p - 0.5) / (p - q) * (y - x)
    return None

def games(wk):
    out = []
    for g in get(f'https://api.sleeper.app/scores/nfl/regular/2026/{wk}?t={time.time():.0f}') or []:
        m = g.get('metadata') or {}
        q = int(m.get('quarter_num') or 0)
        if g.get('status') in ('complete', 'pre_game') or not (q or m.get('is_in_progress')):
            continue
        a, _, b = (m.get('time_remaining') or '15:00').partition(':')
        x = 0.04 if m.get('is_overtime') or q > 4 else max(0.03, ((4 - max(q, 1)) * 900 + int(a or 0) * 60 + int(b or 0)) / 3600)
        t = [FX.get(m[k], m[k]) for k in ('away_team', 'home_team')]
        out.append((t[0], t[1], round(x, 4), int(m.get('away_score') or 0), int(m.get('home_score') or 0)))
    return out

def polymarket():
    out = {}
    for e in get('https://gamma-api.polymarket.com/events?series_slug=nfl-2026&live=true&limit=50') or []:
        s = e['slug'].split('-')
        if len(s) != 6:
            continue
        a, h, S, T = (code(s[1]), code(s[2]), [], [])
        nm = e['title'].split(' vs. ')
        for m in e['markets']:
            b, k = (m.get('bestBid'), m.get('bestAsk'))
            if b is None or k is None or m.get('line') is None:
                continue
            if m.get('sportsMarketType') == 'totals':
                T.append((float(m['line']), b, k))
            elif m.get('sportsMarketType') == 'spreads':
                home = json.loads(m['outcomes'])[0] == nm[-1]
                x = -float(m['line'])
                S.append((x, b, k) if home else (-x, 1 - k, 1 - b))
        M, t = (middle(S), average(T))
        z = re.fullmatch('(\\d+)-(\\d+)', e.get('score') or '')
        if M is not None and t is not None and z:
            out[a, h] = (M, t, int(z[1]), int(z[2]))
    return out

def kalshi(G):
    J = lambda t: {'JAX': 'JAC'}.get(t, t)
    K, now, out = ({}, time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), {})
    for s in ('KXNFLTOTAL', 'KXNFLSPREAD'):
        for m in get(f'{A}markets?series_ticker={s}&status=open&limit=1000').get('markets') or []:
            if m['close_time'] > now:
                x = re.search('(\\d+)\\+', m['title']) if s == 'KXNFLTOTAL' else None
                K.setdefault((s, m['event_ticker'].split('-')[1][7:]), []).append((m['ticker'].split('-')[-1], float(m.get('floor_strike') or (x and int(x[1]) - 0.5) or 0), float(m.get('yes_bid_dollars') or 0), float(m.get('yes_ask_dollars') or 0)))
        time.sleep(0.4)
    for a, h, *_ in G:
        t = average([(x, b, k) for _, x, b, k in K.get(('KXNFLTOTAL', J(a) + J(h)), [])])
        M = middle([(x, b, k) if n.startswith(J(h)) else (-x, 1 - k, 1 - b) for n, x, b, k in K.get(('KXNFLSPREAD', J(a) + J(h)), [])])
        if t is not None and M is not None:
            out[a, h] = (M, t)
    return out

def books(G):
    f, out = (C + 'live_books.json', {})
    try:
        old = time.time() - os.path.getmtime(f)
    except OSError:
        old = 1000000000.0
    imp = lambda c: 100 / (c + 100) if c > 0 else -c / (100 - c)
    if old < 240:
        try:
            D = json.load(open(f))
        except Exception:
            D = {}
        for a, h, l, *_ in G:
            by, sd = ({}, 13.5 * math.sqrt(l))
            for t, bk, ln, c, at in D.get(f'{CITY[a]}-vs-{CITY[h]}', []):
                if time.time() - calendar.timegm(time.strptime(at[:19], '%Y-%m-%d %H:%M:%S')) < 900:
                    by.setdefault(bk, {})[{'LA': 'LAR', 'JAC': 'JAX', 'WSH': 'WAS'}.get(t, t)] = (float(ln), imp(c))
            for bk, z in by.items():
                if {a, h, 'O', 'U'} <= set(z):
                    p, o = (z[h][1] / (z[h][1] + z[a][1]), z['O'][1] / (z['O'][1] + z['U'][1]))
                    if 0.3 < p < 0.7 and 0.3 < o < 0.7:
                        out.setdefault((a, h), []).append((-z[h][0] + sd * N.inv_cdf(p), z['O'][0] + sd * N.inv_cdf(o)))
    if old > 75 and (not os.path.exists(f + '.on')) or (os.path.exists(f + '.on') and time.time() - os.path.getmtime(f + '.on') > 90):
        open(f + '.on', 'w').write('')
        s = json.dumps([f'{CITY[a]}-vs-{CITY[h]}' for a, h, *_ in G])
        subprocess.Popen(['bash', '-c', f"echo '{s}' | timeout 80 node {B}tools/auto_lines.js > {f}.new; test $(wc -c < {f}.new) -gt 50 && mv {f}.new {f}; rm -f {f}.on"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return out

def run(wk):
    G = games(wk)
    if not G:
        return None
    try:
        P = polymarket()
    except Exception:
        P = {}
    K, BK, T, n = (kalshi(G), books(G), {}, {})
    for a, h, l, sa, sh in G:
        z = []
        if (a, h) in P:
            M, t, pa, ph = P[a, h]
            z += [(M - (ph - pa), t - ph - pa)] * 3
        if (a, h) in K:
            z += [(K[a, h][0] - (sh - sa), K[a, h][1] - sh - sa)] * 2
        z += [(M - (sh - sa), t - sh - sa) for M, t in BK.get((a, h), [])]
        if z:
            d, t = (median((q[0] for q in z)), max(0, median((q[1] for q in z))))
            T[h], T[a] = ([round(max(0, (t + d) / 2), 2), l], [round(max(0, (t - d) / 2), 2), l])
            n[f'{a}@{h}'] = [int((a, h) in P), int((a, h) in K), len(BK.get((a, h), []))]
    return {'at': int(time.time()), 't': T, 'n': n} if T else None

def implied(wk):
    import odds_graph as og
    o = {}
    for r in csv.DictReader(open(og.grab('https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv', '/tmp/nfv/games_blend.csv', 24))):
        if r['season'] == '2026' and r['week'] == str(wk) and r['total_line'] and r['spread_line']:
            t, s = (float(r['total_line']), float(r['spread_line']))
            o[og.T(r['home_team'])], o[og.T(r['away_team'])] = (round((t + s) / 2, 1), round((t - s) / 2, 1))
    return o
if __name__ == '__main__':
    wk, t = (int(sys.argv[1]) if len(sys.argv) > 1 else 16, time.time())
    G = games(wk)
    print(G, '\npolymarket', polymarket(), '\nkalshi', kalshi(G), '\nbooks', books(G))
    print(run(wk), round(time.time() - t, 1), 's\n', implied(wk))
