import contextlib, csv, datetime as dt, io, json, os, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
APP = 'https://raw.githubusercontent.com/johnsondheim122-dotcom/fantasy/main/lines.json'
SITE = '/tmp/graph_lines.json'
ts = lambda s: dt.datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()

def run(out, src=None):
    import odds_graph as og
    D = json.load(open(src)) if src else json.load(urllib.request.urlopen(f'{APP}?t={int(time.time())}', timeout=60))
    wk, base = (D['curWeek'], ts(D['checked']))
    G = D.get(f'fantasy{wk}') or []
    kick = {}
    for r in csv.DictReader(open(og.grab('https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv', '/tmp/nfv/games_blend.csv', 24))):
        if r['season'] == '2026' and r['week'] == str(wk) and r['gametime']:
            kick[f"{og.T(r['away_team'])} @ {og.T(r['home_team'])}"] = dt.datetime.fromisoformat(f"{r['gameday']}T{r['gametime']}:00").replace(tzinfo=og.ET).timestamp()
    shown = {p['g'] for g in G for p in g.get('plays') or [] if p['fin']}
    new = [k for k, t in kick.items() if t < time.time() and k not in shown and (t > base - 5 * 3600)]
    if not new:
        return 'no game since the board was posted'
    D['changes'] = []
    D[f'fantasy{wk}'] = [g for g in G if not g.get('final')]
    json.dump(D, open(SITE, 'w'))
    os.environ['SB_SITE'], sys.argv = (SITE, ['odds_graph.py', str(wk)])
    log = io.StringIO()
    with contextlib.redirect_stdout(log):
        og.main()
    N, g_ = (json.load(open(SITE)), {})
    for g in N[f'fantasy{wk}']:
        key = '|'.join((t['n'] for t in g['teams']))
        old = {p['g'] for p in next((x for x in G if '|'.join((t['n'] for t in x['teams'])) == key)).get('plays') or [] if p['fin']}
        g_[key] = {'wp': [w for w in g['wp'] if ts(w[0]) > base and w[3] != 0], 'plays': [p for p in g.get('plays') or [] if p['g'] not in old]}
    json.dump({'wk': wk, 'base': D['checked'], 'at': int(time.time()), 'g': g_, 'win': N.get('gameWin', {}).get(str(wk), [])}, open(os.path.join(out, 'graph.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    bad = [l for l in log.getvalue().splitlines() if 'WARNING' in l]
    return f"{', '.join(new)}: {sum((len(v['wp']) for v in g_.values()))} steps, {sum((len(p['p']) for v in g_.values() for p in v['plays']))} plays" + (f' | {len(bad)} games without plays' if bad else '')
if __name__ == '__main__':
    print('graph:', run(sys.argv[1], *sys.argv[2:3]))
