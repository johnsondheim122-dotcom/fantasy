import datetime as dt, gzip, html, json, os, re, statistics, sys, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/tmp/pull/tools')
import inj_role
YEAR = 2026
ET = dt.timezone(dt.timedelta(hours=-5))
SLEEPER = 'https://api.sleeper.app/v1/players/nfl'
CBS = 'https://www.cbssports.com/nfl/injuries/'
ESPN = 'https://site.api.espn.com/apis/site/v2/sports/football/nfl/injuries'
WIRE = 'https://www.cbssports.com/fantasy/football/players/news/all/both/content/xhr/?page=%d'
NBC = 'https://www.nbcsports.com/fantasy/football/player-news?p=%d'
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
WORDING = [(tag, re.compile(p, re.I)) for tag, p in ((None, "\\b(?:(?:has|have|is|was)(?: not|n't)(?: yet| been| officially)*|not(?: yet| been| officially)*|yet to be) ruled out\\b"), (None, '\\b(?:could|may|might) (?:still )?be ruled out\\b'), ('yes', f"\\b(?:not|isn't) (?:expected|likely|going) to (?:miss|be ruled out|sit)\\b|\\bunlikely to (?:miss|sit|be ruled out)\\b|\\bshould(?: not|n't) miss\\b"), ('yes', "\\bbe (?:very |really )?(?:surprised|shocked) if (?:he|\\w+) (?:doesn't|didn't|does not|did not|isn't|misses|sits)\\b"), ('unlikely', '\\ball but rul(?:es?|ed|ing)(?: him| them| \\w+)? out\\b|\\bunrealistic\\b|\\bunlikely to practice (?:at all )?this week\\b'), ('will', "\\bnot (?:listed )?on the [\\w' ]{0,30}(?:final )?injury report\\b"), ('unlikely', f"\\b(?:not|isn't) (?:\\w+ly )?(?:expected|likely|going|on track) to {_PLAY}|\\bunlikely to {_PLAY}|\\b(?:is|remains|looks|seems) (?:\\w+ly )?unlikely\\b|\\bexpected to (?:miss|sit|be out|be sidelined|be ruled out|be inactive)\\b|\\b(?:likely|set) to (?:miss|sit)\\b|\\bshould(?: not|n't) play\\b|\\bnot expecting (?:him )?to play\\b"), ('out', "\\b(?:ruled out|will not (?:play|suit up|be active)|won't (?:play|suit up|be active)|will (?:miss|sit out)|has been declared out|(?:is|listed as) inactive)\\b"), ('gtd', '\\b(?:game[- ]time (?:decision|call)|coin[- ]flip|not (?:yet )?(?:a lock|certain|guaranteed) to play|(?:uncertain|unclear|undetermined) (?:if|whether) (?:he|\\w+)(?: will| can)? play|will play if\\b)'), ('will', "\\b(?:will (?:play|suit up|start|be active)|is (?:set|going) to (?:play|start|suit up)|(?:has been |was |is )?cleared to play)\\b(?! if)|\\bis active for\\b|\\b(?:does(?: not|n't)|did(?: not|n't)) (?:have|carry) an? (?:injury )?designation (?:for|into|heading)\\b"), ('yes', f'\\b(?:expected|likely|on track|trending toward|slated|hopes? to|hopeful to|planning|plans) (?:to )?(?:play|suit up|be available|be active|start|playing)\\b|\\bshould (?:be able to )?(?:play|suit up)\\b|\\btrending (?:in the right direction|up)\\b'))]
PRACTICE = [(lv, re.compile(p, re.I)) for lv, p in (('dnp', "\\b(?:won't|will not|not going to) (?:practice|participate|be practicing)\\b|\\b(?:wasn't|was not|isn't|is not) (?:present|spotted|seen|participating|practicing|on the field)\\b|\\bmissing (?:\\w+day(?:'s)? )?practice\\b|\\bdid(?: not|n't) take part\\b|\\bsidelined for (?:the )?(?:first|second|third|final|\\w+day(?:'s)?) (?:\\w+ )?practice\\b|\\bdid(?: not|n't) (?:practice|participate)\\b|\\bdidn't practice\\b|\\bmissed (?:\\w+day(?:'s)? )?practice\\b|\\b(?:sat out|absent from) (?:\\w+day(?:'s)? )?practice\\b|\\bnon[- ]participant\\b|\\bDNP\\b|\\bno practice\\b|\\bnot practicing\\b|\\bmisses (?:another )?practice\\b|\\b(?:sidelined|held out|absent) (?:at|from|of) (?:\\w+day(?:'s)? )?practice\\b"), ('full', '\\bfull(?:y)? (?:practice|participant|participation)\\b|\\bpractic(?:ed|ing) (?:in full|fully)\\b|\\bfully participated\\b|\\bparticipated (?:in )?full'), ('limited', '\\blimited (?:\\w+ )?(?:practice|participant|participation)\\b|\\bpractic(?:ed|ing) (?:on a )?(?:limited|in (?:a )?limited)\\b|\\b(?:was|remained) (?:a )?limited\\b|^limited\\b|^LP\\b'), ('dnp', '^DNP\\b|^did not\\b'), ('full', '^full\\b|^FP\\b'))]
OLD = re.compile("\\blast (?:week|sunday|monday|thursday|saturday|game|season)|\\bprevious(?:ly)?\\b|\\bruled out (?:of|for the (?:rest|remainder))\\b|\\b(?:rest|remainder) of (?:the|sunday's|monday's|thursday's|saturday's) (?:game|contest)\\b|\\bwill not return\\b|\\bwon't return\\b", re.I)
SURPRISED = re.compile("(?<!n't )(?<!not )\\bbe (?:very |really )?(?:surprised|shocked) if\\b(?=.*\\b(?:practic\\w+|plays?|suits? up)\\b)(?!.*\\b(?:doesn't|didn't|does not|did not|isn't|miss\\w*|sits?)\\b)", re.I)

