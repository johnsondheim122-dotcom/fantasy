import collections, csv, datetime as dt, gzip, itertools, json, math, os, re, sys, time, urllib.request
sys.path.insert(0, '/tmp/pull/tools')
import blend
from statistics import NormalDist
N = NormalDist()
B = '/tmp/pull/'
LG = '1388202906267680768'
NAMES = {1: 'Jaz', 2: 'Ivan', 3: 'Teddy', 4: 'Conner', 5: 'Nate', 6: 'Matt', 7: 'Alex', 8: 'Omar', 9: 'Chris', 10: 'Sonds'}
FIX = {'LA': 'LAR', 'JAC': 'JAX', 'WSH': 'WAS'}
ET = dt.timezone(dt.timedelta(hours=-5))
STEP = 600
HOLD = 0.0225
T = lambda t: FIX.get(t, t)
num = lambda v: float(v) if v not in ('', None, 'NA') else 0.0

def get(u):
    for i in range(5):
        try:
            with urllib.request.urlopen(u, timeout=90) as r:
                return json.load(r)
        except Exception:
            if i == 4:
                raise
            time.sleep(3 * (i + 1))

def grab(url, path, hours=2):
    return blend._implied.fetch(url, path, hours, 500000 if path == blend._implied.GAMES else 1, 120)

def ts(s):
    return dt.datetime.fromisoformat(re.sub('\\.\\d+', '', s).replace('Z', '+00:00')).timestamp()

def tier(pa):
    for lim, v in ((0, 10), (6, 7), (13, 4), (20, 1), (27, 0), (34, -1)):
        if pa <= lim:
            return v
    return -4

def exp_tier(pa, mu, share):
    if share <= 0:
        return tier(pa)
    m, s = (mu * share, max(1.5, 9.5 * math.sqrt(share)))
    tot = w = 0
    for k in range(0, 61):
        q = N.cdf((k + 0.5 - m) / s) - (N.cdf((k - 0.5 - m) / s) if k else 0)
        tot += q * tier(pa + k)
        w += q
    return tot / w

def clean(w):
    return w or 'Repriced'
PLAY = {'two': (2, '2-point conversion'), 'ret': (6, 'return TD'), 'int': (3, 'interception'), 'fl': (4, 'lost fumble'), 'xp': (1, 'extra point'), 'fgx': (2, 'missed field goal'), 'xpx': (2, 'missed extra point'), 'sk': (1, 'sack'), 'di': (2, 'interception'), 'fr': (2, 'fumble recovery'), 'ff': (1, 'forced fumble'), 'saf': (2, 'safety'), 'blk': (2, 'blocked kick'), 'dtd': (6, 'defensive TD')}

def say(facts):
    by, out = (collections.defaultdict(list), [])
    for k, y in facts:
        by[k].append(y)
    for k, v, yd, txt in (('rtd', 6, 0.1, 'TD run'), ('ctd', 7, 0.1, 'TD catch'), ('ptd', 4, 0.04, 'TD pass')):
        out += [(v + yd * y, f'{y:.0f}-yd {txt}') for y in by[k]]
    for k, v, yd, one, more in (('c', 1, 0.1, 'catch', 'catches'), ('r', 0, 0.1, 'run', 'runs')):
        n, y = (len(by[k]), sum(by[k]))
        if n:
            out.append((v * n + yd * y, f'{y:.0f}-yd {one}' if n == 1 else f'{n} {more}, {y:.0f} yds'))
    if by['py']:
        out.append((0.04 * sum(by['py']), f"{sum(by['py']):.0f} passing yds"))
    if by['fg']:
        out.append((4 * len(by['fg']), f"{by['fg'][0]:.0f}-yd field goal" if len(by['fg']) == 1 else f"{len(by['fg'])} field goals"))
    for k, (v, txt) in PLAY.items():
        n = len(by[k])
        if n:
            out.append((v * n, txt if n == 1 else f'{n} ' + (txt[:-1] + 'ies' if txt.endswith('y') else txt + 's')))
    if by['pt']:
        out.append((3, f"{by['pt'][-1]:.0f} points allowed so far"))
    if by['pa']:
        out.append((3, f"allowed {sum(by['pa']):.0f} points"))
    out.sort(key=lambda x: -x[0])
    return ' + '.join((x[1] for x in out[:2]))

def parts(s):
    v = lambda k: max(0.0, float((s or {}).get(k) or 0))
    a = [v('rec') + 0.1 * v('rec_yd') + 6 * v('rec_td'), 0.1 * v('rush_yd') + 6 * v('rush_td'), 0.04 * v('pass_yd') + 4 * v('pass_td')]
    return [x / sum(a) for x in a] if sum(a) > 1 else None
SCRIPT = None

def script(sh, l, d):
    global SCRIPT
    if SCRIPT is None:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cov_2026.json')) as f:
            SCRIPT = json.load(f).get('script') or {}
    if not SCRIPT or not sh or (not 0 < l < 1):
        return 1.0
    return sh[0] * table('rec', l, d) + sh[1] * table('rush', l, d) + sh[2] * table('pass', l, d)

