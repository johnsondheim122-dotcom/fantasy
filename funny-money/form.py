"""Claude Is Sharp: how each tennis player has done over the last 60 days, for every match on now or coming up. Writes form.json"""
import json, time, datetime as dt, urllib.request, concurrent.futures as cf
K = 'https://api.elections.kalshi.com/trade-api/v2/'; now = time.time(); DAYS = 60
iso = lambda h: dt.datetime.fromtimestamp(now + h * 3600, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def get(u, tries=4):
    for i in range(tries):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'curl/8.5.0'}), timeout=25).read())
        except Exception as e: err = e; time.sleep(1.2 * (i + 1))
    print('failed', u[:110], err); return {}
M = {}
for ty in ('singles', 'doubles'):
    cur = ''
    for _ in range(40):
        j = get(f'{K}milestones?limit=500&type=tennis_tournament_{ty}&minimum_start_date={iso(-24 * DAYS)}{cur}'); L = j.get('milestones') or []
        for m in L: M[m['id']] = m
        if not L or not j.get('cursor'): break
        cur = '&cursor=' + j['cursor']
ts = lambda m: dt.datetime.fromisoformat(m['start_date'].replace('Z', '+00:00')).timestamp()
ids = lambda m: (m['details'].get('first_competitor_id'), m['details'].get('second_competitor_id'))
soon = [m for m in M.values() if now - 12 * 3600 < ts(m) < now + 40 * 3600 and all(ids(m))]; who = {p for m in soon for p in ids(m)}
past = [m for m in M.values() if ts(m) < now - 1800 and who & set(ids(m))]
def live(c): return get(K + 'live_data/batch?' + '&'.join('milestone_ids=' + m['id'] for m in c)).get('live_datas') or []
D = {}
with cf.ThreadPoolExecutor(4) as ex:
    for L in ex.map(live, [past[i:i + 60] for i in range(0, len(past), 60)]):
        for x in L: D[x['milestone_id']] = x['details']
R = {p: [] for p in who}
for m in sorted(past, key=ts):
    d = D.get(m['id']) or {}; w = d.get('winner'); a, h = ids(m)
    if not w or w not in (a, h): continue
    A, H = d.get('competitor1_round_scores') or [], d.get('competitor2_round_scores') or []
    if d.get('competitor1_id') == h: A, H = H, A
    n = (m.get('title') or ' vs ').split(' vs '); st = d.get('match_status') or ''; bad = st not in ('', 'ended', 'closed')
    sets = [(p.get('score') or 0, q.get('score') or 0) for p, q in zip(A, H)]
    if not sets: continue
    for p, i, opp, on in ((a, 0, h, n[-1]), (h, 1, a, n[0])):
        if p in R: R[p].append({'id': m['id'], 't': int(ts(m)), 'w': w == p, 'o': on.strip(), 'oi': opp, 's': [(s[i], s[1 - i]) for s in sets], 'x': bad, 'tn': m['details'].get('tournament_name') or ''})
def card(p, skip):
    L = [r for r in R[p] if r['id'] != skip]
    if not L: return None
    F = [r for r in L if not r['x']]; one = [r for r in F if r['s'][0][0] != r['s'][0][1]]; won1 = [r for r in one if r['s'][0][0] > r['s'][0][1]]; lost1 = [r for r in one if r['s'][0][0] < r['s'][0][1]]; full = [r for r in F if len(r['s']) in (3, 5)]
    n = lambda q: [sum(r['w'] for r in q), len(q)]
    return {'r': n(L), 'f1': n(won1), 'f0': n(lost1), 'd': n(full), 'l': [[r['t'], int(r['w']), r['o'], ' '.join(f'{x}-{y}' for x, y in r['s']) + (' ret.' if r['x'] else ''), r['tn']] for r in L[-6:][::-1]]}
out = {}
for m in soon:
    a, h = ids(m); q = {}
    for k, p in (('a', a), ('h', h)):
        c = card(p, m['id'])
        if c: q[k] = c
    b = [[r['t'], 'a' if r['w'] else 'h', ' '.join(f'{x}-{y}' for x, y in r['s']), r['tn']] for r in R[a] if r['oi'] == h and r['id'] != m['id']]
    if b: q['b'] = b[-5:][::-1]
    if q: out[m['id'].replace('-', '')[:14]] = q
rk = {}
for l in ('atp', 'wta'):
    for x in ((get(f'https://site.api.espn.com/apis/site/v2/sports/tennis/{l}/rankings', 2).get('rankings') or [{}])[0].get('ranks') or []):
        rk[''.join(c for c in (x['athlete'].get('displayName') or '').lower() if c.isalpha())] = x['current']
if not out and soon: raise SystemExit('no results read, keep the old file')
json.dump({'at': int(now * 1000), 'm': out, 'rk': rk}, open('form.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print(len(M), 'matches,', len(soon), 'coming,', len(past), 'looked up,', len(out), 'with form,', len(rk), 'ranked, in', round(time.time() - now), 's')
