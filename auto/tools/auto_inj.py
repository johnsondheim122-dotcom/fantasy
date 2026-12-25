import datetime as dt, gzip, html, json, re, statistics, sys, threading, time, urllib.request
YEAR = 2026
ET = dt.timezone(dt.timedelta(hours=-5))
SLEEPER = 'https://api.sleeper.app/v1/players/nfl'
CBS = 'https://www.cbssports.com/nfl/injuries/'
ESPN = 'https://site.api.espn.com/apis/site/v2/sports/football/nfl/injuries'
SCHEDULE = 'https://api.sleeper.app/scores/nfl/regular/%d/%d'
TEAMS = {'JAC': 'JAX', 'WSH': 'WAS', 'LA': 'LAR'}
ZERO = ('Out', 'IR', 'PUP', 'NFI', 'Suspended', 'Inactive')
DAYS = ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')

def _get(url, limit=15):
    end = time.time() + limit
    q = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept-Encoding': 'gzip'})
    with urllib.request.urlopen(q, timeout=min(10, limit)) as r:
        parts = []
        while True:
            b = r.read1(65536)
            if not b:
                break
            parts.append(b)
            if time.time() > end:
                raise TimeoutError(url)
        data, packed = (b''.join(parts), r.headers.get('Content-Encoding') == 'gzip')
    return (gzip.decompress(data) if packed else data).decode('utf-8', 'replace')

def key(name):
    w = re.sub('[^a-z ]', '', name.lower().replace('-', ' ')).split()
    return ' '.join((x for x in w if x not in ('jr', 'sr', 'ii', 'iii', 'iv', 'v')))

def find(names, name, team=None, pos=None):
    k = key(name)
    same = [n for n, v in names.items() if key(n) == k and (not team or v[1] == team) and (not pos or v[0] == pos)]
    if not same and team and k:
        same = [n for n, v in names.items() if v[1] == team and (not pos or v[0] == pos) and (key(n).split()[-1] == k.split()[-1]) and (key(n)[0] == k[0])]
    return same[0] if len(same) == 1 else None

def status_word(s):
    s = (s or '').strip().lower()
    for pat, w in (('injured reserve|^ir\\b', 'IR'), ('physically unable|^pup', 'PUP'), ('non.football|^nfi', 'NFI'), ('^sus', 'Suspended'), ('^out\\b|^dnr', 'Out'), ('^inactive|^na$', 'Inactive'), ('^doubtful', 'Doubtful'), ('^questionable|^day.to.day|^gtd', 'Questionable')):
        if re.search(pat, s):
            return w
    return None
