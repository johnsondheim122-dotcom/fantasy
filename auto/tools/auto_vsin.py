import datetime as dt
import html
import re
import threading
import time
import urllib.request
from zoneinfo import ZoneInfo
SITE = 'https://vsin.com'
ET = ZoneInfo('America/New_York')
TEAMS = {code: names.split('|') for code, names in {'ARI': 'Cardinals|Arizona', 'ATL': 'Falcons|Atlanta', 'BAL': 'Ravens|Baltimore', 'BUF': 'Bills|Buffalo', 'CAR': 'Panthers|Carolina', 'CHI': 'Bears|Chicago', 'CIN': 'Bengals|Cincinnati', 'CLE': 'Browns|Cleveland', 'DAL': 'Cowboys|Dallas', 'DEN': 'Broncos|Denver', 'DET': 'Lions|Detroit', 'GB': 'Packers|Green Bay', 'HOU': 'Texans|Houston', 'IND': 'Colts|Indianapolis', 'JAX': 'Jaguars|Jacksonville', 'KC': 'Chiefs|Kansas City', 'LV': 'Raiders|Las Vegas', 'LAC': 'Chargers', 'LAR': 'Rams', 'MIA': 'Dolphins|Miami', 'MIN': 'Vikings|Minnesota', 'NE': 'Patriots|New England', 'NO': 'Saints|New Orleans', 'NYG': 'Giants', 'NYJ': 'Jets', 'PHI': 'Eagles|Philadelphia', 'PIT': 'Steelers|Pittsburgh', 'SF': '49ers|Niners|San Francisco', 'SEA': 'Seahawks|Seattle', 'TB': 'Buccaneers|Bucs|Tampa Bay', 'TEN': 'Titans|Tennessee', 'WAS': 'Commanders|Washington'}.items()}
TEAM_OF = {n.lower(): c for c, names in TEAMS.items() for n in names}
TEAM = '(?:' + '|'.join(sorted((re.escape(n) for n in TEAM_OF), key=len, reverse=True)) + ')'
NUM = '(\\d{1,2}(?:\\.5)?)(?![\\d.]*\\d)'
MARKED = re.compile('^(?:(?:NFL|My|Official)\\s+)?(?:Best\\s+)?(?:Bets?|Picks?|Plays?)\\s*:\\s*(.+)$', re.I)
SPOKEN = re.compile("(?:^|(?<=[.!?] ))(I(?:['’]m| am|['’]ll| will) (?:lay|laying|take|taking|back|backing|bet|betting)\\b[^.!?]*(?:\\.\\d[^.!?]*)*)")
NOT_A_GAME_BET = re.compile('\\b(teasers?|parlays?|half|quarter|1[hq]|2h|team total|alt|alternate|yards?|yds|receptions|touchdowns?|pass|possibly|if|unless|would)\\b', re.I)
LEAD = "(?:(?:i['’]ll|i will|i['’]m|i am|i|give me|let['’]s|also|go|going|take|taking|back|backing|bet|betting|play|with|on|the)\\b\\s*)*"
SIDE_LEAD = re.compile(f'\\s*{LEAD}', re.I)
TOTAL_LEAD = re.compile(f'\\s*{LEAD}(?:{TEAM}\\s*(?:-|/|@|vs\\.?|at)\\s*{TEAM}:?\\s*)?', re.I)

def _get(url, box):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=7) as r:
            box[url] = r.read(3000000).decode('utf-8', 'replace')
    except Exception as e:
        box[url] = e

def _fetch(urls, deadline):
    box, threads = ({}, [None] * len(urls))
    for i, u in enumerate(urls):
        threads[i] = threading.Thread(target=_get, args=(u, box), daemon=True)
        threads[i].start()
    for t in threads:
        t.join(max(0, deadline - time.time()))
    return dict(box)

