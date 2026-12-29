"""rankings and form for esports. Every result comes from the same place as the prices, kept for a month. The world ranks are Valve's own list (CS2) and OpenDota's team ratings (Dota 2)"""
import json, re, time, datetime as dt, urllib.request as U, urllib.parse, concurrent.futures as cf
REPO = 'johnsondheim122-dotcom/fantasy'; K = 'https://api.elections.kalshi.com/trade-api/v2/'; NOW = time.time()
KIND = {'KXEBASKETBALL': '2k', 'KXEFOOTBALL': 'mad', 'KXESOCCER': 'fc', 'KXCS2': 'cs2', 'KXDOTA2': 'dota', 'KXLOL': 'lol', 'KXVALORANT': 'val', 'KXRL': 'rl', 'KXR6': 'r6', 'KXOW': 'ow', 'KXCOD': 'cod', 'KXMLBB': 'mlbb'}; SIM = ('2k', 'mad', 'fc')
OVER = ('ended', 'closed', 'complete', 'finished', 'final', 'finalized', 'cancelled', 'canceled', 'abandoned')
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
        a, h = d.get('away_team_name'), d.get('home_team_name')
        if not a or not h: continue
        r = [int(ts), k, league(d.get('tournament_name')), who(k, a), who(k, h), int(x.get('away_score') or 0), int(x.get('home_score') or 0)]
        if r[5] == r[6] and (k != 'fc') : continue
        if k in SIM:
            A, B = x.get('away_periods') or {}, x.get('home_periods') or {}; r.append([[A.get(f'period_{n}', 0), B.get(f'period_{n}', 0)] for n in range(1, 9) if f'period_{n}' in A or f'period_{n}' in B])
        H[i.replace('-', '')[:14]] = r
    H = {i: v for i, v in H.items() if v[0] > NOW - (10 if v[1] in SIM else 30) * 86400}
    print('milestones', len(M), 'details', len(D), 'history', len(H)); return H
if __name__ == '__main__':
    H = main(); json.dump({'at': int(NOW * 1000), 'h': H}, open('eshist.json', 'w'), separators=(',', ':'), ensure_ascii=False)