def table(w, l, d):
    script([1, 0, 0], 1, 0)
    if not SCRIPT.get(w) or not 0 < l < 1:
        return 1.0
    T, X, L = (SCRIPT[w], SCRIPT['d'], SCRIPT['l'])
    z = max(X[0], min(X[-1], d))
    j = max((i for i in range(len(X) - 1) if X[i] <= z))
    u = (z - X[j]) / (X[j + 1] - X[j])
    g = lambda r: r[j] * (1 - u) + r[j + 1] * u
    if l >= L[0]:
        return 1 + (g(T[0]) - 1) * (1 - l) / (1 - L[0])
    if l <= L[-1]:
        return g(T[-1])
    k = max((i for i in range(len(L) - 1) if L[i] >= l))
    v = (L[k] - l) / (L[k] - L[k + 1])
    return g(T[k]) * (1 - v) + g(T[k + 1]) * v

def pieces(s):
    v = lambda k: max(0.0, float((s or {}).get(k) or 0))
    a = [v('rec'), 0.1 * v('rec_yd'), 0.1 * v('rush_yd'), 6 * (v('rec_td') + v('rush_td')), 0.04 * v('pass_yd'), 4 * v('pass_td')]
    return [x / sum(a) for x in a] if sum(a) > 1 else None
LOG = {}

def prop_log(wk):
    if wk not in LOG:
        LOG[wk] = []
        try:
            f = B + 'closing/lp_log.json'
            z = json.load(open(f)) if os.path.exists(f) else get('https://raw.githubusercontent.com/johnsondheim122-dotcom/fantasy/refs/heads/feed/lp.json')
            LOG[wk] = z['log'] if z.get('wk') == wk else []
        except Exception:
            pass
    return LOG[wk]

def line_rest(tm, t, r, wk):
    q = next((q for q in reversed(prop_log(wk)) if q[0] <= t + 90), None)
    a = q[3].get(tm) if q and len(q) > 3 and (q[0] >= t - 420) else None
    return a[0] * min(1.2, r / a[1]) if a and a[1] and (0 < r < 1) else None

def line_more(tm, own, t, r, d, wk):
    m = line_rest(tm, t, r, wk)
    return 1.0 if m is None else max(0.5, min(1.8, m / max(0.5, own * r * table('opp', r, -d))))

def late(x, t, r, d, wk):
    return line_more(x['tm'], x['own'], t, r, d, wk) ** (0.5 * min(1, (0.4 - r) / 0.15)) if x['ps'] in ('RB', 'WR', 'TE') and 0 < r < 0.4 else 1.0

def live_props(x, t, r, d, wk):
    if not x['e'] or not 0.03 < r < 1:
        return 0.0
    q = next((q for q in reversed(prop_log(wk)) if q[0] <= t + 90), None)
    a, l0 = (q[2].get(x['n']), q[1].get(x['tm'])) if q and q[0] >= t - 420 else (None, None)
    if not a or not l0:
        return 0.0
    y = sum((w * v for w, v in zip((1, 0.1, 0.1, 6, 0.04, 4), a) if v is not None))
    own = sum((e for e, v in zip(x['e'], a) if v is not None))
    s = script(x['sh'], r, d) * late(x, t, r, d, wk)
    return 0.0 if own < 0.25 else max(-r * s * x['mu'], -3.0, min(3.0, 0.35 * (y * min(1.2, r / l0) - r * s * x['mu'] * own)))

def shares(f, a0, a1):
    n, out = (len(a0), [0.0] * len(a0))
    perms = list(itertools.permutations(range(n)))
    for o in perms:
        cur, last = (list(a0), f(*a0))
        for i in o:
            cur[i] = a1[i]
            v = f(*cur)
            out[i] += (v - last) / len(perms)
            last = v
    return out

def extra_games(wk, have):
    import cbs_plays
    out = {}
    for r in csv.DictReader(open(grab('https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv', '/tmp/nfv/games_blend.csv', 24))):
        if r['season'] != '2026' or r['week'] != str(wk) or r['game_id'] in have or (not r['gametime']):
            continue
        kick = dt.datetime.fromisoformat(f"{r['gameday']}T{r['gametime']}:00").replace(tzinfo=ET)
        if kick.timestamp() > time.time():
            continue
        try:
            rows = cbs_plays.rows(r['away_team'], r['home_team'], r['gameday'], kick.timestamp(), wk)
        except Exception as e:
            print(f"WARNING {r['game_id']}: no plays from CBS either ({e})")
            continue
        if rows:
            out[r['game_id']] = rows
            print(f"{r['game_id']}: {len(rows)} plays from CBS, nflverse doesn't have it yet")
    return out
GOOD = re.compile('cleared|projection up|full practice|activated|expected to play')
BAD = re.compile('ruled out|questionable|limited|projection down|doubtful|missed practice')

def reason(rows, rose):
    for z, n, w, *_ in rows:
        up = bool(GOOD.search(w))
        if not (up or BAD.search(w)) or up != ((z == 0) == rose):
            continue
        s = '’' if n.endswith('s') else '’s'
        out = re.match('(\\w+ QB \\w+) ruled out', w)
        return f'{out[1]} is out, which hurts {n}.' if out else f'{n} is cleared to play.' if w.startswith('injury tag cleared') else f'{n} is questionable.' if w.startswith('questionable') else f'{n} was {w}.' if w.startswith('limited') else f"{n}{s} projection {('went up' if up else 'dropped')}." if w.startswith('projection') else f"{n} {re.split('[,(]', w)[0].strip()}."
    return ''