def _links(page, wk):
    out = []
    for path in re.findall('href="(?:https://vsin\\.com)?(/nfl/[a-z0-9-]+/)(?:\\?[^"]*)?"', page):
        if re.search(f'week-{wk}(?!\\d)', path) and (not re.search('betting-hub|first-touchdown|survivor|contest', path)):
            out.append(SITE + path)
    return out

def _article(page):
    body = re.search('<article\\b.*?</article>', page, re.S)
    when = re.search('article:published_time" content="([^"]+)"', page)
    if not body or not when or re.search('"isAccessibleForFree"\\s*:\\s*"?false', page, re.I):
        return None
    text = re.sub('<(script|style|figure)\\b.*?</\\1>', '', body[0], flags=re.S)
    text = re.sub('</?(?:p|h\\d|li|div|tr|br|ul|ol|table)\\b[^>]*>', '\n', text)
    text = html.unescape(re.sub('<[^>]+>', '', text)).replace('\xa0', ' ')
    text = re.split('\\n\\s*(?:TAGS|RELATED ARTICLES)', text)[0]
    lines = [' '.join(x.split()) for x in text.split('\n') if x.strip()]
    if any((re.search('(subscribe|upgrade|sign (?:in|up)|log ?in) to (?:continue|keep) reading', x, re.I) for x in lines)):
        return None
    who = re.search('<meta name="author" content="([^"]+)"', page)
    return (lines, html.unescape(who[1]) if who else 'VSiN', dt.datetime.fromisoformat(when[1].replace('Z', '+00:00')))

def _matchup(line, games):
    if len(line) > 160:
        return None
    seen = {TEAM_OF[n.lower()] for n in re.findall(f'\\b{TEAM}\\b', line, re.I)}
    hit = [g for g in games if set(g) <= seen]
    return hit[0] if len(seen) == 2 and hit else None

def _bet(text, context, games):
    text = re.sub('\\([^()]*\\)', ' ', text).replace('–', '-').replace('−', '-')
    if re.match('\\s*(pass|no\\b|none)', text, re.I):
        return None
    named = {TEAM_OF[n.lower()] for n in re.findall(f'\\b{TEAM}\\b', text, re.I)}
    for part in re.split('[,;&]| and (?=[A-Z])', text):
        if NOT_A_GAME_BET.search(part):
            continue
        side = None
        m = re.search(f'\\b({TEAM}) ?([+-]){NUM}', part, re.I) or re.search(f'\\b({TEAM}) getting (?:the )?(\\+?){NUM}', part, re.I)
        if m and SIDE_LEAD.fullmatch(part[:m.start()]):
            side, number = (m[1], ('-' if m[2] == '-' else '+') + m[3])
        else:
            m = re.search(f'\\b(lay|laying|take|taking)\\b (?:the )?([+-]?){NUM}(?: points?)? with (?:the )?({TEAM})\\b', part, re.I)
            if m and SIDE_LEAD.fullmatch(part[:m.start()]):
                side, number = (m[4], ('-' if m[1].lower().startswith('lay') else '+') + m[3])
        if side:
            code = TEAM_OF[side.lower()]
            game = next((g for g in games if code in g), None)
            if game and float(number[1:]) <= 21:
                return (game, code, 'up', number)
            continue
        m = re.search(f'\\b(over|under)\\b (?:the )?(?:total of )?{NUM}', part, re.I)
        if m and 28 <= float(m[2]) <= 70 and TOTAL_LEAD.fullmatch(part[:m.start()]):
            hit = [g for g in games if named and named <= set(g)]
            game = hit[0] if hit else context if not named else None
            if game:
                return (game, 'total', 'up' if m[1].lower() == 'over' else 'down', m[2])
    return None