_PLAY = '(?:play|suit up|be available|be active|go|return|start)\\b'
WORDING = [(tag, re.compile(p, re.I)) for tag, p in ((None, "\\b(?:(?:has|have|is|was)(?: not|n't)(?: yet| been| officially)*|not(?: yet| been| officially)*|yet to be) ruled out\\b"), (None, '\\b(?:could|may|might) (?:still )?be ruled out\\b'), ('yes', f"\\b(?:not|isn't) (?:expected|likely|going) to (?:miss|be ruled out|sit)\\b|\\bunlikely to (?:miss|sit|be ruled out)\\b|\\bshould(?: not|n't) miss\\b"), ('unlikely', f"\\b(?:not|isn't) (?:\\w+ly )?(?:expected|likely|going|on track) to {_PLAY}|\\bunlikely to {_PLAY}|\\b(?:is|remains|looks|seems) (?:\\w+ly )?unlikely\\b|\\bexpected to (?:miss|sit|be out|be sidelined|be ruled out|be inactive)\\b|\\b(?:likely|set) to (?:miss|sit)\\b|\\bshould(?: not|n't) play\\b|\\bnot expecting (?:him )?to play\\b"), ('out', "\\b(?:ruled out|will not (?:play|suit up|be active)|won't (?:play|suit up|be active)|will (?:miss|sit out)|has been declared out|(?:is|listed as) inactive)\\b"), ('gtd', '\\b(?:game[- ]time (?:decision|call)|coin[- ]flip|not (?:yet )?(?:a lock|certain|guaranteed) to play|(?:uncertain|unclear|undetermined) (?:if|whether) (?:he|\\w+)(?: will| can)? play|will play if\\b)'), ('will', '\\b(?:will (?:play|suit up|start|be active)|is (?:set|going) to (?:play|start|suit up)|(?:has been |was |is )?cleared to play)\\b(?! if)'), ('yes', f'\\b(?:expected|likely|on track|trending toward|slated|hopes? to|planning|plans) (?:to )?(?:play|suit up|be available|be active|start|playing)\\b|\\bshould (?:be able to )?(?:play|suit up)\\b|\\btrending (?:in the right direction|up)\\b'))]
PRACTICE = [(lv, re.compile(p, re.I)) for lv, p in (('dnp', "\\bdid(?: not|n't) (?:practice|participate)\\b|\\bdidn't practice\\b|\\bmissed (?:\\w+day(?:'s)? )?practice\\b|\\b(?:sat out|absent from) (?:\\w+day(?:'s)? )?practice\\b|\\bnon[- ]participant\\b|\\bDNP\\b|\\bno practice\\b"), ('full', '\\bfull(?:y)? (?:practice|participant|participation)\\b|\\bpractic(?:ed|ing) (?:in full|fully)\\b|\\bfully participated\\b|\\bparticipated (?:in )?full'), ('limited', '\\blimited (?:\\w+ )?(?:practice|participant|participation)\\b|\\bpractic(?:ed|ing) (?:on a )?(?:limited|in (?:a )?limited)\\b|\\b(?:was|remained) (?:a )?limited\\b|^limited\\b|^LP\\b'), ('dnp', '^DNP\\b|^did not\\b'), ('full', '^full\\b|^FP\\b'))]
OLD = re.compile("\\blast (?:week|sunday|monday|thursday|saturday|game|season)|\\bprevious(?:ly)?\\b|\\bruled out (?:of|for the (?:rest|remainder))\\b|\\b(?:rest|remainder) of (?:the|sunday's|monday's|thursday's|saturday's) (?:game|contest)\\b|\\bwill not return\\b|\\bwon't return\\b", re.I)

def about(text, name, others, wk):
    mine = key(name).split()[-1]
    rest = {key(n).split()[-1] for n in others if n != name} - {mine}
    text = re.sub('\\b(Jr|Sr|St|vs|No|Dr|[A-Z])\\.', '\\1', text.replace('’', "'"))
    subject, out = (True, [])
    for sent in re.split('(?<=[.!?])\\s+', text):
        for piece in re.split(';|,? (?:but|while|although|though|whereas|however|and (?=[A-Z]))\\b', sent):
            who = []
            for m in re.finditer("\\b[A-Z][A-Za-z'\\-]+(?: [A-Z][A-Za-z'\\-]+)?", piece):
                w = key(m[0]).split()
                if mine in w:
                    who.append((m.start(), True))
                elif w and (rest & set(w) or (re.match("\\s*(?:\\([A-Za-z]+\\)\\s*)?(?:is|was|will|has|had|won't|isn't|did|didn't|remains|could|should)\\b", piece[m.end():]) and len(w) == 2)):
                    who.append((m.start(), False))
            if who:
                subject = who[0][1]
                if not all((x for _, x in who)) and any((x for _, x in who)):
                    keep = [piece[a:next((b for b, _ in who if b > a), len(piece))] for a, x in who if x]
                    subject, piece = (who[-1][1], ' '.join(keep))
                elif not subject:
                    continue
            elif not subject:
                continue
            wks = [int(x) for x in re.findall('\\bWeek (\\d+)', piece)]
            if OLD.search(piece) or (wks and wk not in wks):
                continue
            out.append(piece.strip())
    return out

def wording(pieces):
    got = None
    for s in pieces:
        for tag, rx in WORDING:
            if rx.search(s):
                got = tag or got
                s = rx.sub(' # ', s)
    return got

def practice_words(pieces, when, start):
    out = []
    for s in pieces:
        hits = []
        for lv, rx in PRACTICE:
            for m in rx.finditer(s):
                if not any((m.start() < e and m.end() > b for b, e, _ in hits)):
                    hits.append((m.start(), m.end(), lv))
        hits.sort()
        for i, (b, e, lv) in enumerate(hits):
            part = s[b if i else 0:hits[i + 1][0] if i + 1 < len(hits) else len(s)]
            for d in [d for d in DAYS if re.search(f'\\b{d}\\b', part)] or [None]:
                t = when
                if d:
                    x = dt.datetime.fromtimestamp(when, ET)
                    x = x - dt.timedelta(days=(x.weekday() - DAYS.index(d)) % 7)
                    t = x.replace(hour=16, minute=0, second=0, microsecond=0).timestamp()
                if t >= start:
                    out.append((t, lv))
    return out

