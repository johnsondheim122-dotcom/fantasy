import datetime as dt, glob, json, os, subprocess, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
B = '/tmp/pull/'
sys.path.insert(0, B + 'tools')
os.makedirs(B + 'closing', exist_ok=True)
SF = B + 'closing/sources.json'
SRC = json.load(open(SF)) if os.path.exists(SF) else {}
state = json.load(urllib.request.urlopen('https://api.sleeper.app/v1/state/nfl', timeout=60))
AHEAD = '--ahead' in sys.argv
if AHEAD:
    SF = B + 'closing/sources_next.json'
    SRC = json.load(open(SF)) if os.path.exists(SF) else {}
    os.environ['SB_BLEND'] = B + 'closing/blend_ahead.json'
import auto_board
BOARD = auto_board.current()
WK = BOARD['curWeek'] + AHEAD
if state['season_type'] != 'regular' or not 16 <= WK <= 17 or int(state['week']) > 18:
    sys.exit('season over')
sys.argv = [sys.argv[0], str(WK)]
import chrome_pull as cp, blend, implied, auto_desk, inj_role
t0, now = (time.time(), int(time.time()))
keep = cp.keepers()
P = 'https://www.bettingpros.com/nfl/'
cbs = lambda *p: [cp.CBS_URL % (x, WK) for x in p]
JOBS = {'CBS projections': (cbs('QB', 'RB', 'K', 'WR', 'TE', 'DST'), 'CBS', 0, 25), 'Draft Sharks': ([f'https://www.draftsharks.com/weekly-rankings/{WK}/flex/ppr'], 'DS', 0, 25), 'PrizePicks and Underdog': ([P + 'odds/player-props/weekly-fantasy-points/'], 'FP', 9, 25), 'Public bets': (['https://www.scoresandodds.com/nfl/consensus-picks'], 'PUBLIC', 0, 25), 'Game lines': ([P + f'odds/?week={WK}', P + f'odds/total/?week={WK}'], 'BOOKS', 0, 0), 'Polymarket': (['https://gamma-api.polymarket.com/events?limit=1'], 'POLYMARKET', 0, 0), **{f'Props {p}': ([P + f'props/?positions={p}'], 'PROPS', p, 0) for p in ('QB', 'RB', 'WR', 'TE')}, **{f'OG {i + 1}': (['https://og.com/pro-football-hub/all'], 'OG', i, 0) for i in range(3)}}
if AHEAD:
    JOBS = {j: v for j, v in JOBS.items() if j in ('CBS projections', 'Draft Sharks', 'Game lines', 'Polymarket')}
due = {j: v for j, v in JOBS.items() if now - SRC.get(j, [0])[0] >= v[3] * 60}

def read(j):
    urls, kind, n, _ = JOBS[j]
    js = cp.script(kind, keep if kind in ('PROPS', 'FP', 'OG') else '', n)
    a = time.time()
    for _ in range(2):
        if time.time() - a > 30:
            break
        try:
            r = subprocess.run(['node', B + 'tools/headless.js'], input=json.dumps({'urls': urls, 'js': js}), capture_output=True, text=True, timeout=90)
            out = r.stdout.strip()
        except subprocess.TimeoutExpired:
            out = 'FAILED took too long'
        if out and 'FAILED' not in out:
            return out
    return 'FAILED ' + next((l for l in out.splitlines() if 'FAILED' in l), 'no answer')[:120]

def feed(j):
    if j == 'Kalshi':
        K = blend.kalshi(week=WK)
        json.dump(K, open(cp.C + f'kalshi_ladders_wk{WK}.json', 'w'))
        return f'{len(K)} players'
    return f'{len(blend.sleeper_picks(WK, fresh=True))} players'
SLOW, OUT, PID = ('PrizePicks and Underdog', '/tmp/fp_out.txt', '/tmp/fp_pid.txt')
busy = os.path.exists(PID) and time.time() - os.path.getmtime(PID) < 250 and os.path.exists('/proc/' + open(PID).read())
came = open(OUT).read().strip() if os.path.exists(OUT) and (not busy) else ''
if os.path.exists(OUT) and (not busy):
    os.remove(OUT)
if due.pop(SLOW, 0) and (not came) and (not busy):
    urls, kind, n, _ = JOBS[SLOW]
    with open('/tmp/fp_in.txt', 'w') as h:
        json.dump({'urls': urls, 'keep': keep}, h)
    q = subprocess.Popen(['timeout', '240', 'node', B + 'tools/headless_fp.js'], stdin=open('/tmp/fp_in.txt'), stdout=open(OUT, 'w'), stderr=subprocess.DEVNULL, start_new_session=True)
    open(PID, 'w').write(str(q.pid))
with ThreadPoolExecutor(5) as ex:
    web = {j: ex.submit(read, j) for j in due}
    api = {j: ex.submit(feed, j) for j in ('Kalshi', 'Sleeper')}
    web = {j: f.result() for j, f in web.items()}
if came:
    web[SLOW] = came
for j, f in api.items():
    try:
        SRC[j] = [now, f.result()]
    except Exception as e:
        print('FAILED', j, str(e)[:100])
