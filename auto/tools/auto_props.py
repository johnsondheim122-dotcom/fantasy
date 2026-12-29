import collections, json, math, re, sys, time, urllib.request
sys.path.insert(0, '/tmp/pull/tools')
from blend import nk
A = 'https://api.elections.kalshi.com/trade-api/v2/'
SER = {'KXNFLREC': 0, 'KXNFLRECYDS': 1, 'KXNFLRSHYDS': 2, 'KXNFLTD': 3, 'KXNFLPASSYDS': 4, 'KXNFLPASSTDS': 5}
GOT = (('rec',), ('rec_yd',), ('rush_yd',), ('rec_td', 'rush_td'), ('pass_yd',), ('pass_td',))
FAIR = (0.95, 0.93, 1, 0.85, 1, 1)
FX = {'JAC': 'JAX', 'LA': 'LAR', 'WSH': 'WAS'}

def get(u):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=12) as r:
                return json.load(r)
        except Exception:
            time.sleep(0.8 * (i + 1))
    return {}

def rest(rungs, cur, k):
    r = sorted(((x, (b + a) / 2) for x, b, a in rungs if x > cur and a > 0 and (a - b <= 0.15)))
    if k in (3, 5):
        return sum((q for _, q in r)) if r else None
    z, p = ([], 0.995)
    for x, q in r:
        p = min(p, q)
        if p < 0.03:
            break
        z.append((x - cur - (0.5 if k == 0 else 0), p))
    if not z:
        return None
    if len(z) == 1:
        x, q = z[0]
        return x / -math.log(min(0.985, q)) if q > 0.08 else None
    (x1, s1), (x2, s2) = z[:2]
    s0 = min(0.99, s1 * (s1 / s2) ** (x1 / (x2 - x1))) if s2 < s1 else s1
    s = x1 * (s0 + s1) / 2 + sum(((b - a) * (p + q) / 2 for (a, p), (b, q) in zip(z, z[1:])))
    (a, p), (b, q) = z[-2:]
    return s + q * min((b - a) / math.log(p / q) if q < p else b - a, 1.5 * b / max(1, -math.log(q)))

def clock(wk):
    left, codes = ({}, [])
    for g in get(f'https://api.sleeper.app/scores/nfl/regular/2026/{wk}?t={time.time():.0f}') or []:
        m = g.get('metadata') or {}
        q = int(m.get('quarter_num') or 0)
        if g.get('status') in ('complete', 'pre_game') or not (q or m.get('is_in_progress')):
            continue
        a, _, b = (m.get('time_remaining') or '15:00').partition(':')
        x = 0.04 if m.get('is_overtime') or q > 4 else max(0.03, ((4 - max(q, 1)) * 900 + int(a or 0) * 60 + int(b or 0)) / 3600)
        t = [FX.get(m[k], m[k]) for k in ('away_team', 'home_team')]
        left[t[0]] = left[t[1]] = round(x, 4)
        codes.append(''.join(({'JAX': 'JAC'}.get(z, z) for z in t)))
    return (left, codes)

def run(wk):
    left, codes = clock(wk)
    if not left:
        return None
    P = '&'.join((f'position[]={p}' for p in ('QB', 'RB', 'WR', 'TE')))
    who = {}
    for x in get(f'https://api.sleeper.app/stats/nfl/2026/{wk}?season_type=regular&{P}&t={time.time():.0f}') or []:
        p, s = (x.get('player') or {}, x.get('stats') or {})
        if FX.get(x.get('team'), x.get('team')) in left:
            n = f"{p.get('first_name')} {p.get('last_name')}".strip()
            who[nk(n)] = (n, [sum((float(s.get(k) or 0) for k in ks)) for ks in GOT])
    lad, now = (collections.defaultdict(list), time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    for s, k in SER.items():
        cur = ''
        while True:
            r = get(f'{A}markets?series_ticker={s}&status=open&limit=1000' + (f'&cursor={cur}' if cur else ''))
            for m in r.get('markets') or []:
                if m['close_time'] > now and m['event_ticker'].split('-')[1][7:] in codes:
                    t = re.search(': (\\d+)\\+', m['title'])
                    lad[nk(m['title'].split(':')[0]), k].append((float(t.group(1)) if t else float(m.get('floor_strike') or 0) + 0.5, float(m.get('yes_bid_dollars') or 0), float(m.get('yes_ask_dollars') or 0)))
            cur = r.get('cursor')
            if not cur:
                break
        time.sleep(0.4)
    out = {}
    for (n, k), r in lad.items():
        if n in who:
            v = rest(r, who[n][1][k], k)
            if v is not None:
                out.setdefault(who[n][0], [None] * 6)[k] = round(v * FAIR[k], 2)
    return {'at': int(time.time()), 'g': left, 'p': out} if out else None
if __name__ == '__main__':
    t = time.time()
    r = run(int(sys.argv[1]) if len(sys.argv) > 1 else 16)
    print(round(time.time() - t, 1), 's', r and r['g'])
    for n, v in sorted(((r or {}).get('p') or {}).items(), key=lambda q: -sum((a * b for a, b in zip([x or 0 for x in q[1]], (1, 0.1, 0.1, 6, 0.04, 4))))):
        print(n, v, round(sum((a * b for a, b in zip([x or 0 for x in v], (1, 0.1, 0.1, 6, 0.04, 4)))), 1))
