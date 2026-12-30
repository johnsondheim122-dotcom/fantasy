"""Funny Money live prices. Reads Kalshi's public prices (and Polymarket's market list), matches them to
ESPN games and rosters, and publishes small files to the funny-live branch. No account, no orders, read only."""
import gzip, http.client, json, os, re, subprocess, sys, threading, types, time, unicodedata, datetime as dt
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo
ET = ZoneInfo('America/New_York'); T0 = time.time(); RUN = float(os.environ.get('RUN_MIN', '52')) * 60
BUCKET = 10; REPO = os.environ.get('GITHUB_REPOSITORY', ''); TOK = os.environ.get('GH_TOKEN', ''); DRY = os.environ.get('DRY')
LG = {'nfl': ('football/nfl', 'NFL', ''), 'nba': ('basketball/nba', 'NBA', ''), 'cfb': ('football/college-football', 'NCAAF', '&groups=80'),
      'cbb': ('basketball/mens-college-basketball', 'NCAAMB', '&groups=50&limit=300'), 'nhl': ('hockey/nhl', 'NHL', ''),
      'mlb': ('baseball/mlb', 'MLB', ''), 'wnba': ('basketball/wnba', 'WNBA', '')}
Q4 = ['1H', '2H', '1Q', '2Q', '3Q', '4Q']
SEG = {'nfl': Q4, 'cfb': Q4, 'nba': Q4, 'wnba': Q4, 'cbb': ['1H', '2H'], 'nhl': ['1P', '2P', '3P'], 'mlb': ['F5']}
HOOP = {'PTS': 'pts', 'REB': 'reb', 'AST': 'ast', '3PT': '3pm', 'STL': 'stl', 'BLK': 'blk', 'STOCK': 'stk', 'PRA': 'pra', '2D': 'dd'}
PROP = {'nba': HOOP, 'wnba': HOOP, 'nhl': {'GOAL': 'g', 'PTS': 'hp', 'AST': 'ha', 'SAVE': 'sv'},
        'nfl': {'PASSYDS': 'pyd', 'PASSTDS': 'ptd', 'PASSINT': 'int', 'PASSCOMP': 'cmp', 'PASSATT': 'att', 'RSHYDS': 'ruy', 'RSHATT': 'car',
                'RECYDS': 'rcy', 'REC': 'rec', 'RRYDS': 'rry', 'LONGREC': 'lrc', 'LONGRSH': 'lru', 'TD': 'td', 'FIRSTTD': 'ftd'}}
loc = threading.local(); gate = threading.Lock(); nxt = [0.0]; STAT = {}

def fetch(host, path, tries=3, rate=0):
    for i in range(tries):
        if rate:
            with gate:
                w = nxt[0] - time.time(); nxt[0] = max(nxt[0], time.time()) + 1 / rate
            if w > 0: time.sleep(w)
        C = loc.__dict__.setdefault('c', {})
        try:
            c = C.get(host) or C.setdefault(host, http.client.HTTPSConnection(host, timeout=20))
            c.request('GET', path, headers={'User-Agent': 'Mozilla/5.0', 'Accept-Encoding': 'gzip', 'Accept': 'application/json'})
            r = c.getresponse(); b = r.read()
            if r.status == 200: return json.loads(gzip.decompress(b) if r.headers.get('Content-Encoding') == 'gzip' else b)
            STAT[f'{host} {r.status}'] = STAT.get(f'{host} {r.status}', 0) + 1
            if r.status not in (429, 500, 502, 503): return None
            time.sleep(.7 * (i + 1))
        except Exception as e:
            C.pop(host, None); STAT[f'{host} {type(e).__name__}'] = STAT.get(f'{host} {type(e).__name__}', 0) + 1
    return None
espn = lambda p: fetch('site.api.espn.com', '/apis/site/v2/sports/' + p)
def markets(series):
    out, cur = [], ''
    while 1:
        j = fetch('api.elections.kalshi.com', f'/trade-api/v2/markets?series_ticker={series}&status=open&limit=1000{cur}', rate=10)
        if j is None: return None
        out += j.get('markets') or []; cur = j.get('cursor')
        if not cur or len(out) > 6000: return out
        cur = '&cursor=' + cur