def _row(n, src, status, when, part, text, names, wk, start, practice_text=''):
    fresh = when >= start
    pieces = about(text, n, names, wk) if fresh else []
    prac = practice_words(pieces + (about(practice_text, n, names, wk) if fresh else []), when, start)
    return {'n': n, 'src': src, 'status': status, 'when': when, 'part': (part or '').strip().lower(), 'say': wording(pieces), 'prac': prac}

def read_sleeper(names, wk, start):
    try:
        out = []
        for x in json.loads(_get(SLEEPER)).values():
            name = x.get('full_name') or f"{x.get('first_name')} {x.get('last_name')}"
            tm = TEAMS.get(x.get('team'), x.get('team'))
            n = tm and find(names, name, tm, x.get('position'))
            if not n:
                continue
            st, p = (status_word(x.get('injury_status')), x.get('practice_participation') or '')
            if not st and (not p):
                continue
            when = (x.get('news_updated') or 0) / 1000
            if st in ('Out', 'Doubtful', 'Questionable') and when < start:
                st = None
            r = _row(n, 'sleeper', st, when, x.get('injury_body_part'), x.get('injury_notes') or '', names, wk, start, f"{p}. {x.get('practice_description') or ''}")
            if r['status'] or r['prac'] or r['say']:
                out.append(r)
        return out
    except Exception:
        return []

def parse_cbs(page, names, wk, start, now):
    out, rows = ([], 0)
    for table in re.split('class="TableBase-title', page)[1:]:
        m = re.search('/nfl/teams/([A-Z]{2,3})/', table)
        tm = TEAMS.get(m[1], m[1]) if m else None
        for tr in re.findall('<tr class="TableBase-bodyTr[^"]*">(.*?)</tr>', table, re.S):
            td = [' '.join(html.unescape(re.sub('<[^>]+>', ' ', c)).split()) for c in re.findall('<td[^>]*>(.*?)</td>', tr, re.S)]
            nm = re.search('CellPlayerName--long.*?<a[^>]*>(.*?)</a>', tr, re.S)
            if len(td) < 5 or not nm:
                continue
            rows += 1
            n = find(names, html.unescape(nm[1]), tm, td[1] or None) or find(names, html.unescape(nm[1]), tm)
            if not n:
                continue
            d = re.search('([A-Z][a-z]{2}) (\\d{1,2})$', td[2])
            when = start
            if d:
                month = dt.datetime.strptime(d[1], '%b').month
                when = dt.datetime(YEAR + (month < 7), month, int(d[2]), 12, tzinfo=ET).timestamp()
            text, st, prac = (td[4], None, [])
            m = re.search('\\b(Questionable|Doubtful|Out|Inactive|IR|NFI-R|PUP-R|Suspended) for Week (\\d+)', text)
            if re.match('IR\\b|Injured Reserve', text):
                st = 'IR'
            elif text.startswith('Physically Unable'):
                st = 'PUP'
            elif m and int(m[2]) == wk:
                st = status_word(m[1])
            elif text.startswith('Suspended'):
                st = 'Suspended'
            if st and (not m or int(m[2]) == wk):
                prac = practice_words([text.split('. ')[0]], now, start)
                when = max([when] + [t for t, _ in prac])
            if st:
                out.append({'n': n, 'src': 'cbs', 'status': st, 'when': when, 'part': td[3].lower(), 'say': None, 'prac': prac})
    return (out, rows)

def read_cbs(names, wk, start):
    try:
        return parse_cbs(_get(CBS), names, wk, start, time.time())
    except Exception:
        return ([], 0)