for name in ('CBS projections', 'Draft Sharks', 'PrizePicks and Underdog', 'Public bets', 'Game lines', 'Polymarket', 'Props', 'OG 1', 'OG 2', 'OG 3'):
    got = {j: o for j, o in web.items() if j.startswith(name)}
    if not got:
        continue
    fail = [f'{j}: {o}' for j, o in got.items() if o.startswith('FAILED')]
    if not fail:
        try:
            cp.save('\n'.join(got.values()))
            for j, o in got.items():
                SRC[j] = [now, f"{o.count(';') + 1} rows"]
        except SystemExit as e:
            fail = [f'{name}: {e}']
        except Exception as e:
            fail = [f'{name}: {type(e).__name__} {str(e)[:100]}']
    print('\n'.join(('FAILED ' + x for x in fail)))
try:
    if now - SRC.get('VSiN articles', [0])[0] >= 25 * 60:
        SRC['VSiN articles'] = [now, auto_desk.vsin(WK, cp.C, implied.schedule(WK))]
except Exception as e:
    print('FAILED VSiN articles', type(e).__name__, str(e)[:100])
implied.implied(WK)
r = blend.blend(WK)
desk = auto_desk.desks(WK, r)
SRC = {k: v for k, v in SRC.items() if not k.startswith(('Pricer ', 'Injuries '))}
SRC.update({k: [now, v] for k, v in desk['src'].items()})
json.dump(SRC, open(SF, 'w'))
try:
    was = json.load(open(B + 'feed.json'))
    was = was.get('ro') or {} if was['wk'] == WK else {}
except Exception:
    was = {}
RO = inj_role.cuts(r['players'], desk['role'], was, {t for a, h, k in implied.schedule(WK) if k <= dt.datetime.now(k.tzinfo) for t in (a, h)})
print('fewer snaps:', len(RO), 'players')
if AHEAD:
    A = auto_board.ahead(WK, r, desk, RO)
    L = auto_board.look(BOARD, A)
    if L:
        json.dump(L, open(B + 'closing/look.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print('ahead:', len(A['b']), 'players,', '; '.join((f"{(g['sp'][0] if g['sp'] else 'even')} {g['ml'][0]:+d}/{g['ml'][1]:+d} {g['tot']}" for g in (L or {}).get('games', []))))
    sys.exit()

def book(have):
    f = cp.C + f'sleeper_book_wk{WK}.json'
    return {n: v for n, v in json.load(open(f)).items() if n in have} if os.path.exists(f) and SRC.get('Sleeper', [0])[0] == now else {}
out = {'at': now, 'wk': WK, 'took': round(time.time() - t0), 'p': {n: [round(v['blend'] - (v.get('cm') or 0) + desk['adj'].get(n, 0) - RO.get(n, [0])[0], 2), v['raw']] for n, v in r['players'].items()}, 'bk': book(r['players']), 'inj': desk['inj'], 'ro': RO, 'hurt': desk.get('hurt') or {}, 'iat': now, 'src': SRC}
try:
    q = sorted(glob.glob(cp.C + f'books_wk{WK}_*.json'), key=os.path.getmtime)
    q = [x for x in json.load(open(q[-1]))['books'].split(', ') if x] if q else []
    if q:
        out['bks'] = q
except Exception as e:
    print('FAILED book names', type(e).__name__, str(e)[:100])
try:
    q = json.load(open(B + 'closing/look.json'))
    if q['week'] == WK + 1:
        out['look'] = q
except FileNotFoundError:
    pass
try:
    out['bd'] = json.load(open(B + 'bd.json'))
except FileNotFoundError:
    pass
if len(out['p']) < 100:
    sys.exit('too few players, not published')
try:
    import auto_graph
    said = auto_graph.run(cp.C)
    print('graph:', said)
    if said.startswith('no game') and os.path.exists(cp.C + 'graph.json'):
        os.remove(cp.C + 'graph.json')
except Exception as e:
    print('FAILED graph', type(e).__name__, str(e)[:200])
try:
    import auto_props
    q = auto_props.run(WK)
    if q:
        out['lp'] = q
        out['src']['Live player props'] = [q['at'], f"{len(q['p'])} players"]
except Exception as e:
    print('FAILED live props', type(e).__name__, str(e)[:200])
try:
    import auto_lines
    out['imp'] = auto_lines.implied(WK)
    q = auto_lines.run(WK)
    if q:
        out['lg'] = q
        out['src']['Live game lines'] = [q['at'], ', '.join((f'{g}: Polymarket {a}, Kalshi {b}, books {c}' for g, (a, b, c) in q['n'].items()))]
except Exception as e:
    print('FAILED live lines', type(e).__name__, str(e)[:200])
if os.path.exists(cp.C + 'graph.json'):
    s = open(cp.C + 'graph.json').read()
    open(B + 'graph.json', 'w').write(s)
    out['gat'] = json.loads(s)['at']
try:
    import auto_photos
    q = auto_photos.run(cp.C)
    if q:
        out['ph'] = q
except Exception as e:
    print('FAILED photos', type(e).__name__, str(e)[:100])
try:
    q = json.load(open(B + 'gap.json'))
    if now - q['at'] < 3600:
        out['gap'] = q
except Exception:
    pass
json.dump(out, open(B + 'feed.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print(f"feed: {len(out['p'])} players, {sum((now - v[0] < 2400 for v in SRC.values()))} of {len(SRC)} desks fresh, {out['took']} seconds")