def nk(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower().replace('&', 'and')
    return re.sub('[^a-z0-9]', '', re.sub(r'\bst\.?$|\bst\.?(?= )', 'state', s) if not s.startswith(('st ', 'st.')) else 'saint' + s[2:])
def pk(s): return re.sub('(jr|sr|ii|iii|iv)$', '', re.sub('[^a-z]', '', unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()))
AL = {'miamifl': 'miami', 'connecticut': 'uconn', 'mississippi': 'olemiss', 'southerncalifornia': 'usc', 'louisianamonroe': 'ulmonroe', 'ncstate': 'ncstate', 'northcarolinastate': 'ncstate', 'massachusetts': 'umass',
      'brighamyoung': 'byu', 'texaschristian': 'tcu', 'southernmethodist': 'smu', 'centralflorida': 'ucf', 'hawaii': 'hawaii', 'floridainternational': 'fiu', 'florida atlantic': 'fau', 'californiastatefullerton': 'calstatefullerton', 'pennsylvania': 'penn', 'losangelesl': 'losangeles', 'appstate': 'appalachianstate'}
AB = {'SAS': 'SA', 'GSW': 'GS', 'NOP': 'NO', 'NYK': 'NY', 'UTA': 'UTAH', 'WAS': 'WSH', 'JAC': 'JAX', 'LA': 'LAR', 'TBL': 'TB', 'SJS': 'SJ', 'LAK': 'LA', 'NJD': 'NJ', 'MON': 'MTL', 'PHO': 'PHX', 'CHW': 'CWS', 'AZ': 'ARI', 'ARZ': 'ARI', 'GNB': 'GB', 'KAN': 'KC', 'NWE': 'NE', 'SFO': 'SF', 'TAM': 'TB', 'LVR': 'LV'}
def score(name, code, t):
    """how surely a market's team is this ESPN team: 3 same name, 2 same code or city plus letter, 0 no"""
    a = nk(name); a = AL.get(a, a); L = {AL.get(nk(x), nk(x)) for x in (t['loc'], t['n'], t['f'])}
    city = [x for x in t['same'] if x]
    if a in L and not (city and a == nk(t['loc'])): return 3
    if a and a[:-1] == nk(t['loc']) and nk(t['n'])[:1] == a[-1]: return 3
    if code and (code == t['ab'] or AB.get(code) == t['ab']): return 2
    return 0

def board(lg, day):
    p, _, q = LG[lg]; j = espn(f'{p}/scoreboard?' + (f'dates={day}{q}' if day else q.strip('&') + '&limit=120')); out = []
    for e in (j or {}).get('events') or []:
        c = e['competitions'][0]; s = (c.get('status') or e['status']); T = {}
        for x in c['competitors']:
            t = x['team']; T[x['homeAway'][0]] = {'id': t['id'], 'ab': t.get('abbreviation', ''), 'loc': t.get('location', ''), 'n': t.get('name') or t.get('shortDisplayName', ''), 'f': t.get('displayName', ''), 'same': []}
        if len(T) == 2: out.append({'id': e['id'], 'lg': lg, 'st': s['type']['state'], 'wk': (e.get('week') or {}).get('number'), 'ts': dt.datetime.fromisoformat(e['date'].replace('Z', '+00:00')).timestamp(), **T})
    if lg in ('nfl', 'nba', 'nhl', 'mlb', 'wnba'):
        for g in out:
            for w in 'ha': g[w]['same'] = [1] if nk(g[w]['loc']) in ('newyork', 'losangeles', 'chicago') and lg != 'nhl' and not (lg in ('nfl', 'nba') and nk(g[w]['loc']) == 'chicago') and not (lg == 'nba' and nk(g[w]['loc']) == 'newyork') else []
    return out

def mid(m, gap=.13):
    try: b, a = float(m.get('yes_bid_dollars') or 0), float(m.get('yes_ask_dollars') or 0)
    except ValueError: return None
    if a <= 0 or a - b > gap or (b <= 0 and a > .06) or (b == 0 and a >= 1): return None
    return (a + b) / 2
def ladder(P):
    """[(line, chance of going over)] made to fall as the line rises, tails trimmed"""
    B = [[x, x, p, 1] for x, p in sorted(dict(P).items())]; o = []
    for b in B:
        o.append([[b[0]], b[2], 1])
        while len(o) > 1 and o[-2][1] < o[-1][1]:
            y = o.pop(); z = o[-1]; z[1] = (z[1] * z[2] + y[1] * y[2]) / (z[2] + y[2]); z[2] += y[2]; z[0] += y[0]
    L = [[x, round(p, 4)] for X, p, _ in o for x in X]
    return [r for r in L if .015 <= r[1] <= .985]

EV = {}; PLAY = {}; RAW = {}; SEEN = {}
def match(lg, games):
    """Kalshi event code -> ESPN game, and which side each team code is"""
    pre = 'KX' + LG[lg][1]; by = {}
    for m in RAW.get(pre + 'GAME', (0, []))[1]: by.setdefault(m['event_ticker'].split('-', 1)[1], []).append(m)
    for ev, M in by.items():
        if ev in EV and EV[ev]['lg'] == lg: continue
        d = re.match(r'(\d\d)([A-Z]{3})(\d\d)(\d{4})?', ev)
        if not d: continue
        day = dt.datetime.strptime(d[1] + d[2].title() + d[3], '%y%b%d').date(); S = {m['ticker'].rsplit('-', 1)[1]: m.get('yes_sub_title') or '' for m in M}
        S.pop('TIE', None)
        if len(S) != 2: continue
        (c1, n1), (c2, n2) = S.items(); best = None
        for g in games:
            t = dt.datetime.fromtimestamp(g['ts'], ET)
            if g['lg'] != lg or t.date() != day or (d[4] and abs(t.hour * 60 + t.minute - int(d[4][:2]) * 60 - int(d[4][2:])) > 90): continue
            for h, a in (((c1, n1), (c2, n2)), ((c2, n2), (c1, n1))):
                x, y = score(h[1], h[0], g['h']), score(a[1], a[0], g['a']); v = x + y
                if (v >= 4 or max(x, y) == 3) and (not best or v > best[0]): best = (v, g['id'], {h[0]: 'h', a[0]: 'a'})
        if best: EV[ev] = {'lg': lg, 'id': best[1], 'side': best[2]}
        elif ev not in SEEN and 0 <= (day - dt.datetime.now(ET).date()).days < 2: SEEN[ev] = 1; print('no ESPN match', lg, ev, S)

def roster(lg, tid):
    k = lg + tid
    if k not in PLAY:
        j = espn(f'{LG[lg][0]}/teams/{tid}/roster'); R = {}
        for x in (j or {}).get('athletes') or []:
            for a in x.get('items') or [x]:
                if a.get('id'): R[pk(a.get('displayName') or a.get('fullName'))] = [a['id'], a.get('displayName'), (a.get('position') or {}).get('abbreviation', '')]
        PLAY[k] = R
    return PLAY[k]
def who(lg, g, name, miss):
    n = pk(name)
    for w in 'ah':
        R = roster(lg, g[w]['id'])
        if n in R: return w, R[n]
    last = pk(name.split()[-1] if not re.fullmatch(r'(?i)(jr|sr|ii|iii|iv)\.?', name.split()[-1]) else name.split()[-2])
    H = [(w, v) for w in 'ah' for k, v in roster(lg, g[w]['id']).items() if k.endswith(last) and k[0] == n[0]]
    if len(H) == 1: return H[0]
    miss.add(name); return None

def build(games):
    G = {g['id']: g for g in games}; main, det, miss = {}, {}, set()
    def of(series):
        at, M = RAW.get(series, (0, []))
        for m in M:
            p = m['ticker'].split('-', 2)
            if len(p) < 3 or p[1] not in EV: continue
            e = EV[p[1]]
            if e['id'] in G: yield e, e['id'], p[2], m, at
    def three(lg, pre, into):
        W, S, T = {}, {}, {}
        for e, i, s, m, at in of(pre if pre[-1] in 'HQP5' else pre + 'GAME'):
            q = mid(m)
            if q is not None and s in e['side']: W.setdefault(i, {})[e['side'][s]] = q
        for e, i, s, m, at in of(pre + 'SPREAD'):
            c = re.match(r'(.*?)(\d+)$', s); q = mid(m)
            if q is None or not c or c[1] not in e['side'] or m.get('floor_strike') is None: continue
            x = float(m['floor_strike']); S.setdefault(i, []).append((x, q) if e['side'][c[1]] == 'h' else (-x, 1 - q))
        for e, i, s, m, at in of(pre + 'TOTAL'):
            q = mid(m)
            if q is not None and m.get('floor_strike') is not None: T.setdefault(i, []).append((float(m['floor_strike']), q))
        for i in {*W, *S, *T}:
            w = W.get(i, {}); r = {}
            if len(w) == 2: r['w'] = [round(w['h'], 4), round(w['a'], 4)]
            if S.get(i): r['s'] = ladder(S[i])
            if T.get(i): r['t'] = ladder(T[i])
            if r: into(i, r)
    for lg in {g['lg'] for g in games}:
        pre = 'KX' + LG[lg][1]
        at = RAW.get(pre + 'GAME', (0, 0))[0]
        three(lg, pre, lambda i, r: main.__setitem__(i, {**r, 'at': int(at * 1000)}))
        for e, i, s, m, at in of(pre + 'OT'):
            q = mid(m)
            if q is not None and i in main: main[i]['ot'] = round(q, 4)
        TT = {}
        for e, i, s, m, at in of(pre + 'TEAMTOTAL'):
            c = re.match(r'(.*?)(\d+)$', s); q = mid(m)
            if q is not None and c and c[1] in e['side'] and m.get('floor_strike') is not None: TT.setdefault((i, e['side'][c[1]]), []).append((float(m['floor_strike']), q))
        for (i, w), P in TT.items(): det.setdefault(i, {})['t' + w] = ladder(P)
        for z in SEG[lg]:
            k = z if z[1] == 'H' or z == 'F5' else z[1] + z[0]
            three(lg, pre + z, lambda i, r: det.setdefault(i, {}).setdefault('z', {}).__setitem__(k, r))
        PP = {}
        for sfx, k in PROP.get(lg, {}).items():
            for e, i, s, m, at in of(pre + sfx):
                q = mid(m, .15)
                if q is None or s == 'NONE' or 'No Touchdown' in m['title']: continue
                nm = (m['title'] if k not in ('ftd',) else m.get('yes_sub_title') or m['title']).split(':')[0].strip()
                if k in ('dd', 'ftd'): x = 1
                elif m.get('floor_strike') is None: continue
                else: x = int(float(m['floor_strike']) + .5)
                PP.setdefault((i, nm), {}).setdefault(k, []).append((x, q))
        for (i, nm), K in PP.items():
            f = who(lg, G[i], nm, miss)
            if not f: continue
            K = {k: L for k, P in K.items() if (L := ladder(P))}
            if K: det.setdefault(i, {}).setdefault('p', []).append({'i': f[1][0], 'n': f[1][1], 'x': f[1][2], 't': f[0], 'k': K})
    for i, d in det.items():
        L = [RAW[x][0] for x in series(G[i]['lg'])[3:] if x in RAW and RAW[x][1]]
        d['at'] = int(min(L or [time.time()]) * 1000)
        if d.get('p'): d['pa'] = int(min([RAW[x][0] for x in series(G[i]['lg'])[3:] if x in RAW and RAW[x][1] and x[2 + len(LG[G[i]['lg']][1]):] in PROP[G[i]['lg']]] or [time.time()]) * 1000)
        if i in main and d.get('p'): main[i]['n'] = sum(len(p['k']) for p in d['p'])
    return main, det, miss

TAG = {'nba': 'nba', 'nfl': 'nfl', 'nhl': 'nhl', 'cfb': 'cfb', 'cbb': 'ncaa-basketball', 'wnba': 'wnba', 'mlb': 'mlb'}
def tokens(games):
    """Polymarket's ids for each game's winner, spread and total, so the phone can stream those prices itself"""
    out = {}; iso = lambda h: dt.datetime.fromtimestamp(time.time() + h * 3600, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    for lg in {g['lg'] for g in games}:
        L = [g for g in games if g['lg'] == lg and g['id'] not in out and g['st'] != 'post' and g['ts'] < time.time() + 10 * 3600]
        cur = ''
        for _ in range(12):
            if not L: break
            j = fetch('gamma-api.polymarket.com', f'/events/keyset?tag_slug={TAG[lg]}&closed=false&limit=20&start_time_min={iso(-6)}&start_time_max={iso(11)}{cur}')
            if not j: break
            for e in j.get('events') or []:
                M = [m for m in e.get('markets') or [] if m.get('sportsMarketType') in ('moneyline', 'spreads', 'totals') and m.get('clobTokenIds')]
                ml = next((m for m in M if m['sportsMarketType'] == 'moneyline'), None)
                if not ml: continue
                O = json.loads(ml['outcomes'])
                if len(O) != 2: continue
                f = lambda n, t: nk(n) in {nk(t['n']), nk(t['f']), nk(t['loc'])} - {'newyork', 'losangeles'}
                g = next((g for g in L if (f(O[0], g['h']) and f(O[1], g['a'])) or (f(O[0], g['a']) and f(O[1], g['h']))), None)
                if not g: continue
                r = out.setdefault(g['id'], {'s': [], 't': []})
                for m in M:
                    k = m['sportsMarketType']; o = json.loads(m['outcomes']); t = json.loads(m['clobTokenIds'])[0]
                    if k == 'totals':
                        if m.get('line') is not None: r['t'].append([float(m['line']), t, 0 if o[0].lower().startswith('o') else 1])
                        continue
                    hm = f(o[0], g['h'])
                    if not hm and not f(o[0], g['a']): continue
                    if k == 'moneyline': r['w'] = [t, 0 if hm else 1]
                    elif m.get('line') is not None: r['s'].append([-float(m['line']) if hm else float(m['line']), t, 0 if hm else 1])
            cur = j.get('next_cursor') or ''
            if not cur: break
            cur = '&after_cursor=' + cur
    return out

def git(*a, inp=None, env=None): return subprocess.run(['git', '-C', '/tmp/live', *a], input=inp, capture_output=True, check=True, env={**os.environ, **(env or {})}).stdout.decode().strip()
def publish(F):
    """one folder of files, listed under every coming 10 second name (esports alone also under 5 second names), so a phone never asks for a name the CDN has an old copy of"""
    if not os.path.isdir('/tmp/live/.git'): subprocess.run('git init -q /tmp/live', shell=True, check=True)
    rows = [f"100644 blob {git('hash-object', '-w', '--stdin', inp=json.dumps(v, separators=(',', ':'), ensure_ascii=False).encode())}\t{k}" for k, v in F.items()]
    d = git('mktree', inp='\n'.join(sorted(rows, key=lambda r: r.split('\t')[1])).encode()); b = int(time.time() // BUCKET); q = [r for r in rows if r.endswith('\tesp.json')]; h = git('mktree', inp=q[0].encode()) if q else ''; b5 = int(time.time() // 5)
    root = git('mktree', inp='\n'.join(sorted([f'040000 tree {d}\tf{k}' for k in range(b - 6, b + 540)] + [f'040000 tree {d}\tlatest'] + ([f'040000 tree {h}\ts{k}' for k in range(b5 - 6, b5 + 720)] if h else []), key=lambda r: r.split('\t')[1] + '/')).encode())
    N = {f'GIT_{x}_{y}': v for x in ('AUTHOR', 'COMMITTER') for y, v in (('NAME', 'funny-money'), ('EMAIL', 'actions@users.noreply.github.com'))}
    c = git('commit-tree', root, '-m', 'live prices', env=N)
    if DRY: return True
    r = subprocess.run(['git', '-C', '/tmp/live', 'push', '-q', '-f', f'https://x-access-token:{TOK}@github.com/{REPO}', f'{c}:refs/heads/funny-live'], capture_output=True)
    if r.returncode: print('push failed', r.stderr.decode().replace(TOK or '~', '***')[-300:])
    return r.returncode == 0

TB = ('ATP', 'WTA', 'ATPCHALLENGER', 'WTACHALLENGER', 'CHALLENGER', 'ITF', 'ITFW', 'UNITEDCUP', 'DAVISCUP')
TSER = [f'KX{b}MATCH' for b in TB] + ['KXATPDOUBLES', 'KXWTADOUBLES', 'KXITFDOUBLES', 'KXITFWDOUBLES', 'KXMIXEDDOUBLESMATCH', 'KXTENNISEXHIBITION'] + [f'KX{b}SETWINNER' for b in TB] + [f'KX{b}{x}' for b in ('ATP', 'WTA') for x in ('GTOTAL', 'GSPREAD', 'EXACTMATCH')]
TS = {'ms': {}, 'ld': {}, 'nm': {}, 'at': 0, 'mk': {}, 'pull': {}, 'dead': {}, 'live': 0, 'lg': {}, 'sc': {}, 'sv': {}, 'ph': {}, 'bf': 0}
def tlog(i, r, best):
    """who won each game, worked out from how the score moved since the last look. Kept as a / h / ? per game, one list per set"""
    G = r.get('g') or []; L = TS['lg'].setdefault(i, []); P = TS['sc'].get(i) or []; last = best - 1
    for k, s in enumerate(G):
        if r.get('mt') and k == last: break
        while len(L) <= k: L.append([])
        a, h = s[0], s[1]; pa, ph = P[k] if k < len(P) else (0, 0); new = a + h - len(L[k])
        if new < 0: L[k] = L[k][:a + h]; continue
        da, dh = a - pa, h - ph
        if new: L[k] += ['a'] * new if da == new and dh == 0 else ['h'] * new if dh == new and da == 0 else ['?'] * new
    TS['sc'][i] = [(s[0], s[1]) for s in G]
    n = sum(s[0] + s[1] for k, s in enumerate(G) if not (r.get('mt') and k == last))
    if r.get('sv') and G and not (G[-1][0] == G[-1][1] == 6) and not (r.get('mt') and len(G) == best) and not G[-1][2]:
        t = TS['sv'].setdefault(i, [0, 0]); t[0 if (r['sv'] == 'a') == (n % 2 == 0) else 1] += 1
    t = TS['sv'].get(i)
    if any(L): r['lg'] = [''.join(x) for x in L]
    if t and t[0] != t[1]: r['s0'] = 'a' if t[0] > t[1] else 'h'

def tprice(i, m, r, now):
    """the match price once a minute since the start, for the win chance graph. Filled in from Kalshi's own history the first time"""
    w = (r.get('p') or {}).get('w'); H = TS['ph'].get(i)
    if H is None and TS['bf'] < 3 and w:
        TS['bf'] += 1; ev = m['details'].get('main_game_event_ticker') or ''; q = ev.split('-')[0]; a = m['details'].get('first_competitor_id')
        t = next((z[4] for z in TS['mk'].get(q, (0, {}))[1].get(ev.split('-', 1)[-1], []) if z[0] == a), None); H = []
        if t:
            s0 = int(m['ts']) - 1800; j = fetch('api.elections.kalshi.com', f'/trade-api/v2/series/{q}/markets/{t}/candlesticks?start_ts={s0}&end_ts={int(now)}&period_interval=1', rate=10) or {}
            for c in j.get('candlesticks') or []:
                try: b, k = float(c['yes_bid']['close_dollars']), float(c['yes_ask']['close_dollars'])
                except (KeyError, TypeError, ValueError): continue
                if k - b < .15: H.append([int((c['end_period_ts'] - m['ts']) / 60), round((b + k) * 500)])
        TS['ph'][i] = H
    if H is None: return
    if w:
        x = int((now - m['ts']) / 60); v = round(w[1] / (w[0] + w[1]) * 1000)
        if not H or H[-1][0] < x: H.append([x, v])
        else: H[-1][1] = v
    while len(H) > 170: del H[1:-60:2]
    if H: r['ph'] = [y for x in H for y in x]

def tennis(pool, now):
    """every tennis match Kalshi lists: score to the point, prices, and four days of results so bets can be graded"""
    K = 'api.elections.kalshi.com'; T = '/trade-api/v2/'; iso = lambda h: dt.datetime.fromtimestamp(now + h * 3600, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    if not TS['at']:
        # pick up where the last run left off, so no game goes missing between runs
        old = fetch('raw.githubusercontent.com', f'/{REPO}/refs/heads/funny-live/latest/tennis.json?x={int(now)}') or {}
        for m in old.get('m') or []:
            if m.get('lg'): TS['lg'][m['i']] = [list(x) for x in m['lg']]; TS['sc'][m['i']] = [(s[0], s[1]) for s in m.get('g') or []]
            if m.get('s0'): TS['sv'][m['i']] = [5, 0] if m['s0'] == 'a' else [0, 5]
    if now - TS['at'] > 90:
        back = 14 if TS['at'] else 96
        for ty in ('tennis_tournament_singles', 'tennis_tournament_doubles'):
            cur = ''
            for _ in range(4):
                j = fetch(K, f'{T}milestones?limit=500&type={ty}&minimum_start_date={iso(-back)}{cur}', rate=10)
                if not j: break
                TS['at'] = now
                for m in j.get('milestones') or []: TS['ms'][m['id']] = m
                if not j.get('cursor'): break
                cur = '&cursor=' + j['cursor']
        for i in [i for i, m in TS['ms'].items() if m['ts'] < now - 97 * 3600] if all('ts' in m for m in TS['ms'].values()) else []: TS['ms'].pop(i); TS['ld'].pop(i, None)
    for m in TS['ms'].values(): m['ts'] = dt.datetime.fromisoformat(m['start_date'].replace('Z', '+00:00')).timestamp()
    over = lambda d: d.get('status') in ('closed', 'ended', 'complete', 'completed', 'cancelled', 'canceled', 'abandoned')
    ask = [i for i, m in TS['ms'].items() if m['ts'] < now + 1200 and not over(TS['ld'].get(i, {}))]
    # matches still coming up can start early: look at the ones due in the next three hours once a minute
    if now - TS.get('soon', 0) > 60: TS['soon'] = now; ask += [i for i, m in TS['ms'].items() if now + 1200 <= m['ts'] < now + 3 * 3600]
    def ld(c):
        j = fetch(K, T + 'live_data/batch?' + '&'.join('milestone_ids=' + i for i in c), rate=10)
        for x in (j or {}).get('live_datas') or []: TS['ld'][x['milestone_id']] = {**x['details'], 'seen': now}
    list(pool.map(ld, [ask[i:i + 60] for i in range(0, len(ask), 60)]))
    going = [i for i, d in TS['ld'].items() if i in TS['ms'] and not over(d) and d.get('status') not in (None, '', 'not_started') and now - TS['ms'][i]['ts'] < 14 * 3600]; TS['live'] = len(going)
    hot = {(TS['ms'][i]['details'].get('main_game_event_ticker') or '').split('-')[0] for i in going}
    def pull(q):
        M = markets(q)
        if M is None: return
        TS['pull'][q] = now
        if not M: TS['dead'][q] = now
        else: TS['dead'].pop(q, None)
        E = {}
        for m in M:
            c = (m.get('custom_strike') or {}); who = c.get('tennis_competitor')
            if who and m.get('yes_sub_title') and 'MATCH' in q + 'MATCH' and not re.search(r' (wins|-\d)', m['yes_sub_title']): TS['nm'][who] = m['yes_sub_title']
            E.setdefault(m['event_ticker'].split('-', 1)[1], []).append((who, c.get('Set Score'), m.get('floor_strike'), mid(m), m['ticker']))
        TS['mk'][q] = (now, E)
    tour = lambda q: re.sub('(MATCH|SETWINNER|GTOTAL|GSPREAD|EXACTMATCH)$', '', q)
    want = [q for q in TSER if now - TS['pull'].get(q, 0) >= (0 if q in hot or any(tour(h) == tour(q) for h in hot) else 300) and now - TS['dead'].get(q, 0) > 900]
    list(pool.map(pull, want)); out = []; TS['bf'] = 0
    for i, m in TS['ms'].items():
        d = m['details']; x = TS['ld'].get(i, {}); a, h = d.get('first_competitor_id'), d.get('second_competitor_id'); ev = (d.get('main_game_event_ticker') or '-').split('-', 1); st = x.get('status')
        if not a or not h or len(ev) < 2: continue
        done = over(x); w = {a: 'a', h: 'h'}.get(x.get('winner') or ''); live = i in going
        if not done and not live and m['ts'] < now - 8 * 3600: continue
        ttl = (m.get('title') or ' vs ').split(' vs '); r = {'i': i.replace('-', '')[:14], 'to': d.get('tour') or 'Tennis', 'tn': d.get('tournament_name') or '', 'rd': d.get('round') or '', 's': int(m['ts'] * 1000), 'st': 'post' if done else 'in' if live else 'pre', 'a': TS['nm'].get(a) or ttl[0].strip(), 'h': TS['nm'].get(h) or ttl[-1].strip(), 'at': int((x.get('seen') or now) * 1000)}
        A, H = x.get('competitor1_round_scores') or [], x.get('competitor2_round_scores') or []
        if x.get('competitor1_id') == h: A, H = H, A
        if A and H and st != 'not_started': r['g'] = [[p.get('score') or 0, q.get('score') or 0, 'a' if p.get('outcome') == 'winner' else 'h' if q.get('outcome') == 'winner' else '', p.get('tiebreak_score'), q.get('tiebreak_score')] for p, q in zip(A, H)]
        best = 5 if str(d.get('best_of')) == '5' else 3; dbl = m.get('type') == 'tennis_tournament_doubles'
        if best == 5: r['b'] = 5
        if d.get('gender') == 'women': r['ge'] = 'w'
        if x.get('last_set_scoring_type') == 'MatchTiebreak' or (dbl and best == 3): r['mt'] = 1
        if done:
            r['w'] = w or ''; k = x.get('match_status') or ''
            if k and k not in ('ended', 'closed'): r['x'] = k
            sets = [g[2] for g in r.get('g', [])]; need = 3 if str(d.get('best_of')) == '5' else 2
            if w and sets.count(w) < need: r['x'] = r.get('x') or 'retired'
        else:
            if live:
                p = [(x.get(f'competitor{n}_statistics') or {}).get('gamescore') for n in (1, 2)]
                if None in p: p = ['', '']
                elif x.get('advantage'): p[0 if x['advantage'] == x.get('competitor1_id') else 1] = 'Ad'
                if p[0] != '': r['pt'] = p if x.get('competitor1_id') == a else p[::-1]; r['sv'] = {a: 'a', h: 'h'}.get(x.get('server') or '', '')
                if st not in ('started', 'live', 'inprogress', 'in_progress'): r['x'] = st
            b = tour(ev[0]); P = {}
            at, E = TS['mk'].get(ev[0], (0, {})); W = {z[0]: z[3] for z in E.get(ev[1], []) if z[3] is not None}
            if a in W and h in W: P['w'] = [round(W[h], 4), round(W[a], 4)]; P['at'] = int(at * 1000)
            for k, L in TS['mk'].get(b + 'SETWINNER', (0, {}))[1].items():
                if k.startswith(ev[1] + '-'):
                    W = {z[0]: z[3] for z in L if z[3] is not None}
                    if a in W and h in W: P.setdefault('z', {})[k.rsplit('-', 1)[1]] = [round(W[h], 4), round(W[a], 4)]
            L = [(float(z[2]), z[3]) for z in TS['mk'].get(b + 'GTOTAL', (0, {}))[1].get(ev[1], []) if z[2] is not None and z[3] is not None]
            if L: P['t'] = ladder(L)
            L = [((float(z[2]), z[3]) if z[0] == h else (-float(z[2]), 1 - z[3])) for z in TS['mk'].get(b + 'GSPREAD', (0, {}))[1].get(ev[1], []) if z[2] is not None and z[3] is not None and z[0] in (a, h)]
            if L: P['s'] = ladder(L)
            X = {('h' if z[0] == h else 'a') + z[1].replace('-', ''): round(z[3], 4) for z in TS['mk'].get(b + 'EXACTMATCH', (0, {}))[1].get(ev[1], []) if z[1] and z[3] is not None}
            if X: P['x'] = X
            if P: r['p'] = P
        if r.get('g'): tlog(r['i'], r, best)
        if live: tprice(r['i'], m, r, now)
        elif r['i'] in TS['ph']: TS['ph'].pop(r['i'])
        out.append(r)
    return {'at': int(time.time() * 1000), 'm': out}

# ---------- esports: 2K, Madden and FC sims plus the real thing. Scores, prices and the official stream all come from Kalshi ----------
EK = {'EBASKETBALL': '2k', 'EFOOTBALL': 'mad', 'ESOCCER': 'fc', 'CS2': 'cs2', 'DOTA2': 'dota', 'LOL': 'lol', 'VALORANT': 'val', 'RL': 'rl', 'R6': 'r6', 'OW': 'ow', 'COD': 'cod', 'MLBB': 'mlbb'}
SIM = ('2k', 'mad', 'fc'); ES = {'ms': {}, 'ld': {}, 'mk': {}, 'pull': {}, 'dead': {}, 'res': {}, 'at': 0, 'live': 0, 'qt': {}, 'wait': {}}
OVER = ('closed', 'ended', 'complete', 'completed', 'cancelled', 'canceled', 'abandoned')
def ekind(m):
    q = re.match(r'KX(.+)GAME-(.+)', m['details'].get('main_game_event_ticker') or (m.get('primary_event_tickers') or [''])[0])
    return (q[1], EK[q[1]], q[2]) if q and q[1] in EK else None
def estream(d):
    out = []
    for x in sorted(d.get('streams') or [], key=lambda x: x.get('language') != 'en') + [{'url': d.get('url')}]:
        u = x.get('url') or ''; q = re.match(r'https://(?:www\.|player\.)?(kick\.com|twitch\.tv)/([\w-]+)/?$', u) or re.match(r'https://(?:www\.)?(youtube\.com)/(?:watch\?v=|embed/|live/)([\w-]{11})', u)
        if q and (v := [q[1][0], q[2]]) not in out: out.append(v)
    return out[:3]
def emaps(k, d):
    """who took each map, a or h or ? when the feed doesn't say"""
    a, h = int(d.get('away_score') or 0), int(d.get('home_score') or 0); W = {}
    for w, c in (('away', 'a'), ('home', 'h')):
        for x in d.get(w + '_stats') or []:
            n = re.search(r'(\d+)$', x.get('period') or '')
            if n and (x.get('stats') or {}).get('winner') == 1: W[int(n[1])] = c
    if k in ('cs2', 'val', 'r6'):
        A, H = d.get('away_periods') or {}, d.get('home_periods') or {}
        for i in range(1, a + h + 1):
            x, y = A.get(f'period_{i}'), H.get(f'period_{i}')
            if i not in W and x is not None and y is not None and x != y: W[i] = 'a' if x > y else 'h'
    r = [W.get(i, '?') for i in range(1, a + h + 1)]
    if r.count('?') and r.count('a') == a: r = ['h' if c == '?' else c for c in r]
    if r.count('?') and r.count('h') == h: r = ['a' if c == '?' else c for c in r]
    return ''.join(r)
# seconds from the listed time to the start, then how long each quarter or half really lasts, all timed on live games
QN = {'2k': (15, (330, 370, 335, 345)), 'mad': (25, (230, 400, 330, 330)), 'fc': (5, (295, 325))}; MU = {'2k': 142.4, 'mad': 22.1, 'fc': 6.4}
def espan(k, i, ts, n, now, pts=0, mu=0):
    """how much of a sim game has been played, 0 to 1. The feed has no clock, so this counts from when the feed went live and each quarter was first seen. 2K can tip off four minutes late, so there the points scored are a second clock"""
    late, D = QN[k]; N = len(D); o = ES['qt'].get(i)
    if n > N: return .97
    n = max(n, 1)
    if not o or o[0] != n: o = ES['qt'][i] = (n, now if o or now - ES['wait'].get(i, 0) < 60 else None)
    u = (now - o[1] if o[1] else now - ts - late - sum(D[:n - 1])) / D[n - 1]; u = min(.96, max(.03, u))
    if k == '2k' and mu:
        s = min(.96, max(.03, pts / (mu / 4))); u = s if abs(s - u) > (.25 if n == 1 else .45) else .7 * u + .3 * s
    return round((n - 1 + u) / N, 3)
def emeans():
    """points a game usually has with these two people playing, from the last four days"""
    S = {}; T = {}
    for i, m in ES['ms'].items():
        v = ES['res'].get(i.replace('-', '')[:14]); k = m['ek'][1]
        if k not in SIM or not v or not v[1]: continue
        T.setdefault(k, []).append(v[2] + v[3])
        for w in ('home', 'away'): S.setdefault((k, (m['details'].get(w + '_team_name') or '').split('(')[-1]), []).append(v[2] + v[3])
    ES['mu'] = {k: (sum(T.get(k, [])) + 40 * MU[k]) / (len(T.get(k, [])) + 40) for k in SIM}; ES['pm'] = {q: (sum(L) - ES['mu'][q[0]] * len(L)) / (len(L) + 15) for q, L in S.items()}
def eper(x):
    """points in each quarter or half, away side first, so bets on those can be graded after the match leaves the board"""
    A, H = x.get('away_periods') or {}, x.get('home_periods') or {}; N = sorted({int(z.split('_')[-1]) for z in {**A, **H} if z.split('_')[-1].isdigit()})
    return [[A.get(f'period_{n}', 0), H.get(f'period_{n}', 0)] for n in N]
FL = {}; PL = {}; FAST = {'on': [], 'tk': {}, 'run': True, 'n': 0}
def fast():
    """looks at the live sims every two seconds and stamps the moment each score changed, so a phone can show it at the right time for its own video. Every other look does the same for the winner prices"""
    last = {}; k = 0
    while FAST['run']:
        t0 = time.time(); ids = FAST['on']
        if ids:
            j = fetch('api.elections.kalshi.com', '/trade-api/v2/live_data/batch?' + '&'.join('milestone_ids=' + i for i in ids[:60]), tries=1, rate=10); t1 = time.time(); FAST['n'] += 1
            for q in (j or {}).get('live_datas') or []:
                x = q.get('details') or {}; i = q['milestone_id'].replace('-', '')[:14]; v = [int(x.get('away_score') or 0), int(x.get('home_score') or 0), eper(x)]
                if last.get(i) != v: last[i] = v; FL[i] = FL.get(i, []) + [[int((t0 + t1) * 500), *v]]
        k += 1; tk = dict(FAST['tk'])
        if tk and k % 2 == 0:
            p0 = time.time(); j = fetch('api.elections.kalshi.com', '/trade-api/v2/markets?limit=1000&tickers=' + ','.join(t for T in tk.values() for t in T), tries=1, rate=10); p1 = time.time(); V = {m['ticker']: mid(m, .2) if m.get('status') in (None, 'active', 'open') else None for m in (j or {}).get('markets') or []}
            for i, T in tk.items() if V else []:
                w = [V.get(t) for t in T]; w = None if None in w else [round(x, 4) for x in w]
                if i not in PL or PL[i][-1][1] != w: PL[i] = PL.get(i, []) + [[int((p0 + p1) * 500), w]]
        for i in list(PL):
            while len(PL[i]) > 1 and PL[i][1][0] < (t0 - 170) * 1000: PL[i] = PL[i][1:]
            if i not in tk and PL[i][-1][0] < (t0 - 600) * 1000: PL.pop(i)
        for i in list(FL):
            L = FL[i]
            while len(L) > 1 and L[1][0] < (t0 - 170) * 1000: L = L[1:]
            if L[-1][0] < (t0 - 1800) * 1000 and i not in {z.replace('-', '')[:14] for z in ids}: FL.pop(i); last.pop(i, None)
            else: FL[i] = L
        time.sleep(max(.2, 2 - (time.time() - t0)) if ids else 3)
def esports(pool, now):
    K = 'api.elections.kalshi.com'; T = '/trade-api/v2/'; iso = lambda h: dt.datetime.fromtimestamp(now + h * 3600, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    if not ES['at']:
        old = fetch('raw.githubusercontent.com', f'/{REPO}/refs/heads/funny-live/latest/esr.json?x={int(now)}') or {}
        ES['res'] = {i: v for i, v in (old.get('r') or {}).items() if v[0] > now - 97 * 3600}; ES['back'] = 96
    if now - ES['at'] > 90:
        cur = ''
        for _ in range(9):
            j = fetch(K, f"{T}milestones?limit=500&type=esports_match&minimum_start_date={iso(-(8 if ES['at'] else ES['back']))}{cur}", rate=10)
            if not j: break
            for m in j.get('milestones') or []:
                if ekind(m): ES['ms'][m['id']] = {**m, 'ts': dt.datetime.fromisoformat(m['start_date'].replace('Z', '+00:00')).timestamp(), 'ek': ekind(m)}
            if not j.get('cursor'): break
            cur = '&cursor=' + j['cursor']
        ES['at'] = now
        for i in [i for i, m in ES['ms'].items() if m['ts'] < now - 97 * 3600]: ES['ms'].pop(i); ES['ld'].pop(i, None); ES['wait'].pop(i, None)
        for i in [i for i, v in ES['res'].items() if v[0] < now - 97 * 3600]: ES['res'].pop(i)
        emeans()
    over = lambda d: d.get('status') in OVER; sid = lambda i: i.replace('-', '')[:14]
    def ld1(L): list(pool.map(ld, [L[i:i + 60] for i in range(0, len(L), 60)]))
    ask = [i for i, m in ES['ms'].items() if now - 14 * 3600 < m['ts'] < now + 600 and not over(ES['ld'].get(i, {})) and not (sid(i) in ES['res'] and m['ts'] < now - 5 * 3600)]; ask.sort(key=lambda i: -ES['ms'][i]['ts'])
    # older results, only so bets left open can be graded. A few at a time so the live ones never wait
    tried = ES.setdefault('tried', set()); old = [i for i, m in ES['ms'].items() if m['ts'] <= now - 14 * 3600 and sid(i) not in ES['res'] and i not in tried and not over(ES['ld'].get(i, {}))][:240]; tried.update(old)
    def ld(c):
        j = fetch(K, T + 'live_data/batch?' + '&'.join('milestone_ids=' + i for i in c), rate=10)
        for x in (j or {}).get('live_datas') or []: ES['ld'][x['milestone_id']] = {**(x.get('details') or {}), 'seen': now}
    ld1(ask); ld1(old)
    going = {i for i, d in ES['ld'].items() if i in ES['ms'] and not over(d) and (d.get('is_live') or d.get('status') == 'live') and now - ES['ms'][i]['ts'] < 14 * 3600}; ES['live'] = len(going); FAST['on'] = [i for i in going if ES['ms'][i]['ek'][1] in SIM]
    hot = {m['ek'][0] for i, m in ES['ms'].items() if i in going or 0 < m['ts'] - now < 1200 and not over(ES['ld'].get(i, {}))}; near = {m['ek'][0] for m in ES['ms'].values() if now - 14 * 3600 < m['ts'] < now + 40 * 3600}
    def pull(q):
        M = markets(q)
        if M is None: return
        ES['pull'][q] = now
        if not M: ES['dead'][q] = now
        else: ES['dead'].pop(q, None)
        E = {}
        for m in M: E.setdefault(m['event_ticker'].split('-', 1)[1], []).append(((m.get('custom_strike') or {}).get('esports_competitor'), m.get('floor_strike'), mid(m, .2), m['ticker']))
        ES['mk'][q] = (now, E)
    list(pool.map(pull, [q for b in near for q in ([f'KX{b}GAME'] + ([] if EK[b] in SIM else [f'KX{b}{x}' for x in ('MAP', 'SPREAD', 'TOTALMAPS')])) if now - ES['pull'].get(q, 0) >= (0 if b in hot else 300) and now - ES['dead'].get(q, 0) > 600])); out = []
    for i, m in ES['ms'].items():
        b, k, ev = m['ek']; d = m['details']; x = ES['ld'].get(i, {}); sim = k in SIM; ts = m['ts']; done = over(x); live = i in going; dead = x.get('status') in OVER[-3:]
        if not live and not done: ES['wait'][i] = now
        if done and sid(i) not in ES['res']: ES['res'][sid(i)] = [int(ts), 0] if dead else [int(ts), 1, int(x.get('away_score') or 0), int(x.get('home_score') or 0)] + [eper(x) if sim else emaps(k, x)]
        if done and (dead or now - ts > (2 if sim else 14) * 3600) or not done and not live and (now - ts > (1 if sim else 5) * 3600 or ts - now > (2.5 if sim else 40) * 3600): continue
        ttl = (m.get('title') or ' vs ').split(' vs '); a, h = d.get('away_competitor_id'), d.get('home_competitor_id')
        r = {'i': sid(i), 'k': k, 'tn': re.sub(r' (January|February|March|April|May|June|July|August|September|October|November|December)? ?20\d\d$', '', d.get('tournament_name') or ''), 's': int(ts * 1000), 'st': 'post' if done else 'in' if live else 'pre', 'a': d.get('away_team_name') or ttl[-1].strip(), 'h': d.get('home_team_name') or ttl[0].strip()}
        if live or done:
            r['sc'] = [int(x.get('away_score') or 0), int(x.get('home_score') or 0)]; A, H = x.get('away_periods') or {}, x.get('home_periods') or {}; N = sorted({int(z.split('_')[-1]) for z in {**A, **H} if z.split('_')[-1].isdigit()})
            if N: r['ps'] = [[A.get(f'period_{n}', 0), H.get(f'period_{n}', 0)] for n in N]
            if not sim: r['mw'] = emaps(k, x)
        if f := re.match(r'BO(\d)', x.get('format') or ''): r['bo'] = int(f[1])
        elif not sim and d.get('num_periods'): r['bo'] = int(d['num_periods'])
        if live and (z := estream(x)): r['tv'] = z
        if sim and not done:
            r['x'] = [round(ES['mu'][k] + sum(ES['pm'].get((k, (r[w]).split('(')[-1]), 0) for w in 'ah'), 1), espan(k, i, ts, len(r.get('ps') or []), now, sum((r.get('ps') or [[0, 0]])[-1]), ES['mu'][k] + sum(ES['pm'].get((k, (r[w]).split('(')[-1]), 0) for w in 'ah')) if live else 0]
        elif done: ES['qt'].pop(i, None)
        if not done:
            at, E = ES['mk'].get(f'KX{b}GAME', (0, {})); W = {z[0]: z[2] for z in E.get(ev, []) if z[2] is not None}; P = {}
            if a in W and h in W: P = {'w': [round(W[h], 4), round(W[a], 4)] + ([round(W[d['tie_id']], 4)] if W.get(d.get('tie_id')) is not None else []), 'at': int(at * 1000)}
            if P and k == 'fc' and len(P['w']) < 3: P = {}
            if not sim:
                for q, L in ES['mk'].get(f'KX{b}MAP', (0, {}))[1].items():
                    W = {z[0]: z[2] for z in L if z[2] is not None}
                    if q.startswith(ev + '-') and a in W and h in W: P.setdefault('m', {})[q.rsplit('-', 1)[1]] = [round(W[h], 4), round(W[a], 4)]
                L = [(float(z[1]), z[2]) for z in ES['mk'].get(f'KX{b}TOTALMAPS', (0, {}))[1].get(ev, []) if z[1] is not None and z[2] is not None]
                if L: P['t'] = [[u, round(v, 4)] for u, v in sorted(L)]
                L = [(float(z[1]) * (1 if z[0] == h else -1), z[2] if z[0] == h else 1 - z[2]) for z in ES['mk'].get(f'KX{b}SPREAD', (0, {}))[1].get(ev, []) if z[1] is not None and z[2] is not None and z[0] in (a, h)]
                if L: P['s'] = [[u, round(v, 4)] for u, v in sorted(L)]
            if P: r['p'] = {'at': int(ES['mk'].get(f'KX{b}GAME', (now, 0))[0] * 1000), **P}
        out.append(r)
    lv = {r['i'] for r in out if r['k'] in SIM and r['st'] == 'in'}; tk = {}
    for i in going:
        m = ES['ms'][i]; b, k, ev = m['ek']; d = m['details']
        if k in SIM:
            C = {z[0]: z[3] for z in ES['mk'].get(f'KX{b}GAME', (0, {}))[1].get(ev, [])}; T = [C.get(d.get(x)) for x in (['home_competitor_id', 'away_competitor_id'] + (['tie_id'] if k == 'fc' else []))]
            if all(T): tk[sid(i)] = T
    FAST['tk'] = tk
    return {'at': int(time.time() * 1000), 'f': {i: L for i, L in list(FL.items()) if i in lv}, 'q': {i: L for i, L in list(PL.items()) if i in lv}, 'm': sorted(out, key=lambda r: r['s'])}

FAN = []
def fantasy(games, tk):
    """the fantasy app's own live math (auto/tools), fed with the prices already pulled this round"""
    on = [g for g in games if g['lg'] == 'nfl' and g['st'] == 'in' and g['wk']]
    if not on: return None
    if not FAN:
        d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'auto', 'tools'); sys.path.insert(0, d)
        src = open(d + '/blend.py').read(); b = types.ModuleType('blend'); exec('import re\n' + re.search(r'^nk = .*$', src, re.M)[0], b.__dict__); sys.modules['blend'] = b
        import auto_props
        def get(u):
            m = re.search(r'series_ticker=(\w+)', u)
            if m: return {'markets': [{**x, 'yes_bid_dollars': x.get('yes_bid_dollars') or 0, 'yes_ask_dollars': x.get('yes_ask_dollars') or 0, 'title': x.get('title') or ''} for x in RAW.get(m[1], (0, []))[1]]}
            h, q = re.match(r'https://([^/]+)(/.*)', u).groups(); return fetch(h, q, 2) or {}
        auto_props.get = get; auto_props.time = types.SimpleNamespace(**{k: getattr(time, k) for k in ('time', 'strftime', 'gmtime')}, sleep=lambda s: None)
        import auto_lines
        auto_lines.time = auto_props.time; FAN[:] = [auto_props, auto_lines]
    P, L = FAN; wk = on[0]['wk']; out = {'at': int(time.time()), 'wk': wk}
    q = P.run(wk)
    if q: q['at'] = int(min(RAW[k][0] for k in P.SER if k in RAW and RAW[k][1])); out['lp'] = q
    G = L.games(wk); K = L.kalshi(G); T = {}
    for a, h, l, sa, sh in G:
        if (a, h) in K:
            d, t = K[a, h][0] - (sh - sa), max(0, K[a, h][1] - sh - sa); T[h], T[a] = [round(max(0, (t + d) / 2), 2), l], [round(max(0, (t - d) / 2), 2), l]
    if T: out['lg'] = {'at': int(RAW['KXNFLSPREAD'][0]), 't': T}
    fx = lambda c: {'LA': 'LAR', 'JAC': 'JAX', 'WSH': 'WAS'}.get(c, c)
    out['pm'] = [[fx(g['a']['ab']), fx(g['h']['ab']), tk[g['id']]['s'], tk[g['id']]['t']] for g in on if g['id'] in tk]
    return out

def series(lg, deep=True):
    p = 'KX' + LG[lg][1]; a = [p + 'GAME', p + 'SPREAD', p + 'TOTAL']
    return a + ([p + 'TEAMTOTAL', p + 'OT'] + [p + z + x for z in SEG[lg] for x in ('', 'SPREAD', 'TOTAL')] + [p + x for x in PROP.get(lg, {})] if deep else [])
def main():
    threading.Thread(target=fast, daemon=True).start(); pool = ThreadPoolExecutor(8); games = []; tk = {}; at = {'b': 0, 't': 0}; pulled = {}; dead = {}; n = 0; mx = 0
    while 1:
        a = time.time()
        if a - at['b'] > (25 if games else 0):
            d = dt.datetime.now(ET) - dt.timedelta(hours=5); days = [(d + dt.timedelta(days=x)).strftime('%Y%m%d') for x in (0, 1)]
            if a - at.get('far', 0) > 900: at['far'] = a; ask = days
            else: ask = days[:1]
            new = [g for r in pool.map(lambda q: board(*q), [(lg, x) for lg in LG for x in (([''] if a - at.get('wk', 0) > 900 else []) + ask[:1] if lg in ('nfl', 'cfb') else ask)]) for g in r]
            if len(ask) > 1: at['wk'] = a
            if new:
                keep = {g['id']: g for g in games}; keep.update({g['id']: g for g in new})
                games = [g for g in keep.values() if g['st'] != 'post']; at['b'] = a
        hot = {g['lg'] for g in games if g['st'] == 'in' or (g['st'] == 'pre' and g['ts'] - a < 1500)}; every = {g['lg'] for g in games}; on = {g['lg'] for g in games if g['st'] == 'in'}
        want = []
        for lg in every:
            for k, s in enumerate(series(lg)):
                age = a - pulled.get(s, 0); prop = s[2 + len(LG[lg][1]):] in PROP.get(lg, {}); lim = (0 if k < 3 or prop and lg in on else 22) if lg in hot else 600
                if s in dead and a - dead[s] < 1200: continue
                if age >= lim: want.append((lg, s, 3 if prop else k))
        def one(q):
            t = time.time(); M = markets(q[1])
            if M is None: return
            RAW[q[1]] = (t, [{k: m.get(k) for k in ('ticker', 'event_ticker', 'title', 'yes_sub_title', 'floor_strike', 'yes_bid_dollars', 'yes_ask_dollars', 'close_time')} for m in M]); pulled[q[1]] = t
            if M: dead.pop(q[1], None)
            else: dead[q[1]] = t
        want.sort(key=lambda q: (q[0] not in hot, q[2] > 2, q[2] > 3, pulled.get(q[1], 0))); lim = 130 if not n else 60
        list(pool.map(one, want[:lim])); b = time.time()
        for lg in every: match(lg, games)
        m, d, miss = build(games)
        if a - at['t'] > 420:
            at['t'] = a
            try: tk = tokens(games) or tk
            except Exception as e: print('polymarket', repr(e))
        try: ten = tennis(pool, a)
        except Exception as e: ten = None; print('tennis', type(e).__name__, str(e)[:300])
        try: esp = esports(pool, a)
        except Exception as e: esp = None; print('esports', type(e).__name__, str(e)[:300])
        try: fan = fantasy(games, tk)
        except Exception as e: fan = None; print('fantasy', type(e).__name__, str(e)[:200])
        ok = publish({**({'fantasy.json': fan} if fan else {}), **({'tennis.json': ten} if ten and ten['m'] else {}), **({'esp.json': esp, 'esr.json': {'at': esp['at'], 'r': ES['res']}} if esp else {}), 'main.json': {'at': int(time.time() * 1000), 'g': m}, 'tok.json': tk, **{f'{i}.json': v for i, v in d.items()}}); c = time.time(); mx = max(mx, c - a)
        if n < 3 or n % 40 == 0 or not ok: print(f"{dt.datetime.now(ET):%H:%M:%S} live {sorted(hot)} games {len(games)} priced {len(m)} deep {len(d)} props {sum(x.get('n', 0) for x in m.values())} stream {len(tk)} tennis {len((ten or {}).get('m', []))}, {TS['live']} live, esports {len((esp or {}).get('m', []))}, {ES['live']} live | {len(want)} pulls {b - a:.1f}s, publish {c - b:.1f}s", STAT, 'no roster match:' if miss else '', sorted(miss)[:12], flush=True); STAT.clear()
        n += 1
        if os.environ.get('ONCE') or not hot and not TS['live'] and not ES['live'] and n > 1 or time.time() - T0 > RUN: break
        time.sleep(max(0, (10 if ES['live'] else 11 if hot else 15) - (time.time() - a)) if hot or TS['live'] or ES['live'] else 1)
    FAST['run'] = False; print(f"{n} rounds, slowest {mx:.1f}s, {FAST['n']} score looks"); return m, d, tk, bool(hot or TS['live'] or ES['live']), fan, ten, esp
if __name__ == '__main__':
    r = main()
    if r[3] and TOK and not DRY and not os.environ.get('ONCE'):
        q = subprocess.run(['gh', 'workflow', 'run', 'funny-live.yml', '-R', REPO, '--ref', 'main'], capture_output=True, text=True); print('next run queued' if not q.returncode else q.stderr)
    if DRY:
        print('ESP', len(json.dumps(r[6])), len(json.dumps(ES['res'])), [json.dumps(m) for m in r[6]['m'] if m['st'] == 'in']); [print('@@ E', json.dumps(m)) for m in r[6]['m'] if m['k'] not in SIM or m['st'] == 'in'][:40]; print('@@ R', len(ES['res']), list(ES['res'].items())[-5:])
        print('FAN', json.dumps(r[4])[:300]); M = r[5]['m']; print('TEN', len(json.dumps(r[5])), len(M)); [print('  ', json.dumps(m)) for m in [x for x in M if x['st'] == 'in'][:9] + [x for x in M if x['st'] == 'pre'][:5] + [x for x in M if x['st'] == 'post'][:7] + [x for x in M if x.get('x')][:6]]
        i = max(r[1], key=lambda k: len(json.dumps(r[1][k]))); print('BIG', i, len(json.dumps(r[1][i]))); print('MAIN', len(json.dumps(r[0])), json.dumps(r[0])[:200]); print('TOK', len(json.dumps(r[2])), json.dumps(r[2])[:100])