def main():
    wk = int(sys.argv[1])
    dry = '--dry' in sys.argv
    pbp = os.environ.get('SB_PBP') or grab('https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_2026.csv.gz', '/tmp/pbp/play_by_play_2026.csv.gz', 0.5)
    ros = grab('https://github.com/nflverse/nflverse-data/releases/download/weekly_rosters/roster_weekly_2026.csv', '/tmp/pbp/rosters.csv', 24)
    nk = lambda s: ' '.join((w for w in re.sub('[^a-z ]', '', (s or '').lower()).split() if w not in ('jr', 'sr', 'ii', 'iii', 'iv')))
    S, BY = ({}, collections.defaultdict(set))
    for r in csv.DictReader(open(ros)):
        if r['gsis_id']:
            BY[nk(r['full_name'])].add(r['gsis_id'])
            if r['sleeper_id']:
                S[r['sleeper_id']] = r['gsis_id']
    pl = get('https://api.sleeper.app/v1/players/nfl')
    mts = get(f'https://api.sleeper.app/v1/league/{LG}/matchups/{wk}?t={time.time():.0f}')
    pos = '&'.join((f'position[]={p}' for p in ('QB', 'RB', 'WR', 'TE', 'K', 'DEF')))
    raw = {x['player_id']: x.get('stats') or {} for x in get(f'https://api.sleeper.app/projections/nfl/2026/{wk}?season_type=regular&{pos}')}
    proj = {i: s.get('pts_ppr') or 0 for i, s in raw.items()}
    G = collections.OrderedDict()
    with gzip.open(pbp, 'rt') as f:
        for r in csv.DictReader(f):
            if r['week'] == str(wk) and r['season_type'] == 'REG':
                G.setdefault(r['game_id'], []).append(r)
    for gid, rows in extra_games(wk, set(G)).items():
        G[gid] = rows
    games, OF = ([], {})
    for gid, rows in G.items():
        last = None
        for r in rows:
            last = ts(r['time_of_day']) if r['time_of_day'] else last
            r['_t'] = last
        first = next((r['_t'] for r in rows if r['_t']))
        for r in rows:
            r['_t'] = r['_t'] or first
        g = {'id': gid, 'rows': rows, 'start': first, 'end': rows[-1]['_t'], 'a': T(rows[0]['away_team']), 'h': T(rows[0]['home_team']), 'done': any(('END GAME' in (r['desc'] or '') for r in rows[-3:])), 'tot': num(rows[0]['total_line']), 'sp': num(rows[0]['spread_line'])}
        g['clock'] = [(r['_t'], num(r['game_seconds_remaining']) / 3600 if r['qtr'] in ('1', '2', '3', '4') else 0.0) for r in rows]
        if g['done']:
            g['clock'].append((g['end'] + 60, 0.0))
        games.append(g)
        OF[g['a']] = OF[g['h']] = g

    def share(team, t):
        g = OF.get(team)
        if not g or t < g['start']:
            return 1.0
        v = 1.0
        for a, s in g['clock']:
            if a > t:
                break
            v = s
        return max(0.0, v)

    def offense(gid, r):
        p, f = (0.0, [])
        if r['two_point_attempt'] == '1':
            if r['two_point_conv_result'] == 'success' and gid in (r['passer_player_id'], r['receiver_player_id'], r['rusher_player_id']):
                return (2.0, [('two', 0)])
            return (0.0, [])
        mine = r['td_player_id'] == gid
        if r['passer_player_id'] == gid:
            if r['complete_pass'] == '1':
                y = num(r['passing_yards'])
                p += 0.04 * y
                if r['pass_touchdown'] == '1':
                    p += 4
                f.append(('ptd' if r['pass_touchdown'] == '1' else 'py', y))
            if r['interception'] == '1':
                p -= 1
                f.append(('int', 0))
        if r['receiver_player_id'] == gid and r['complete_pass'] == '1':
            y, td = (num(r['receiving_yards']), r['pass_touchdown'] == '1' and mine)
            p += 1 + 0.1 * y + (6 if td else 0)
            f.append(('ctd' if td else 'c', y))
        if r['rusher_player_id'] == gid and r['rush_attempt'] == '1':
            y, td = (num(r['rushing_yards']), r['rush_touchdown'] == '1' and mine)
            p += 0.1 * y + (6 if td else 0)
            f.append(('rtd' if td else 'r', y))
        for who_, yds in (('lateral_receiver_player_id', 'lateral_receiving_yards'), ('lateral_rusher_player_id', 'lateral_rushing_yards')):
            if r[who_] == gid:
                y = num(r[yds])
                p += 0.1 * y + (6 if mine else 0)
                f.append(('rtd' if mine else 'r', y))
        if r['fumble_lost'] == '1' and gid in (r['fumbled_1_player_id'], r['fumbled_2_player_id']):
            p -= 2
            f.append(('fl', 0))
        if mine and r['touchdown'] == '1' and (r['punt_attempt'] == '1' or r['kickoff_attempt'] == '1'):
            p += 6
            f.append(('ret', 0))
        if r['kicker_player_id'] == gid:
            d = num(r['kick_distance'])
            if r['field_goal_result'] == 'made':
                p += 3 if d < 40 else 4 if d < 50 else 5 if d < 60 else 6
                f.append(('fg', d))
            elif r['field_goal_result'] in ('missed', 'blocked'):
                p -= 1
                f.append(('fgx', 0))
            if r['extra_point_result'] == 'good':
                p += 1
                f.append(('xp', 0))
            elif r['extra_point_result'] in ('failed', 'blocked'):
                p -= 1
                f.append(('xpx', 0))
        return (p, f)

    def defense(tm, r):
        p, f = (0.0, [])
        d, o, td = (T(r['defteam']), T(r['posteam']), T(r['td_team']))
        kick = r['punt_attempt'] == '1' or r['kickoff_attempt'] == '1' or r['field_goal_attempt'] == '1' or (r['extra_point_attempt'] == '1')
        if d == tm:
            if r['sack'] == '1':
                p += 1
                f.append(('sk', 0))
            if r['interception'] == '1':
                p += 2
                f.append(('di', 0))
            if r['safety'] == '1':
                p += 2
                f.append(('saf', 0))
            if r['punt_blocked'] == '1' or r['field_goal_result'] == 'blocked' or r['extra_point_result'] == 'blocked':
                p += 2
                f.append(('blk', 0))
        for i in ('1', '2'):
            ft = T(r[f'fumbled_{i}_team'])
            if ft and ft != tm:
                got = T(r[f'fumble_recovery_{i}_team']) == tm
                if got:
                    p += 1 if kick else 2
                    f.append(('fr', 0))
                if T(r[f'forced_fumble_player_{i}_team']) == tm:
                    p += 1
                    if not got:
                        f.append(('ff', 0))
        if r['touchdown'] == '1' and td == tm and (o != tm or kick):
            p += 6
            f.append(('ret' if kick else 'dtd', 0))
        return (p, f)
    P, bad = ({}, [])
    who = {m['roster_id']: m for m in mts}
    for m in mts:
        for s in m['starters']:
            if s in P or s == '0':
                continue
            x = pl[s]
            ps = x['position']
            tm = T(s if ps == 'DEF' else x['team'])
            real = m['players_points'].get(s) or 0
            cand = [S[s]] if s in S else list(BY.get(nk(x.get('full_name')), []))
            g = next((g for g in games if g['a'] == tm or g['h'] == tm), None)
            if ps != 'DEF' and cand:
                for h in games:
                    if any((cand[0] in (r['passer_player_id'], r['receiver_player_id'], r['rusher_player_id'], r['kicker_player_id']) for r in h['rows'])):
                        g = h
                        tm = tm if tm in (h['a'], h['h']) else h['a']
                        break
            line, c, pa, ev = ([], 0.0, [], [])
            if g:
                for i, r in enumerate(g['rows']):
                    d, f = defense(tm, r) if ps == 'DEF' else offense(cand[0], r) if cand else (0, [])
                    if d or f:
                        c += d
                        line.append((r['_t'], c, d, f))
                    if ps == 'DEF':
                        pa.append((r['_t'], num(r['total_away_score']) if tm == g['h'] else num(r['total_home_score'])))
                    al = pa[-1][1] if pa else 0.0
                    if d or f or al != (ev[-1][3] if ev else 0.0):
                        ev.append((i, d, f, al))
            fin = c + (tier(pa[-1][1]) if ps == 'DEF' and pa else 0)
            gap = real - fin
            if g and g['done'] and (abs(gap) > 0.6):
                bad.append(f"{x.get('full_name') or s} rebuilt {fin:.1f} vs Sleeper {real}")
            opp = own = vs = None
            if g:
                opp = (g['tot'] + (-g['sp'] if tm == g['h'] else g['sp'])) / 2
                own, vs = (g['tot'] - opp, g['a'] if tm == g['h'] else g['h'])
            P[s] = {'n': x.get('full_name') or f"{x.get('last_name') or T(s)} defense", 'ps': ps, 'tm': tm, 'g': g, 'line': line, 'pa': pa, 'ev': ev, 'gap': gap if g and g['done'] else 0, 'mu': blend.points(x.get('full_name') or s, proj.get(s, 0), wk) if blend.data()['week'] == wk else proj.get(s, 0), 'opp': opp or 22, 'own': own or 22, 'vs': vs, 'sh': parts(raw.get(s)), 'e': pieces(raw.get(s)), 'ld': [(r['_t'], (num(r['total_home_score']) - num(r['total_away_score'])) * (1 if tm == g['h'] else -1)) for r in g['rows']] if g else []}
    print('starters rebuilt', len(P), '| gaps over 0.6:', bad or 'none')
    VAR = {'QB': 58, 'RB': 62, 'WR': 62, 'TE': 44, 'K': 20, 'DEF': 36}

    def worth(x, c, pa, r, d=0.0, t=0):
        if x['ps'] == 'DEF':
            ev0 = x['mu'] - exp_tier(0, x['opp'], 1)
            m = line_rest(x['vs'], t, r, wk) if t and x['vs'] else None
            e = c + r * ev0 * table('dev', r, d) + exp_tier(pa, m / r if m is not None else x['opp'] * table('opp', r, d), r)
        elif x['ps'] == 'K':
            e = c + r * x['mu'] * table('kick', r, d) * (line_more(x['tm'], x['own'], t, r, d, wk) ** 0.5 if t else 1)
        else:
            e = c + r * x['mu'] * script(x['sh'], r, d) * (late(x, t, r, d, wk) if t else 1)
        return e + (1 - r) * x['gap']

    def state(p, t):
        x, r = (P[p], share(P[p]['tm'], t))
        c = 0.0
        for a, v, _, _ in x['line']:
            if a > t:
                break
            c = v
        pa = 0.0
        for a, v in x['pa']:
            if a > t:
                break
            pa = v
        d = next((v for a, v in reversed(x['ld']) if a <= t), 0.0)
        return (worth(x, c, pa, r, d, t) + live_props(x, t, r, d, wk), r)

    def score(rid, t):
        tot = 0.0
        for p in who[rid]['starters']:
            if p not in P or share(P[p]['tm'], t) >= 1:
                continue
            x, r = (P[p], share(P[p]['tm'], t))
            tot += next((v for a, v, _, _ in reversed(x['line']) if a <= t), 0.0) + (1 - r) * x['gap']
            if x['ps'] == 'DEF':
                tot += tier(next((v for a, v in reversed(x['pa']) if a <= t), 0.0))
        return round(tot, 2)

    def side(rid, t):
        e = v = 0.0
        for p in who[rid]['starters']:
            if p in P:
                a, r = state(p, t)
                e += a
                v += VAR[P[p]['ps']] * r
        return (e, v)

    def did(rid, t0, t1):
        rows, got, on, fresh = ([], 0.0, 0, '')
        for p in who[rid]['starters']:
            if p not in P:
                continue
            x, now = (P[p], [z for z in P[p]['line'] if t0 < z[0] <= t1])
            v, f = (sum((z[2] for z in now)), [k for z in now for k in z[3]])
            if x['ps'] == 'DEF' and share(x['tm'], t1) < 1:
                a0, a1 = (next((y for a, y in reversed(x['pa']) if a <= t), 0.0) for t in (t0, t1))
                if share(x['tm'], t0) >= 1:
                    fresh = x['n']
                if tier(a1) != tier(a0):
                    v += tier(a1) - tier(a0)
                    f.append(('pa', a1 - a0))
            got += v
            on += share(x['tm'], t1) < 1 and share(x['tm'], t0) > 0
            if abs(v) >= 0.95:
                rows.append([v, x['n'], say(f)])
        rows.sort(key=lambda z: -z[0])
        return (rows[:3] + [z for z in rows[3:] if z[0] < 0][-1:], got, on, fresh)

    def finals(rid, x, y):
        out = [(who[rid]['players_points'].get(p) or 0, P[p]['n']) for p in who[rid]['starters'] if p in P and (g := OF.get(P[p]['tm'])) and g['done'] and (x <= g['start'] <= y)]
        return [[n, f'finished with {v:.1f}'] for v, n in sorted(out, reverse=True)[:3]]
    short = lambda v, d: int(round(v, d)) if round(v, d) == int(round(v, d)) else round(v, d)

    def clock(r):
        t = re.match('0?(\\d+:\\d\\d)', r.get('time') or '')
        return f"{('OT' if num(r['qtr']) > 4 else 'Q' + r['qtr'])} {t[1]}" if t and num(r['qtr']) else ''

    def by_play(ra, rb, x, y, fair_at):
        team = [(z, p, P[p]) for z, i in ((0, ra), (1, rb)) for p in who[i]['starters'] if p in P]
        c = {p: next((v for a, v, _, _ in reversed(q['line']) if a < x), 0.0) for _, p, q in team}
        pa = {p: next((v for a, v in reversed(q['pa']) if a < x), 0.0) for _, p, q in team}
        left = {p: share(q['tm'], x - 60) for _, p, q in team}
        lead = {p: next((v for a, v in reversed(q['ld']) if a < x), 0.0) for _, p, q in team}
        on = {p for p in left if left[p] < 1}
        todo, out = ([], {})
        for gi, g in enumerate(games):
            mine = [z for z in team if z[2]['g'] is g]
            if not mine or not x <= g['start'] <= y:
                continue
            out[g['id']] = []
            when = list(itertools.accumulate((r['_t'] for r in g['rows']), max))
            for z, p, q in mine:
                if q['ps'] == 'DEF':
                    todo.append(((when[0], gi, -1, 0, z), z, p, 0.0, [], 0.0))
                for i, d, f, al in q['ev']:
                    r = g['rows'][i]
                    first = 3 if q['ps'] == 'DEF' else 0 if any((k in ('ptd', 'py', 'int') for k, _ in f)) else 1 if any((k in ('ctd', 'c') for k, _ in f)) else 2
                    todo.append(((when[i], gi, i, first, z), z, p, d, f, al))
        now = [x]

        def chance():
            e, v = ([0.0, 0.0], 0.0)
            for z, p, q in team:
                e[z] += worth(q, c[p], pa[p], left[p], lead[p], now[0]) + live_props(q, now[0], left[p], lead[p], wk)
                v += VAR[q['ps']] * left[p]
            return fair_at(e[0], e[1], v)

        def total(z):
            return short(sum((c[p] + (tier(pa[p]) if q['ps'] == 'DEF' else 0) + (1 - left[p]) * q['gap'] for s, p, q in team if s == z and p in on)), 2)
        for (t, gi, i, _, _), z, p, d, f, al in sorted(todo, key=lambda e: e[0]):
            g, r, now[0] = (games[gi], games[gi]['rows'][max(i, 0)], t)
            for _, o, q in team:
                lead[o] = next((v for a, v in reversed(q['ld']) if a <= t), lead[o])
                if q['g'] is g:
                    left[o] = min(left[o], num(r['game_seconds_remaining']) / 3600 if r['qtr'] in ('1', '2', '3', '4') else 0.0 if num(r['qtr']) > 4 else left[o])
                    on.add(o)
                else:
                    left[o] = min(left[o], share(q['tm'], t))
                    if left[o] < 1:
                        on.add(o)
            if i < 0:
                p0 = chance()
                out[g['id']].append([clock(r), z, P[p]['n'], 'starts at 10, nothing allowed yet', tier(0), short(p0, 4), short(p0, 4), total(0), total(1), int(t)])
                continue
            v, was = (d, pa[p])
            if P[p]['ps'] == 'DEF' and tier(al) != tier(was):
                v += tier(al) - tier(was)
                f = f + [('pt', al)]
            if abs(v) < 0.005:
                c[p], pa[p] = (c[p] + d, al)
                continue
            p0 = chance()
            c[p], pa[p] = (c[p] + d, al)
            p1 = chance()
            txt = re.sub('\\ballowed 1 points', 'allowed 1 point', say(f))
            out[g['id']].append([clock(r), z, P[p]['n'], txt, short(v, 2), short(p0, 4), short(p1, 4), total(0), total(1), int(t)])
        return out
    iv = sorted(((g['start'], g['end']) for g in games))
    sched = grab('https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv', '/tmp/nfv/games_blend.csv', 24)
    n_week = sum((r['season'] == '2026' and r['week'] == str(wk) for r in csv.DictReader(open(sched))))
    KICK = {r['game_id']: f"{r['gameday']}T{r['gametime']}:00-05:00" for r in csv.DictReader(open(sched)) if r['season'] == '2026' and r['week'] == str(wk) and r['gametime']}
    week_over = len(games) == n_week and all((g['done'] for g in games))
    print(f'{len(games)} of {n_week} games have play-by-play; week over: {week_over}')
    if not games:
        print(f'WARNING no Week {wk} play-by-play posted yet, graph left as is')
        return
    win = []
    for a, b in iv:
        if win and a <= win[-1][1] + 2700:
            win[-1][1] = max(win[-1][1], b)
        else:
            win.append([a, b])
    iso = lambda t: dt.datetime.fromtimestamp(t, ET).strftime('%Y-%m-%dT%H:%M:00-05:00')
    print('game windows', [(iso(a)[5:16], iso(b)[5:16]) for a, b in win])
    SITE = os.environ.get('SB_SITE', B + 'site/lines.json')
    D = json.load(open(SITE))
    NOTES = {}
    rid = {v: k for k, v in NAMES.items()}
    fair = lambda a, b: (lambda x, y: x / (x + y))(*(-m / (100 - m) if m < 0 else 100 / (100 + m) for m in (a, b)))
    for gi, g in enumerate(D['fantasy'] + D.get('fantasy16', []) + D.get('fantasy17', [])):
        if (g.get('wk') or D['week']) != wk:
            continue
        a, b = (t['n'] for t in g['teams'])
        A, Bt = (rid[a], rid[b])
        post = {}
        MLS = []
        SD = 34.6 if wk == 15 else 33.0
        if gi < len(D['fantasy']):
            seen = {}
            for c in D['changes']:
                m = re.match(f'f{gi}([ab01]?)(ml|tot|sp|live)?$', c['id'])
                if not m or c['at'] >= '2026-12-20':
                    continue
                t, to, fr = (ts(c['at']), str(c['to']), str(c['from']))
                full = re.search("'?[OU] [\\d.]+'?,? (?:ML )?\\(?(-?\\d+|None)(?:, |/)(-?\\d+|None)", to)
                sp = re.search("\\['?([+-][\\d.]+)'?, -?\\d+\\]\\)?$", to) or re.match("\\['([+-][\\d.]+)", to)
                if m[2] == 'ml':
                    seen.setdefault(t, {})[m[1]] = int(c['to'])
                    if len(seen[t]) == 2:
                        post[t] = fair(seen[t]['0'], seen[t]['1'])
                        MLS.append((t, seen[t]['0'], seen[t]['1']))
                    if '_open' not in seen:
                        seen['_open'] = {}
                    seen['_open'].setdefault(m[1], int(c['from']))
                elif full and full[1] != 'None':
                    post[t] = fair(int(full[1]), int(full[2]))
                    MLS.append((t, int(full[1]), int(full[2])))
                elif g['teams'][0]['ml'] is None and sp and (m[1] in ('', '0', 'a')):
                    post[t] = N.cdf(-float(sp[1]) / SD)
                    seen.setdefault('_sp0', re.search('([+-][\\d.]+)', fr)[1])
            o = seen.get('_open')
            if o and len(o) == 2:
                post[ts(D['posted'])] = fair(o['0'], o['1'])
                MLS.append((ts(D['posted']), o['0'], o['1']))
            elif seen.get('_sp0'):
                post[ts(D['posted'])] = N.cdf(-float(seen['_sp0']) / SD)
        rec = [w for w in g.get('wp_posted') or g['wp'] if len(w) < 4 or w[3] == 0]
        for w in rec:
            t = ts(w[0])
            if wk == 15 and w[0] >= '2026-12-20':
                continue
            post[t] = w[1]
            if len(w) > 5 and w[4] is not None:
                MLS.append((t, w[4], w[5]))
        MLS.sort()

        def posted_ml(t):
            c = [m for m in MLS if m[0] <= t]
            return list(c[-1][1:]) if c else [None, None]
        mine_ = [P[p]['g'] for r in (A, Bt) for p in who[r]['starters'] if p in P and P[p]['g']]
        wins = [w for w in win if any((w[0] <= h['start'] <= w[1] for h in mine_))]
        inwin = lambda t: any((x <= t <= y for x, y in wins))
        TP = [(ts(z[0]), z[1]) for z in g.get('tp') or []]
        posted_tot = lambda t: next((v for u, v in reversed(TP) if u <= t), None)
        TOT = {}
        pts, more = ([], {})
        ps = sorted(post.items())
        why = {ts(w[0]): w[2] if len(w) > 2 else '' for w in rec}
        for c in D['changes']:
            if re.match(f'f{gi}([ab01]?)(ml|tot|sp|live)?$', c['id']):
                why.setdefault(ts(c['at']), c['why'])
        kept = {ts(w[0]): w[8:10] for w in rec if len(w) > 8}
        held = None
        for i, (t, p) in enumerate(ps):
            if not inwin(t):
                if held is not None and posted_ml(t) == [None, None] and (abs(p - held) < 0.004):
                    p = held
                before, held = (held, p)
                nt = NOTES.get(f'{a}|{b}', {}).get(iso(t)[5:16])
                txt = clean(why.get(t) or 'Line posted')
                if isinstance(nt, str):
                    txt, nt = (nt, None)
                elif not nt and i and (txt in ('Repriced', 'Re-checked, no changes')):
                    txt = 'Re-checked, no changes' if posted_ml(t) == posted_ml(ps[i - 1][0]) and abs(p - (ps[i - 1][1] if before is None else before)) < 0.004 else 'Small market move'
                more[t] = [nt['who']] + ([nt['proj']] if nt.get('proj') else []) if isinstance(nt, dict) else [nt] if nt else kept.get(t, [])
                if nt and (not isinstance(nt, dict)) and (before is not None):
                    was_, now_ = (posted_ml(ps[i - 1][0]), posted_ml(t))
                    if was_ != now_ or (now_ == [None, None] and p != before):
                        rose = fair(*now_) > fair(*was_) if None not in was_ + now_ else p > before
                        got = reason(nt, rose)
                        if not got:
                            more[t] = []
                        txt = got or ('Small market move' if txt == 'Repriced' else txt)
                    else:
                        txt = 'Not enough to move the line'
                w0 = next(((x, y) for x, y in reversed(wins) if y < t), None)
                if w0 and (not any((w0[1] < u < t for u, _ in ps))):
                    fin = [[0, *z] for z in finals(A, *w0)] + [[1, *z] for z in finals(Bt, *w0)]
                    if fin:
                        seen_ = {(z[0], z[1]) for z in fin}
                        more[t], txt = ([fin + [z for z in (more[t][0] if more[t] else []) if (z[0], z[1]) not in seen_ and 'finished with' not in z[2]]], f"{dt.datetime.fromtimestamp(w0[0], ET):%A}'s {('games' if sum((w0[0] <= q['start'] <= w0[1] for q in OF.values())) > 2 else 'game')} went final")
                pts.append([t, p, txt, 0] + posted_ml(t))
        chk, plays = ([], {})
        for x, y in wins:
            prev = max((q for q in pts if q[0] < x), key=lambda q: q[0], default=None)
            if not prev:
                continue
            p0 = min(0.9995, max(0.0005, prev[1]))
            (ea, va), (eb, vb) = (side(A, x - 60), side(Bt, x - 60))
            if va + vb <= 1e-06:
                continue
            vt = sum((VAR[P[p]['ps']] for r in (A, Bt) for p in who[r]['starters'] if p in P))
            k = SD * SD / vt
            sd0 = math.sqrt(max(1e-06, (va + vb) * k))
            off = N.inv_cdf(p0) * sd0 - (ea - eb)
            v0 = va + vb
            tot0 = max([z for z in TP if z[0] <= x] + [(t, v) for t, v in TOT.items() if t < x], default=(0, None))[1]
            offt = tot0 - (ea + eb) if tot0 else 0
            line = lambda ea, eb, v: math.floor(ea + eb + offt * (v / v0 if v0 else 0)) + 0.5
            grid = [x + STEP * i for i in range(int((y - x) // STEP) + 1)] + [y + 60]

            def fair_at(ea, eb, v):
                m = ea - eb + off * (v / v0 if v0 else 0)
                return (1.0 if m > 0 else 0.0) if v <= 1e-06 else N.cdf(m / math.sqrt(v * k))

            def pull(ea, eb, v):
                if v <= 1e-06:
                    return 0.0
                sd = math.sqrt(v * k)
                return N.pdf((ea - eb + off * (v / v0)) / sd) / sd
            t0, was = (x - 60, (ea, eb, v0))
            for t in grid:
                (ea, va), (eb, vb) = (side(A, t), side(Bt, t))
                now = (ea, eb, va + vb)
                p = fair_at(*now)
                part = shares(fair_at, was, now)
                per = (pull(*was) + pull(*now)) / (2 if now[2] > 1e-06 else 1)
                (ra, ga, oa, da), (rb, gb, ob, db) = (did(A, t0, t), did(Bt, t0, t))
                rows = [[sd_, n, txt, round(v, 1), round(v * per * 1000)] for sd_, r in ((0, ra), (1, rb)) for v, n, txt in r]
                more[t] = [rows, [round(ga, 1), round(gb, 1), round(part[0] * 1000), round(part[1] * 1000), oa, ob]]
                rows += [[sd_, z, 'starts at 10, nothing allowed yet'] for sd_, z in ((0, da), (1, db)) if z]
                pts.append([t, p, '', 1])
                if tot0:
                    TOT[t] = line(*now)
                t0, was = (t, now)
            plays.update(by_play(A, Bt, x, y, fair_at))
            for t, p in ps:
                if x <= t <= y:
                    near = min((q for q in pts if q[3]), key=lambda q: abs(q[0] - t))
                    chk.append(f'{iso(t)[5:16]} posted {p:.3f} vs rebuilt {near[1]:.3f}')
        pts.sort(key=lambda q: q[0])
        for q in pts:
            q += [None] * (6 - len(q)) + [score(A, q[0]), score(Bt, q[0])]
        for q in pts:
            q += more.get(q[0], [])
        for q in pts:
            v = TOT.get(q[0]) if q[3] else posted_tot(q[0])
            if v is not None:
                q += [[], None][len(q) - 8:] if len(q) < 10 else []
                q.append(v)
        last = pts[-1]
        if week_over:
            sa, sb = (who[A]['points'], who[Bt]['points'])
            last[1] = 1.0 if sa > sb else 0.0
            del last[10:]
            last[2], last[3], last[6], last[7] = (f'Final: {a} {sa:.2f}, {b} {sb:.2f}', 2, sa, sb)
        cur = g['wp'][-1]
        if not week_over and cur[3] == 1 and (not (len(cur) > 9 and cur[9] and (len(cur[9]) == 6))) and (last[3] == 1):
            pts.append([max(last[0] + 60, ts(cur[0]))] + cur[1:])
            last = pts[-1]
        nxt = [(iso(q[0])[5:16], round(pts[i - 1][1], 3), '->', round(q[1], 3)) for i, q in enumerate(pts) if i and (not q[3]) and pts[i - 1][3]]
        print(f'{a} vs {b}: {len(pts)} points, first {iso(pts[0][0])[5:16]}, last {iso(last[0])[5:16]} = {last[1]}')
        for z in range(1, len(pts)):
            if any((pts[z][k] < pts[z - 1][k] - 9 for k in (6, 7))):
                print('   CHECK score drops at', iso(pts[z][0])[5:16], pts[z - 1][6:8], '->', pts[z][6:8])
        print('   scores:', [(iso(q[0])[5:16], q[6], q[7]) for q in pts[::max(1, len(pts) // 9)]], '| real final', who[A]['points'], who[Bt]['points'])
        print('   posted inside windows:', chk, '| first posted line after a window:', nxt)
        book = [{'g': f"{h['a']} @ {h['h']}", 'at': KICK.get(h['id']) or iso(h['start']), 'fin': h['done'], 'sc': [int(num(h['rows'][-1][f'total_{k}_score'])) for k in ('away', 'home')], 'p': plays[h['id']]} for h in games if h['id'] in plays]
        book = [h for h in book if h['p']]
        book.sort(key=lambda h: h['at'])
        off_, n_of = ([], collections.Counter())
        for h in book:
            for w in h['p']:
                n_of[w[1], w[2]] += w[4]
        for z, i in ((0, A), (1, Bt)):
            for p in who[i]['starters']:
                if p in P and P[p]['g'] and P[p]['g']['done'] and (abs(n_of[z, P[p]['n']] - (who[i]['players_points'].get(p) or 0)) > 0.011):
                    off_.append(f"{P[p]['n']} plays {n_of[z, P[p]['n']]:.2f} vs Sleeper {who[i]['players_points'].get(p) or 0}")
        print(f"   plays: {sum((len(h['p']) for h in book))} in {len(book)} games, {len(json.dumps(book, ensure_ascii=False, separators=(',', ':')).encode()) / 1024:.1f} KB | don't add up:", off_ or 'none')
        if not dry:
            g['plays'] = book
            g['wp_posted'] = rec
            g['wp'] = [[iso(q[0]), round(q[1], 4)] + q[2:] for q in pts]
    done = {t: 2 if g['done'] else 1 for g in games for t in (g['a'], g['h'])}
    for g in D['fantasy'] + D.get('fantasy16', []) + D.get('fantasy17', []):
        if (g.get('wk') or D['week']) != wk:
            continue
        for tm in g['teams']:
            m = who[rid[tm['n']]]
            tag = {p[0]: p[3] for p in tm.get('bench') or []}
            rows = []
            for s in m['players']:
                if s in m['starters']:
                    continue
                x = pl[s]
                nm = x.get('full_name') or f"{x.get('first_name', '')} {x.get('last_name', '')}".strip()
                t = T(s if x['position'] == 'DEF' else x.get('team') or '')
                rows.append([nm, x['position'], x.get('team'), tag.get(nm, ''), round(proj.get(s, 0), 1), round(m['players_points'].get(s) or 0, 2), done.get(t, 0)])
            rows.sort(key=lambda r: (-r[5], -r[4]))
            print('bench', tm['n'], f'{sum((r[5] for r in rows)):.2f}', [(r[0], r[5]) for r in rows])
            if not dry and wk == 15:
                tm['bench'] = rows
    if not dry:
        D.setdefault('gameWin', {})[str(wk)] = [[iso(x), iso(y + 60)] for x, y in win]
        json.dump(D, open(SITE, 'w'), ensure_ascii=False, separators=(',', ':'))
        print('saved')
if __name__ == '__main__':
    main()