def about(text, name, others, wk):
    mine = key(name).split()[-1]
    rest = {key(n).split()[-1] for n in others if n != name} - {mine}
    text = re.sub('\\b(Jr|Sr|St|vs|No|Dr|[A-Z])\\.', '\\1', text.replace('’', "'"))
    subject, out = (True, [])
    for sent in re.split('(?<=[.!?])\\s+', text):
        if SURPRISED.search(sent) and (mine in key(sent).split() or (subject and re.search('\\bif he\\b', sent))):
            out.append('He is unlikely to play')
            continue
        for piece in re.split(';|,? (?:but|while|although|though|whereas|however|and (?=[A-Z]))\\b', sent):
            who = []
            for m in re.finditer("\\b[A-Z][A-Za-z'\\-]+(?: [A-Z][A-Za-z'\\-]+)?", piece):
                w = key(m[0]).split()
                if mine in w:
                    who.append((m.start(), True))
                elif w and (rest & set(w) or (re.match("\\s*(?:\\([A-Za-z]+\\)\\s*)?(?:is|was|will|has|had|won't|isn't|did|didn't|remains|could|should)\\b|\\s*\\([a-z][^)]*\\)", piece[m.end():]) and len(w) == 2)):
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
    return {'n': n, 'src': src, 'status': status, 'when': when, 'part': (part or '').strip().lower(), 'say': wording(pieces), 'prac': prac, 'role': inj_role.words(pieces)}
TAGS = 'https://api.sleeper.app/projections/nfl/%d/%d?season_type=regular&' + '&'.join(('position%%5B%%5D=' + p for p in ('QB', 'RB', 'WR', 'TE', 'K')))