def _projections(lines, context):
    text = '\n'.join(lines)
    kinds = {'passing yards': 'PY', 'rushing yards': 'RY', 'receiving yards': 'CY', 'receptions': 'R'}
    pat = "projections?,? (?:too, as they )?(?:have|has) ([A-Z][\\w'’.-]+) finishing(?: this game)? with (\\d+(?:\\.\\d+)?) (passing yards|rushing yards|receiving yards|receptions)"
    for last, value, what in re.findall(pat, text):
        full = None
        for m in re.finditer(f"^(?:[A-Z]+: )?((?:[A-Z][\\w'’.-]* ){{1,2}}){re.escape(last)}((?: (?:Jr\\.|Sr\\.|II|III|IV))?) (?:Over|Under) ", text, re.M):
            full = m[1] + last + m[2]
            break
        if not full:
            m = re.search(f"\\b([A-Z][a-z'’.]+|[A-Z]\\.[A-Z]\\.) {re.escape(last)}\\b", text)
            full = m[0] if m else None
        line = re.search(f'\\b{re.escape(last)}(?: (?:Jr\\.|Sr\\.|II|III|IV))? (?:Over|Under) (\\d+(?:\\.\\d+)?)', text)
        if full and line and context and (float(value) != float(line[1])):
            yield (context, full, 'up' if float(value) > float(line[1]) else 'down', f'{kinds[what]} {value}', what, line[1])

def read(wk, games):
    now, deadline = (time.time(), time.time() + 18)
    ahead = [g for g, k in games.items() if k > now]
    if not ahead:
        return ([], {})
    index = [f'{SITE}/nfl/', f'{SITE}/nfl/nfl-week-{wk}-betting-hub-picks-odds-and-previews/']
    pages = _fetch(index, now + 8)
    links = sorted({l for u in index if isinstance(pages.get(u), str) for l in _links(pages[u], wk)})[:20]
    if not links:
        return ([], {index[0]: f'no Week {wk} articles listed, or the site did not answer'})
    pages = _fetch(links, deadline)
    found, articles = ({}, [])
    for link in links:
        page = pages.get(link)
        if not isinstance(page, str):
            found[link] = 'did not answer'
            continue
        try:
            a = _article(page)
        except Exception:
            a = None
        if not a:
            found[link] = 'no free article text'
        elif not 0 <= now - a[2].timestamp() <= 7 * 86400:
            found[link] = 'older than 7 days'
        else:
            articles.append((a[2], link, a[0], a[1]))
    rows, taken = ([], set())
    for when, link, lines, by in sorted(articles, reverse=True, key=lambda x: (x[0], x[1])):
        day = when.astimezone(ET)
        base = {'by': by, 'day': f'{day.month}/{day.day}', 'link': link}
        context = next((g for g in (_matchup(x, games) for x in lines[:4]) if g), None)
        title_game, notes = (context, [])
        try:
            for line in lines:
                context = _matchup(line, games) or context
                m = MARKED.match(line)
                for said in [m[1]] if m else SPOKEN.findall(line):
                    b = _bet(said, context, list(games))
                    if not b or b[0] not in ahead or (by, b[0]) in taken:
                        continue
                    game, who, way, number = b
                    taken.add((by, game))
                    what = f"writer's own bet: {('over' if way == 'up' else 'under')} {number}" if who == 'total' else f"writer's own bet: {who} {number}"
                    rows.append({'game': '@'.join(game), 'who': who, 'way': way, 'kind': 'pick', 'what': what, **base})
                    notes.append(f"pick {'@'.join(game)} {('total ' + way if who == 'total' else who)} {number} ({by})")
            if title_game in ahead:
                for game, who, way, kind, stat, line in _projections(lines, title_game):
                    rows.append({'game': '@'.join(game), 'who': who, 'way': way, 'kind': kind, 'what': f'computer projection {kind.split()[1]} {stat}, line quoted {line}', **base})
                    notes.append(f'projection {who} {kind}')
        except Exception as e:
            notes.append(f'could not be read ({type(e).__name__})')
        found[link] = '; '.join(notes) or 'nothing new to take'
    return (rows, found)