def parse_espn(data, names, wk, start):
    out, rows = ([], 0)
    for team in (data or {}).get('injuries') or []:
        for i in (team or {}).get('injuries') or []:
            try:
                rows += 1
                a, det = (i.get('athlete') or {}, i.get('details') or {})
                ab = (a.get('team') or {}).get('abbreviation')
                n = find(names, a.get('displayName') or '', TEAMS.get(ab, ab), (a.get('position') or {}).get('abbreviation'))
                if not n:
                    continue
                st = status_word(i.get('status')) or status_word((det.get('fantasyStatus') or {}).get('abbreviation'))
                try:
                    when = dt.datetime.fromisoformat(i['date'].replace('Z', '+00:00')).timestamp()
                except Exception:
                    when = 0
                if st in ('Out', 'Doubtful', 'Questionable') and when < start:
                    st = None
                r = _row(n, 'espn', st, when, det.get('type'), i.get('shortComment') or '', names, wk, start)
                if r['status'] or r['prac'] or r['say']:
                    out.append(r)
            except Exception:
                continue
    return (out, rows)

def read_espn(names, wk, start):
    try:
        return parse_espn(json.loads(_get(ESPN)), names, wk, start)
    except Exception:
        return ([], 0)

def read_practice(rows):
    out = {}
    try:
        by = {}
        for r in rows:
            for t, lv in r['prac']:
                day = dt.datetime.fromtimestamp(t, ET).date()
                by.setdefault(r['n'], {}).setdefault(day, []).append(lv)
        order = {'dnp': 0, 'limited': 1, 'full': 2}
        said = {'dnp': 'missed practice', 'limited': 'limited practice', 'full': 'full practice'}
        for n, days in by.items():
            seq = [(d, sorted(v, key=order.get)[len(v) // 2]) for d, v in sorted(days.items())]
            d, lv = seq[-1]
            words = f'{said[lv]} {d:%A}'
            if len(seq) > 1:
                a, b = (order[seq[-2][1]], order[lv])
                words += ', up from ' + said[seq[-2][1]] if b > a else ', down from ' + said[seq[-2][1]] if b < a else ''
            out[n] = (lv, words)
    except Exception:
        pass
    return out

def read_markets(name, team, books, names, game_day):
    try:
        if not books:
            return None
        c = books.get(name)
        if c and c >= 3:
            return 'up'
        if game_day and (not c) and (names[name][0] != 'K') and (c == 0 or any((books.get(o) for o, v in names.items() if o != name and v[1] == team))):
            return 'gone'
    except Exception:
        pass
    return None

def schedule(wk):
    try:
        games, kicks = ({}, [])
        for g in json.loads(_get(SCHEDULE % (YEAR, wk), 8)):
            m, k = (g.get('metadata') or {}, (g.get('start_time') or 0) / 1000)
            over = str(g.get('status')).lower() in ('complete', 'post_game', 'final', 'closed')
            for t in (m.get('home_team'), m.get('away_team')):
                games[TEAMS.get(t, t)] = (over, k)
            if k:
                kicks.append(k)
        first = dt.datetime.fromtimestamp(min(kicks), ET)
        tue = first - dt.timedelta(days=(first.weekday() - 1) % 7)
        return (games, tue.replace(hour=0, minute=0, second=0, microsecond=0).timestamp())
    except Exception:
        return ({}, time.time() - 4 * 86400)

def chance(status, say, last):
    if status in ZERO:
        return 0.0
    if status == 'Doubtful':
        return 0.03
    if say == 'out':
        return 0.0
    if status == 'Questionable':
        p = {'full': 0.95, 'limited': 0.8, 'dnp': 0.35, None: 0.7}[last]
    elif say:
        p = 0.97
    else:
        return {'full': 0.97, 'limited': 0.9, 'dnp': 0.7, None: 1.0}[last]
    if say == 'will':
        return max(p, 0.97)
    if say == 'yes':
        return max(p, 0.9)
    if say == 'gtd':
        return (p + 0.5) / 2
    if say == 'unlikely':
        return min(p, 0.12)
    return p

def combine(rows, practice, market):
    last, words = practice or (None, '')
    say_rows = sorted((r for r in rows if r['say']), key=lambda r: r['when'])
    say = say_rows[-1]['say'] if say_rows else None
    off = [r for r in rows if r['status']]
    if off:
        day = lambda r: dt.datetime.fromtimestamp(r['when'], ET).date()
        top = [r for r in off if day(r) == max(map(day, off))]
        vals = [chance(r['status'], say, last) for r in top]
        p = statistics.median(vals)
        status = min(top, key=lambda r: (abs(chance(r['status'], say, last) - p), r['src'] != 'cbs'))['status']
    elif say or last:
        p = chance(None, say, last)
        status = {'out': 'Out', 'unlikely': 'Unlikely', 'gtd': 'Game-time', 'will': 'Expected', 'yes': 'Expected', None: 'Practice'}[say]
    else:
        return None
    agree = sum((1 for r in rows if r['status'] == status or not off))
    if market and 0 < p < 1 and (status not in ('Doubtful',)):
        if market == 'up':
            p += (1 - p) * 0.15
            agree += p > 0.5
        else:
            p *= 0.85
            agree += p < 0.5
    part = next((r['part'] for r in sorted(rows, key=lambda r: -r['when']) if r['part'] and r['part'] != 'undisclosed'), '')
    why = [{'personal': 'personal reasons'}.get(part, part), '' if status in ('IR', 'PUP', 'NFI', 'Suspended') else words, {'out': 'reported out', 'unlikely': 'reported unlikely to play', 'gtd': 'game-time decision', 'will': 'reported he will play', 'yes': 'reported expected to play', None: ''}[say] if status not in ZERO else '', {'up': 'lines up at the sportsbooks', 'gone': 'no sportsbook line on game day', None: ''}[market] if 0 < p < 1 else '']
    return [round(float(p), 2), status, ', '.join((x for x in why if x)) or 'on the injury report', max(1, int(agree))]

def last_good(keep, got, now):
    try:
        old = json.load(open(keep))
    except Exception:
        old = {}
    for k in ('sleeper', 'cbs', 'espn'):
        if got.get(k) and (got[k][1] if k != 'sleeper' else got[k]):
            old[k] = [now, got[k]]
        elif k in old and now - old[k][0] < 12 * 3600:
            got[k] = old[k][1]
            print('FAILED', k, 'injuries, using the ones from', round((now - old[k][0]) / 60), 'minutes ago')
    json.dump(old, open(keep, 'w'))

def read(names, wk, books=None, keep=None):
    now, got = (time.time(), {'schedule': ({}, time.time() - 4 * 86400)})
    out = {'at': int(now), 'p': {}, 'src': {}}
    try:
        got['schedule'] = schedule(wk)
        games, start = got['schedule']
        jobs = {'sleeper': read_sleeper, 'cbs': read_cbs, 'espn': read_espn}
        ts = {k: threading.Thread(target=lambda k=k, f=f: got.__setitem__(k, f(names, wk, start)), daemon=True) for k, f in jobs.items()}
        for t in ts.values():
            t.start()
        for t in ts.values():
            t.join(max(0, now + 19 - time.time()))
        if keep:
            last_good(keep, got, now)
        sl = got.get('sleeper') or []
        cbs, ncbs = got.get('cbs') or ([], 0)
        espn, nespn = got.get('espn') or ([], 0)
        rows = sl + cbs + espn
        prac = read_practice(rows)
        today = dt.datetime.fromtimestamp(now, ET).date()
        seen = {r['n'] for r in rows} | {n for n, c in (books or {}).items() if c == 0 and n in names}
        for n in names:
            team = names[n][1]
            over, kick = games.get(team, (False, 0))
            if over or n not in seen:
                continue
            day = bool(kick) and dt.datetime.fromtimestamp(kick, ET).date() == today
            mine, mk = ([r for r in rows if r['n'] == n], read_markets(n, team, books, names, day))
            v = combine(mine, prac.get(n), mk)
            if not v and mk == 'gone' and (books.get(n) == 0):
                v = [0.85, 'No line', 'no sportsbook line on game day', 1]
            if v and v[0] < 1:
                out['p'][n] = v
        out['src'] = {'sleeper': len(sl), 'cbs': ncbs, 'espn': nespn, 'practice': len(prac), 'markets': sum((1 for c in (books or {}).values() if c))}
    except Exception:
        pass
    return out
if __name__ == '__main__':
    print(json.dumps(read({n: tuple(v[:2]) for n, v in json.load(open(sys.argv[2])).items()}, int(sys.argv[1])), indent=1))