def read_sleeper(names, wk, start, quick=None):
    try:
        out = []
        if quick and os.path.exists(quick):
            men = json.load(open(quick))
            for x in json.loads(_get(TAGS % (YEAR, wk))):
                if x['player_id'] in men:
                    men[x['player_id']].update({k: v for k, v in (x.get('player') or {}).items() if k in ('injury_status', 'injury_body_part', 'injury_notes', 'news_updated')})
        else:
            men = {i: x for i, x in json.loads(_get(SLEEPER)).items() if x.get('position') in ('QB', 'RB', 'WR', 'TE', 'K') and x.get('team')}
            if quick:
                json.dump(men, open(quick, 'w'))
        for x in men.values():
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
HURT = [(sh, w, re.compile(p, re.I)) for sh, w, p in ((0, "won't return", "\\b(?:won't|will not|isn't expected to|not expected to|unlikely to|doubtful to) return\\b|\\b(?:has been|was|been|is) (?:officially )?ruled out\\b|\\b(?:done|out) for the (?:day|night|game|rest|remainder)\\b|^ruled out\\b"), (1, 'back in the game', "\\b(?:returned|re-entered) (?:to )?(?:\\w+day's |the )?(?:game|contest|matchup|action)\\b|^(?:back in|returns to)\\b|\\bcleared to return\\b|\\bavailable to return\\b"), (0.4, 'left the game hurt', "\\bquestionable to return\\b|\\b(?:exited|left|departed|exits|leaves) (?:\\w+day's |the )?(?:game|contest|matchup|field)\\b|\\bbeing (?:evaluated|examined|checked)\\b|\\bto the (?:locker room|medical tent)\\b|\\b(?:sustained|suffered|sustains|suffers) an? [\\w ]+ injury\\b|^(?:injures|hurts|exits|leaves)\\b"))]

def hurt(text):
    got = None
    text = re.sub('\\b(Jr|Sr|St|vs|No|Dr|[A-Z])\\.', '\\1', text.replace('’', "'"))
    for s in re.split('(?<=[.!?])\\s+', text)[:3]:
        for sh, w, rx in HURT:
            if rx.search(s):
                got = (sh, w)
                break
        if got:
            break
    return got

def wire_page(p):
    out = []
    for x in json.loads(_get(WIRE % p))['loadMore']['html'].split('player-team-info">')[1:]:
        g = lambda q: ' '.join(html.unescape(re.sub('<[^>]+>', ' ', (re.search(q, x, re.S) or [None, ''])[1])).split())
        m = re.match('(.+?) (QB|RB|WR|TE|K|FB) \\| ([A-Z]{2,3})$', g('players-annotated">(.*?)</p>'))
        a = re.match('(\\d+)\\s*([MHD]) ago', g('eyebrow">(.*?)</time>'))
        ref = (re.search('<h4>\\s*<a href="([^"]+)"', x) or [None, ''])[1]
        out.append([ref, *(m.groups() if m else ('', '', '')), int(a[1]) * {'M': 60, 'H': 3600, 'D': 86400}[a[2]] if a else 0, g('<h4>(.*?)</h4>').split(': ', 1)[-1], g('latest-updates">(.*?)</div>')])
    return out

def wire(keep, start, now=None):
    now = now or time.time()
    try:
        old = [r for r in json.load(open(keep)) if r[4] >= start]
    except Exception:
        old = []
    have, new = ({r[0] for r in old}, [])
    ahead = {}
    if not old:
        with ThreadPoolExecutor(6) as ex:
            ahead = {p: ex.submit(wire_page, p) for p in range(1, 49)}
    for p in range(1, 70):
        page = ahead[p].result() if p in ahead else wire_page(p)
        for r in page:
            r[4] = now - r[4]
        fresh = [r for r in page if r[0] not in have]
        new += [r for r in fresh if r[4] >= start]
        have |= {r[0] for r in fresh}
        if not page or (len(fresh) < len(page) and old) or page[-1][4] < start:
            break
    rows = sorted(new + old, key=lambda r: -r[4])
    if keep and new:
        json.dump(rows, open(keep, 'w'), ensure_ascii=False)
    return rows

