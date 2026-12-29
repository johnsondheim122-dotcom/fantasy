"""rankings and form for esports. Every result comes from the same place as the prices, kept for a month. The world ranks are Valve's own list (CS2) and OpenDota's team ratings (Dota 2)"""
import json, re, time, datetime as dt, urllib.request as U, urllib.parse, concurrent.futures as cf
REPO = 'johnsondheim122-dotcom/fantasy'; K = 'https://api.elections.kalshi.com/trade-api/v2/'; NOW = time.time()
KIND = {'KXEBASKETBALL': '2k', 'KXEFOOTBALL': 'mad', 'KXESOCCER': 'fc', 'KXCS2': 'cs2', 'KXDOTA2': 'dota', 'KXLOL': 'lol', 'KXVALORANT': 'val', 'KXRL': 'rl', 'KXR6': 'r6', 'KXOW': 'ow', 'KXCOD': 'cod', 'KXMLBB': 'mlbb'}; SIM = ('2k', 'mad', 'fc')
OVER = ('closed', 'ended', 'complete', 'completed', 'cancelled', 'canceled', 'abandoned')
def get(u, raw=False, tries=4):
    for i in range(tries):
        try:
            b = U.urlopen(U.Request(u, headers={'User-Agent': 'claude-is-sharp (personal play-money app)'}), timeout=25).read(); return b.decode() if raw else json.loads(b)
        except Exception as e:
            err = e; time.sleep(1.5 * (i + 1))
    print('miss', u[:110], err); return None
league = lambda s: re.sub(r'( (January|February|March|April|May|June|July|August|September|October|November|December))? 20\d\d.*$| Week #\d+.*$', '', s or '').strip()
def kind(m):
    for t in m.get('primary_event_tickers') or m.get('related_event_tickers') or []:
        for p, k in KIND.items():
            if t.startswith(p + 'GAME'): return k
