"""Claude Is Sharp: how each tennis player has done over the last 60 days, for every match on now or coming up. Writes form.json"""
import json, math, re, time, unicodedata, datetime as dt, urllib.request, concurrent.futures as cf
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
past = [m for m in M.values() if ts(m) < now - 1800 and all(ids(m))]
def live(c): return get(K + 'live_data/batch?' + '&'.join('milestone_ids=' + m['id'] for m in c)).get('live_datas') or []
D = {}
with cf.ThreadPoolExecutor(6) as ex:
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
rk, RK = {}, {}
for l in ('atp', 'wta'):
    for x in ((get(f'https://site.api.espn.com/apis/site/v2/sports/tennis/{l}/rankings', 2).get('rankings') or [{}])[0].get('ranks') or []):
        RK[('m' if l == 'atp' else 'w', x['athlete'].get('displayName') or '')] = x['current']; rk[''.join(c for c in (x['athlete'].get('displayName') or '').lower() if c.isalpha())] = x['current']
# our own rating: everyone starts from their official rank or the level they play at, then moves with every singles result, more for beating someone better
tour = lambda m: 'w' if m['details'].get('gender') == 'women' or m['details'].get('tour') == 'WTA' else 'm'
def level(m):
    n = m['details'].get('tournament_name') or ''; t = json.dumps(m.get('related_event_tickers') or ''); x = re.search(r'\b[MW](\d\d\d?)\b', n)
    if x: return {15: 1300, 25: 1390, 35: 1390, 50: 1470, 60: 1500, 75: 1530, 80: 1530, 100: 1580}.get(int(x[1]), 1450)
    return 1600 if re.search('CHALL|125', t + n, re.I) else 1800
nm = lambda s: ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if c.isalpha() and c.isascii())
EL, NG, GE, HIT, NAME = {}, {}, {}, [0, 0, 0.0], {}
SUR = {}
for (g, n), v in RK.items(): SUR.setdefault((g, nm(n.split()[-1])), []).append(v)
FULL = {(g, nm(n)): v for (g, n), v in RK.items()}
def off(m, name):  # official rank. A bare last name only counts on the main tours and when just one ranked player has it
    g = tour(m); r = FULL.get((g, nm(name))); one = SUR.get((g, nm(name))) or []
    return r or (one[0] if len(one) == 1 and ' ' not in name.strip() and m['details'].get('tour') != 'ITF' else None)
OFF = {}
S1 = [m for m in sorted(past, key=ts) if m.get('type') == 'tennis_tournament_singles' and (D.get(m['id']) or {}).get('winner') in ids(m)]; LV = {}
for m in S1:
    n = (m.get('title') or ' vs ').split(' vs ')
    for p, q in zip(ids(m), (n[0], n[-1])): LV.setdefault(p, []).append(level(m)); GE[p] = tour(m); NAME[p] = nm(q); OFF[p] = OFF.get(p) or off(m, q)
for p, L in LV.items():
    r = OFF.get(p); EL[p] = 2230 - 85 * math.log2(r) if r else sum(L) / len(L)
for ps in (0, 1):
    for m in S1:
        d = D[m['id']]; a, h = ids(m); w = d['winner']; l = h if w == a else a; e = 1 / (1 + 10 ** ((EL[l] - EL[w]) / 400))
        if ps and ts(m) > now - 10 * 86400: HIT[0] += e > .5; HIT[1] += 1; HIT[2] += (1 - e) ** 2
        if (d.get('match_status') or '') not in ('', 'ended', 'closed') and len(d.get('competitor1_round_scores') or []) < 2: continue
        k = (36 if ps else 24) / (1 + NG.get(w, 0) / 40); EL[w] += k * (1 - e); EL[l] -= k * (1 - e)
        for p in (w, l): NG[p] = NG.get(p, 0) + 1
POS = {}
for g in 'mw':
    L = sorted((p for p in EL if GE[p] == g and len(LV[p]) >= 3), key=lambda p: -EL[p])
    for i, p in enumerate(L): POS[p] = [i + 1, len(L)]
for m in soon:
    if m.get('type') != 'tennis_tournament_singles': continue
    q = out.get(m['id'].replace('-', '')[:14])
    if not q: continue
    a, h = ids(m); n = (m.get('title') or ' vs ').split(' vs ')
    for k, p, t in (('a', a, n[0]), ('h', h, n[-1])):
        if k in q and p in POS: q[k]['p'] = POS[p]
        r = OFF.get(p) or off(m, t)
        if k in q and r: q[k]['o'] = r
    if a in POS and h in POS: q['e'] = round(1 / (1 + 10 ** ((EL[h] - EL[a]) / 400)), 3)
print('rating called', HIT[0], 'of', HIT[1], 'in the last 10 days, brier', round(HIT[2] / max(1, HIT[1]), 3), {g: sum(v == g for v in GE.values()) for g in 'mw'})
if not out and soon: raise SystemExit('no results read, keep the old file')
json.dump({'at': int(now * 1000), 'm': out, 'rk': rk}, open('form.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print(len(M), 'matches,', len(soon), 'coming,', len(past), 'looked up,', len(out), 'with form,', len(rk), 'ranked, in', round(time.time() - now), 's')