def notes(rows, src, names, wk, start, games=None, first=2):
    out, left, done, days = ([], {}, set(), set())
    for ref, who, pos, team, when, head, text in rows:
        n = who and find(names, who, TEAMS.get(team, team), pos if pos != 'FB' else 'RB')
        if not n:
            continue
        over, kick = (games or {}).get(names[n][1], (False, 0))
        if kick and when > kick + 60:
            h = None if over or n in left else hurt(f'{head}. {text}')
            if h:
                left[n] = [h[0], h[1], int(when)]
            continue
        cut_ = re.split('(?<=[a-z).])[.] (?=[A-Z])', text)
        pieces = about('. '.join(cut_[:first]), n, names, wk) + ([] if re.search('\\bWeek (?!%d\\b)\\d+' % wk, head) and src == 'wire' else about(head, n, names, wk) if src != 'wire' else [head])
        m = re.search('\\b(?:is|listed as|remains|deemed|considered|been) (?:officially )?(questionable|doubtful|out) (?:for|against|heading)\\b', ' '.join(pieces), re.I)
        more = inj_role.words(about('. '.join(cut_), n, names, wk) + [head])
        r = {'n': n, 'src': src, 'role': more, 'status': status_word(m[1]) if m else None, 'when': when, 'part': (re.search('\\(([A-Za-z][A-Za-z /\\-]+)\\)', f'{head} {text}' if src != 'wire' else text) or [None, ''])[1].lower(), 'say': wording(pieces), 'prac': practice_words(pieces, when, start)}
        day = lambda t: (n, dt.datetime.fromtimestamp(t, ET).date())
        r['prac'] = [x for x in r['prac'] if day(x[0]) not in days]
        days |= {day(t) for t, _ in r['prac']}
        if n in done:
            r['status'] = r['say'] = None
        if r['part'].startswith('coach'):
            r['part'] = ''
        if r['status'] or r['say'] or r['prac'] or r['role']:
            out.append(r)
            if r['status'] or r['say'] or r['prac']:
                done.add(n)
    return (out, left)

def read_wire(names, wk, start, keep=None, games=None):
    try:
        rows = wire(keep, start)
        return (lambda o, l: (o, len(rows), l))(*notes(rows, 'wire', names, wk, start, games))
    except Exception as e:
        print('FAILED news wire', type(e).__name__, str(e)[:80])
        return ([], 0, {})
POSN = {'Quarterback': 'QB', 'Running Back': 'RB', 'Wide Receiver': 'WR', 'Tight End': 'TE', 'Place Kicker': 'K', 'Kicker': 'K', 'Fullback': 'FB'}

def nbc_page(p):
    out = []
    for x in _get(NBC % p, 14).split('class="PlayerNewsPost"')[1:]:
        g = lambda q: ' '.join(html.unescape(re.sub('<[^>]+>', ' ', (re.search(q, x, re.S) or [None, ''])[1])).split())
        t = (re.search('data-date="([^"]+)"', x) or [None, ''])[1]
        who, head = (g('PlayerNewsPost-name-container">(.*?)</div>'), g('PlayerNewsPost-headline">(.*?)</h3>'))
        if who and head and t:
            out.append([f'{who}|{t}', who, POSN.get(g('PlayerNewsPost-position">(.*?)</span>'), ''), g('team-abbr">(.*?)</span>'), dt.datetime.fromisoformat(t.replace('Z', '+00:00')).timestamp(), head, g('PlayerNewsPost-analysis">(.*?)(?:<div class="PlayerNewsPost-author|</div>)')])
    return out