who = lambda k, s: (re.search(r'\(([^()]+)\)\s*$', s or '') or [0, (s or '').strip()])[1] if k in SIM else (s or '').strip()
def main():
    H = (get(f'https://raw.githubusercontent.com/{REPO}/refs/heads/funny-feed/eshist.json', tries=1) or {}).get('h') or {}
    new = not H; back = 30 * 24 if new else 14; M = {}
    for a, b in ([(h, h - 120) for h in range(720, 0, -120)] if new else [(back, 0)]):
        cur = ''; iso = lambda h: dt.datetime.fromtimestamp(NOW - h * 3600, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        for _ in range(60):
            j = get(f'{K}milestones?limit=500&type=esports_match&minimum_start_date={iso(a)}{cur}')
            if not j: break
            for m in j['milestones']:
                k = kind(m); ts = dt.datetime.fromisoformat(m['start_date'].replace('Z', '+00:00')).timestamp()
                if k and ts < NOW and m['id'].replace('-', '')[:14] not in H and (k not in SIM or ts > NOW - 10 * 86400): M[m['id']] = (k, ts, m['details'], m.get('title') or '')
            if not j.get('cursor'): break
            cur = '&cursor=' + j['cursor']
        if new: break
    ids = list(M); D = {}
    def pull(c):
        j = get(K + 'live_data/batch?' + '&'.join('milestone_ids=' + i for i in c)); time.sleep(.15)
        for x in (j or {}).get('live_datas') or []: D[x['milestone_id']] = x.get('details') or {}
    with cf.ThreadPoolExecutor(4) as ex: list(ex.map(pull, [ids[i:i + 60] for i in range(0, len(ids), 60)]))
    for i, x in D.items():
        k, ts, d, t = M[i]; s = str(x.get('status') or '').lower()
        if s in OVER[-3:] or s not in OVER: continue
        q = (t or '').split(' vs '); a, h = d.get('away_team_name') or (len(q) == 2 and q[1].strip()), d.get('home_team_name') or (len(q) == 2 and q[0].strip())
        if not a or not h: continue
        r = [int(ts), k, league(d.get('tournament_name')), who(k, a), who(k, h), int(x.get('away_score') or 0), int(x.get('home_score') or 0)]
        if r[5] == r[6] and (k != 'fc') : continue
        H[i.replace('-', '')[:14]] = r
    H = {i: v for i, v in H.items() if v[0] > NOW - (10 if v[1] in SIM else 30) * 86400}
    print('milestones', len(M), 'details', len(D), 'history', len(H)); return H
norm = lambda s: re.sub(r'[^a-z0-9]', '', re.sub(r'\b(team|esports?|gaming|clan|club)\b', '', s.lower())) or re.sub(r'[^a-z0-9]', '', s.lower())
def ranks(old):
    """Valve's own world standings for Counter-Strike, OpenDota's ratings for Dota. Checked every six hours; a failed look keeps the last list"""
    if NOW * 1000 - old.get('at', 0) < 6 * 36e5 and old.get('cs2') and old.get('dota'): return old
    R = {**old, 'at': int(NOW * 1000)}; B = 'https://api.github.com/repos/ValveSoftware/counter-strike_regional_standings/contents/live/'; y = time.gmtime(NOW).tm_year
    f = sorted([x for v in ((y, y - 1) if time.gmtime(NOW).tm_mon < 3 else (y,)) for x in get(B + str(v), tries=1) or [] if 'global' in x['name']], key=lambda x: x['name'])[-1:]
    if f:
        q = {}
        for n, t in re.findall(r'^\|\s*(\d+)\s*\|\s*\d+\s*\|\s*(.+?)\s*\|', get(f[0]['download_url'], raw=True) or '', re.M): q.setdefault(norm(t), int(n))
        if len(q) > 50: R['cs2'] = q; R['cs2d'] = f[0]['name'][-13:-3].replace('_', '-')
    j = get('https://api.opendota.com/api/teams', tries=2)
    if j:
        L = sorted([t for t in j if (t.get('last_match_time') or 0) > NOW - 90 * 86400 and t.get('name')], key=lambda t: -(t.get('rating') or 0)); q = {}
        for n, t in enumerate(L, 1): q.setdefault(norm(t['name']), n)
        if len(q) > 30: R['dota'] = q
    return R
def forms(H, rk):
    S = {}; P = {}; T = {}
    for v in sorted(H.values(), key=lambda v: v[0]):
        ts, k, lg, a, h, x, y = v[:7]
        if k in SIM:
            L = S.setdefault(k + '|' + lg, {})
            for me, op, f, g in ((a, h, x, y), (h, a, y, x)): L.setdefault(me, []).append([ts, op, f, g])
            z = P.setdefault(k + '|' + lg, {}).setdefault('|'.join(sorted((a, h))), []); z.append([ts, x, y] if a < h else [ts, y, x])
        else:
            for me, op, f, g in ((a, h, x, y), (h, a, y, x)): T.setdefault(k, {}).setdefault(me, []).append([ts, op, f, g, lg])
    rec = lambda G: [sum(g[2] > g[3] for g in G), sum(g[2] < g[3] for g in G), sum(g[2] == g[3] for g in G)]; out = {}
    for k, L in S.items():
        R = {}
        for n, G in L.items():
            w, l, d = rec(G); R[n] = [0, w, l, d, round(sum(g[2] for g in G) / len(G), 1), round(sum(g[3] for g in G) / len(G), 1), G[-10:][::-1]]
        O = sorted([n for n in R if sum(R[n][1:4]) >= 8], key=lambda n: -(R[n][1] + R[n][3] / 2 + 3) / (sum(R[n][1:4]) + 6))
        for i, n in enumerate(O, 1): R[n][0] = i
        out[k] = {'n': len(O), 'r': R, 'p': {q: [sum(g[1] > g[2] for g in G), sum(g[1] < g[2] for g in G), sum(g[1] == g[2] for g in G), G[-5:][::-1]] for q, G in P[k].items()}}
    pro = {k: {n: [(rk.get(k) or {}).get(norm(n), 0), *rec(G)[:2], G[-10:][::-1]] for n, G in L.items()} for k, L in T.items()}
    return {'at': int(NOW * 1000), 's': out, 't': pro, 'rk': rk}
if __name__ == '__main__':
    F = f'https://raw.githubusercontent.com/{REPO}/refs/heads/funny-feed/'; H = main(); rk = ranks((get(F + 'esform.json', tries=1) or {}).get('rk') or {}); D = lambda x, f: json.dump(x, open(f, 'w'), separators=(',', ':'), ensure_ascii=False)
    if len(H) < 200: raise SystemExit('too few results')
    D({'at': int(NOW * 1000), 'h': H}, 'eshist.json'); D(forms(H, rk), 'esform.json')