def read_nbc(names, wk, start, keep=None, games=None):
    now, rows, at = (time.time(), [], 0)
    try:
        q = json.load(open(keep))
        at, rows = (q['at'], [r for r in q['rows'] if r[4] >= start])
    except Exception:
        pass
    try:
        if now - at > 110:
            have = {r[0] for r in rows}
            page = nbc_page(1)
            new = [r for r in page if r[0] not in have]
            if page and len(new) == len(page):
                with ThreadPoolExecutor(5) as ex:
                    for q in ex.map(nbc_page, range(2, 5 if rows else 22)):
                        new += q
            rows = sorted({r[0]: r for r in rows + [r for r in new if r[4] >= start]}.values(), key=lambda r: -r[4])
            if keep and page:
                json.dump({'at': now, 'rows': rows}, open(keep, 'w'), ensure_ascii=False)
    except Exception as e:
        print('FAILED NBC news', type(e).__name__, str(e)[:80])
    return (notes([r for r in rows if r[2]], 'nbc', names, wk, start, games, 3)[0], len(rows))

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
        return 0.01
    if say == 'out':
        return 0.0
    if status == 'Questionable':
        p = {'full': 0.91, 'limited': 0.75, 'dnp': 0.5, None: 0.7}[last]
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

def snaps(pos, rows, last, v):
    say = sorted((r for r in rows if r.get('role')), key=lambda r: r['when'])[-1:]
    day = lambda t: dt.datetime.fromtimestamp(t, ET).date()
    full = [day(t) for r in rows for t, lv in r['prac'] if lv == 'full']
    word = say[0]['role'] if say and (not (say[0]['role'] == 'cap' and full and (max(full) > day(say[0]['when'])))) else None
    if not v and word != 'cap' or (v and (not v[0])):
        return None
    if not v and (not any((r['status'] or r['prac'] or (r['part'] and r['part'] != 'undisclosed') for r in rows))):
        return None
    part = ' '.join((r['part'] or '' for r in rows))
    return inj_role.role(pos, bool(v) and v[1] in ('Questionable', 'Game-time', 'Doubtful', 'Unlikely'), last, part, word)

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

def read(names, wk, books=None, keep=None, quick=None):
    now, got = (time.time(), {'schedule': ({}, time.time() - 4 * 86400)})
    out = {'at': int(now), 'p': {}, 'role': {}, 'src': {}}
    try:
        got['schedule'] = schedule(wk)
        games, start = got['schedule']
        jobs = {'sleeper': lambda *a: read_sleeper(*a, quick=quick), 'cbs': read_cbs, 'espn': read_espn, 'wire': lambda *a: read_wire(*a, keep=os.path.join(os.path.dirname(keep), f'wire_wk{wk}.json') if keep else None, games=games), 'nbc': lambda *a: read_nbc(*a, keep=os.path.join(os.path.dirname(keep), f'nbc_wk{wk}.json') if keep else None, games=games)}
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
        wn, nnotes, left = got.get('wire') or ([], 0, {})
        nb, nnbc = got.get('nbc') or ([], 0)
        rows = sl + cbs + espn + wn + nb
        out['hurt'] = {n: v for n, v in left.items() if v[0] < 1}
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
            if v and v[0] > 0.2 and (len(names[n]) > 2) and (not names[n][2]) and (v[1] not in ('Expected',)):
                v = [0.2, v[1], v[2] + ', Sleeper took his projection down', v[3]]
            if v and v[0] < 1:
                out['p'][n] = v
            z = snaps(names[n][0], mine, (prac.get(n) or [None])[0], v)
            if z:
                out['role'][n] = z
        out['src'] = {'sleeper': len(sl), 'cbs': ncbs, 'espn': nespn, 'news wire': nnotes, 'nbc': nnbc, 'practice': len(prac), 'markets': sum((1 for c in (books or {}).values() if c))}
    except Exception:
        pass
    return out
if __name__ == '__main__':
    print(json.dumps(read({n: tuple(v[:2]) for n, v in json.load(open(sys.argv[2])).items()}, int(sys.argv[1])), indent=1))
