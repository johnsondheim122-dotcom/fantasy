import csv, datetime as dt, html as H, os, re, subprocess, sys, time
ROSTER = '/tmp/pbp/rosters.csv'
SCHED = '/tmp/nfv/games_blend.csv'
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'
NV = {'LAR': 'LA', 'JAC': 'JAX', 'WSH': 'WAS', 'ARZ': 'ARI', 'BLT': 'BAL', 'CLV': 'CLE', 'HST': 'HOU', 'GNB': 'GB', 'KAN': 'KC', 'NWE': 'NE', 'NOR': 'NO', 'SFO': 'SF', 'TAM': 'TB', 'LVR': 'LV'}
CBS = {'LA': 'LAR', 'JAX': 'JAC', 'WSH': 'WAS'}
nv = lambda t: NV.get(t, t)
HALF = 13 * 60
RATE = 168 / 60
FLAGS = 'two_point_attempt complete_pass pass_touchdown interception rush_attempt pass_attempt rush_touchdown fumble fumble_lost touchdown punt_attempt kickoff_attempt field_goal_attempt extra_point_attempt sack safety punt_blocked penalty qb_kneel'.split()
FIELDS = 'play_id game_id home_team away_team season_type week posteam defteam game_date game_seconds_remaining qtr time desc time_of_day total_home_score total_away_score total_line spread_line season field_goal_result kick_distance extra_point_result two_point_conv_result td_team td_player_id td_player_name passer_player_id passer_player_name passing_yards receiver_player_id receiver_player_name receiving_yards rusher_player_id rusher_player_name rushing_yards lateral_receiver_player_id lateral_receiving_yards lateral_rusher_player_id lateral_rushing_yards interception_player_id kicker_player_id kicker_player_name fumbled_1_team fumbled_1_player_id fumbled_2_team fumbled_2_player_id fumble_recovery_1_team fumble_recovery_1_player_id fumble_recovery_2_team fumble_recovery_2_player_id forced_fumble_player_1_team forced_fumble_player_1_player_id forced_fumble_player_2_team forced_fumble_player_2_player_id'.split() + FLAGS
_ros = {}

def _norm(s):
    s = re.sub('\\s+(jr|sr|ii|iii|iv|v)\\.?$', '', (s or '').lower().strip())
    return re.sub('[^a-z]', '', s)

def roster(week):
    week = int(week)
    if week not in _ros:
        best = {}
        with open(ROSTER, encoding='utf-8') as f:
            for r in csv.DictReader(f):
                if not r['gsis_id']:
                    continue
                w = int(r['week'] or 0)
                d = week - w if w <= week else 100 + w - week
                k = (nv(r['team']), r['gsis_id'], r['jersey_number'])
                if k not in best or d < best[k][4]:
                    last = r['last_name'] or r['full_name'].split(' ', 1)[-1]
                    firsts = {_norm(x)[:12] for x in (r['first_name'], r['football_name'], r['full_name'].split(' ')[0]) if x}
                    best[k] = ((r['jersey_number'] or '').split('.')[0], _norm(last), firsts, r['gsis_id'], d, r['status'] != 'ACT', r['position'])
        out = {}
        for (t, _, _), v in best.items():
            out.setdefault(t, []).append(v)
        for v in out.values():
            v.sort(key=lambda x: x[4])
        _ros[week] = out
    return _ros[week]

class Names:
    LAST = "((?:St\\.? |Van (?:Der |Den )?|Von |De (?:La )?|Du |La |Le |Mac |El )?[A-Za-z][A-Za-z'’-]*(?:\\.(?=[A-Z][a-z])[A-Za-z'’-]+)?(?: (?:Jr|Sr|II|III|IV)\\b\\.?)?)"
    TOK = re.compile("(?<![\\w.])(?:([A-Z]{2,3})-)?(?:(\\d{1,2})-([A-Z][A-Za-z']{0,8})\\.\\s?|([A-Z][A-Za-z']{0,2})\\.(?=[A-Z]))" + LAST)
    POS = {'O': ('QB', 'RB', 'FB', 'HB', 'WR', 'TE'), 'K': ('K', 'P', 'LS'), 'D': ('DB', 'CB', 'S', 'FS', 'SS', 'LB', 'ILB', 'OLB', 'MLB', 'DL', 'DE', 'DT', 'NT')}

    def __init__(s, week, teams):
        s.ros, s.teams = (roster(week), teams)
        s.miss = set()

    def other(s, team):
        return next((t for t in s.teams if t != team))

    def find(s, team, num, first, last, prefer, role):
        first, last = (_norm(first), _norm(last))
        teams = [team] if team in s.teams else [prefer, s.other(prefer)]
        ok = lambda f: any((x.startswith(first) or first.startswith(x) for x in f))
        full = lambda p: p[1] == last and ok(p[2])
        tests = [full, lambda p: p[1] == last]
        if num:
            tests = [lambda p: p[0] == num and full(p), lambda p: p[0] == num and p[1] == last, full, lambda p: p[0] == num and (p[1].startswith(last) or last.startswith(p[1]) or p[1].endswith(last)), tests[1]]
        for t in tests:
            for tm in teams:
                c = [p for p in s.ros.get(tm, ()) if t(p)]
                if c:
                    p = min(c, key=lambda p: (p[6] not in s.POS[role], p[5], p[4]))
                    return (tm, p[3])
        s.miss.add(f"{num or ''}-{first}.{last}")
        return (team or prefer, '')

    def mark(s, text, off):
        who, seen, dfn = ([], {}, s.other(off))
        ko, punt = (' kicks ' in text, ' punts ' in text or ' punt is ' in text)
        kick = ko or punt or ' field goal is' in text or (' extra point is' in text)

        def sub(m):
            pre = text[:m.start()]
            par = pre.count('(') + pre.count('[') > pre.count(')') + pre.count(']')
            us = not par
            role = 'D' if par else 'O'
            if ko and (not pre.strip()) or (kick and re.search('(?:Center|Holder)-$', pre)) or (not ko and kick and (not pre.strip())):
                us, role = (not ko, 'K')
            elif punt:
                us = not us
            elif 'INTERCEPTED' in pre:
                us, role = (not us, 'O' if par else 'D')
            first = m[3] or m[4]
            k = (nv(m[1]) if m[1] else '', m[2], first, m[5])
            hit = seen.get(k[1:])
            if hit is None or (k[0] and hit[0] != k[0]):
                hit = seen[k[1:]] = s.find(*k, off if us else dfn, role)
            who.append((*hit, f'{first}.{m[5]}'))
            return '{%d}' % (len(who) - 1)
        return (s.TOK.sub(sub, text), who)
YD = 'for (no gain|-?\\d+ yards?)'
SPOT = '(?:([A-Z]{2,3}) (\\d+)|(50)|(end zone))'
yds = lambda s: 0 if s == 'no gain' else int(s.split()[0])

def spot(m_team, m_num, fifty, ez, off):
    if fifty:
        return 50
    if ez:
        return None
    return 100 - int(m_num) if nv(m_team) == off else int(m_num)

def parse(desc, off, dfn, names, los=None, again=False):
    o = dict.fromkeys(FLAGS, '0')
    t = re.sub('\\s+', ' ', desc.replace(',', '').replace(' - ', ' ')).strip()
    t = re.sub('^\\(\\d*:\\d\\d\\)\\s*', '', t)
    if 'REVERSED.' in t:
        rest = t.rsplit('REVERSED.', 1)[1].strip()
        if re.search("[A-Z][\\w\\']*\\.[A-Z]", rest):
            t = rest
    t = re.sub('\\((?:No Huddle|Shotgun|[A-Za-z ]*formation|\\s)+\\)\\s*', '', t)
    t = re.sub('\\*\\* Injury Update:.*?(?:to the game|the game)\\.|[A-Z]{2,3}-(?:\\d+-)?[^\\s.]+\\.(?:St\\. )?[^\\s.]+(?: [^\\s.]+)?(?: (?:Jr|Sr)\\.)? was injured during the play\\.', ' ', t)
    t = re.sub('^.*?reported in as eligible\\.\\s*', '', t)
    t, who = names.mark(t, off)
    P = lambda k: who[int(k)]
    cut = re.search('\\bP(?:ENALTY|enalty) on\\b', t)
    main, pen = (t[:cut.start()], t[cut.start():]) if cut else (t, '')
    o['penalty'] = '1' if 'PENALTY on' in pen else '0'
    noplay = 'No Play' in t
    bare = re.sub('\\[[^\\]]*\\]', '', re.sub('\\([^)]*\\)', '', main))
    bare = re.sub('\\s+', ' ', bare)
    lead = re.search('\\{(\\d+)\\} kicks', bare)
    if lead:
        tm = names.other(P(lead[1])[0])
    else:
        lead = re.search('\\{(\\d+)\\} (?:pass|punts?|sacked|scrambles|spiked|kneels|extra point|\\d+ yard field goal|up the|left|right|rushes|FUMBLES|to |for |is )', bare)
        tm = P(lead[1])[0] if lead else off
    if tm != off and (not again):
        return parse(desc, dfn, off, names, 100 - los if los else los, True)
    o['posteam'], o['defteam'] = (off, dfn)
    if noplay:
        if re.search('SAFETY(?! NULL)', t):
            o['safety'] = '1'
        return (o, off, dfn)

    def put(role, k):
        o[role + '_player_id'], o[role + '_player_name'] = (P(k)[1], P(k)[2])
    m = re.search('\\{(\\d+)\\} extra point is (GOOD|No Good|BLOCKED|Blocked|Aborted|\\w+)', main)
    if m:
        o['extra_point_attempt'], o['kick_distance'] = ('1', '33')
        put('kicker', m[1])
        o['extra_point_result'] = 'good' if m[2] == 'GOOD' else 'blocked' if m[2].upper() == 'BLOCKED' else 'failed'
        if re.search('DEFENSIVE TWO-POINT ATTEMPT\\..*ATTEMPT SUCCEEDS', main):
            o['_def2'] = '1'
        return (o, off, dfn)
    if re.search('(?<!DEFENSIVE )TWO-POINT CONVERSION ATTEMPT', main):
        o['two_point_attempt'] = '1'
        a, _, b = bare.partition('DEFENSIVE TWO-POINT')
        o['two_point_conv_result'] = 'success' if 'ATTEMPT SUCCEEDS' in a else 'failure'
        if 'ATTEMPT SUCCEEDS' in b:
            o['_def2'] = '1'
        m = re.search('\\{(\\d+)\\} pass (?:to \\{(\\d+)\\} )?is', a)
        if m:
            put('passer', m[1])
            o['pass_attempt'] = '1'
            if m[2]:
                put('receiver', m[2])
        else:
            m = re.search('\\{(\\d+)\\} (rushes|is sacked|scrambles|up|left|right)?', a)
            if m and 'sacked' in (m[2] or ''):
                put('passer', m[1])
            elif m:
                put('rusher', m[1])
                o['rush_attempt'] = '1'
        return (o, off, dfn)
    kick = False
    seg = re.split(' ?(?:FUMBLES|MUFFS|Lateral to|INTERCEPTED|RECOVERED|recovered)', bare)[0]
    lat = []
    first_fum = re.search('FUMBLES|INTERCEPTED', bare)
    for m in re.finditer('Lateral to \\{(\\d+)\\}(.*?)(?=Lateral to|FUMBLES|TOUCHDOWN|$)', bare):
        if first_fum and first_fum.start() < m.start():
            break
        y = re.search(YD, m[2])
        lat.append((m[1], yds(y[1]) if y else 0))
    y0 = re.search(YD, seg)
    gain = yds(y0[1]) if y0 else 0
    if (m := re.search('\\{(\\d+)\\} (\\d+) yard field goal is (GOOD|No Good|BLOCKED|Blocked|\\w+)', bare)):
        kick = True
        o['field_goal_attempt'], o['kick_distance'] = ('1', m[2])
        put('kicker', m[1])
        o['field_goal_result'] = 'made' if m[3] == 'GOOD' else 'blocked' if m[3].upper() == 'BLOCKED' else 'missed'
    elif (m := re.search('\\{(\\d+)\\} punt(?:s (-?\\d+) yards?| is (BLOCKED|Blocked))', bare)):
        kick = True
        o['punt_attempt'] = '1'
        o['kick_distance'] = m[2] or ''
        o['punt_blocked'] = '1' if m[3] else '0'
    elif (m := re.search('\\{(\\d+)\\} kicks (?:onside )?(-?\\d+) yards?', bare)):
        kick = True
        o['kickoff_attempt'], o['kick_distance'] = ('1', m[2])
        put('kicker', m[1])
    elif (m := re.search('\\{(\\d+)\\} sacked', bare)):
        o['sack'] = o['pass_attempt'] = '1'
        put('passer', m[1])
    elif (m := re.search('\\{(\\d+)\\} (?:pass|spiked)', bare)) and ('FUMBLES' in bare[:m.start()] or not re.search(YD, bare[:m.start()])):
        seg = re.split(' ?(?:FUMBLES|MUFFS|Lateral to|INTERCEPTED|RECOVERED|recovered)', bare[m.start():])[0]
        y0 = re.search(YD, seg)
        gain = yds(y0[1]) if y0 else 0
        o['pass_attempt'] = '1'
        put('passer', m[1])
        if (m2 := re.search('intended for \\{(\\d+)\\}|\\bpass(?: incomplete)?(?: (?:short|deep))?(?: (?:left|right|middle))? to \\{(\\d+)\\}', bare)):
            put('receiver', m2[1] or m2[2])
        if 'INTERCEPTED' in bare:
            o['interception'] = '1'
            if (m2 := re.search('INTERCEPTED by \\{(\\d+)\\}', bare)):
                put('interception', m2[1])
                o.pop('interception_player_name')
        elif 'incomplete' not in seg and 'spiked' not in seg:
            o['complete_pass'] = '1'
            gain = loose(seg, main[main.find(' pass '):], gain, off)
            if lat and gain < 0:
                gain, lat = (0, [(lat[0][0], lat[0][1] + gain)] + lat[1:])
            gain, lat = penalised(seg, pen, gain, lat, P, off)
            o['receiving_yards'], o['passing_yards'] = (str(gain), str(gain + sum((y for _, y in lat))))
            if lat:
                o['lateral_receiver_player_id'], o['lateral_receiving_yards'] = (P(lat[-1][0])[1], str(lat[-1][1]))
    elif (m := re.search('\\{(\\d+)\\}', re.sub('Direct snap to \\{\\d+\\}\\.\\s*', '', bare))):
        o['rush_attempt'] = '1'
        o['qb_kneel'] = '1' if 'kneels' in bare else '0'
        put('rusher', m[1])
        ends = re.findall('(?:to|at) ' + SPOT + ' ' + YD, bare)
        if (h := re.search('Handoff to \\{(\\d+)\\}', bare)):
            put('rusher', h[1])
            gain, lat = (sum((yds(y) for y in re.findall(YD, bare))), [])
            los0 = re.search('(?:to|at) ' + SPOT + ' ' + YD, seg)
            if los0 and ends:
                gain = spot(*los0.groups()[:4], off) + yds(los0[5]) - spot(*ends[-1][:4], off)
        elif 'FUMBLES (Aborted)' in main:
            own = 'and recovers' in main and ends and los
            gain = int(max(0, los - (spot(*ends[-1][:4], off) or 0))) if own else 0
        else:
            gain = loose(seg, main, gain, off)
        gain, lat = penalised(seg, pen, gain, lat, P, off)
        o['rushing_yards'] = str(gain)
        if lat:
            o['lateral_rusher_player_id'], o['lateral_rushing_yards'] = (P(lat[-1][0])[1], str(lat[-1][1]))
    fs = [m for m in re.finditer('\\b(FUMBLES|MUFFS)\\b', main) if not (o['kickoff_attempt'] == '1' and m[1] == 'MUFFS' and re.match('[^.{]*and recovers', main[m.end():]))]
    if len(fs) > 2:
        fs = [fs[0], fs[-1]]
    for n, m in enumerate(fs[:2], 1):
        pre = re.sub('\\[[^\\]]*\\]', '', re.sub('\\([^)]*\\)', '', main[:m.start()]))
        holder = re.findall('\\{(\\d+)\\}', pre)
        end = fs[n].start() if n < len(fs) else len(main)
        tail = main[m.end():end]
        if not holder:
            continue
        ft = P(holder[-1])[0]
        o[f'fumbled_{n}_team'], o[f'fumbled_{n}_player_id'] = (ft, P(holder[-1])[1])
        o['fumble'] = '1'
        if (f := re.match('\\s*\\(\\{(\\d+)\\}', tail)):
            o[f'forced_fumble_player_{n}_team'], o[f'forced_fumble_player_{n}_player_id'] = (P(f[1])[0], P(f[1])[1])
        if (f := re.search('(?:RECOVERED|recovered) by \\{(\\d+)\\}', tail)):
            o[f'fumble_recovery_{n}_team'], o[f'fumble_recovery_{n}_player_id'] = (P(f[1])[0], P(f[1])[1])
            if P(f[1])[0] != ft:
                o['fumble_lost'] = '1'
        elif 'and recovers' in tail:
            o[f'fumble_recovery_{n}_team'], o[f'fumble_recovery_{n}_player_id'] = (ft, P(holder[-1])[1])
        elif re.search('out of bounds in End Zone', tail, re.I) and ft == off and (not kick):
            o['fumble_lost'] = '1'
    if (td := re.search('\\bTOUCHDOWN\\b(?! NULLIFIED)', bare)):
        last = re.findall('\\{(\\d+)\\}', bare[:td.start()])
        if last:
            tm, gid, nm = P(last[-1])
            o.update(touchdown='1', td_team=tm, td_player_id=gid, td_player_name=nm)
            if tm == off and (not kick):
                free = re.search('FUMBLES(?!.*\\{\\d+\\} pass )(?!.*and recovers [^{]*$)', bare[:td.start()])
                if o['complete_pass'] == '1' and (not free):
                    o['pass_touchdown'] = '1'
                elif o['rush_attempt'] == '1' and (not free):
                    o['rush_touchdown'] = '1'
    if re.search('SAFETY(?! NULL)', t):
        o['safety'] = '1'
        last = re.findall('\\{(\\d+)\\}', bare[:bare.find('SAFETY')]) if 'SAFETY' in bare else []
        if last and P(last[-1])[0] == dfn:
            o['_own_saf'] = '1'
    return (o, off, dfn)

def loose(seg, main, gain, off):
    f = re.search('FUMBLES(.*)', main)
    e = re.search('(?:to|at) ' + SPOT + ' ' + YD, seg)
    if not f or not e or 'Lateral to' in main[:f.start()]:
        return gain
    tail = re.sub('\\[[^\\]]*\\]|\\([^)]*\\)', '', f[1])
    s = re.search('(?:touched|recovers|(?:RECOVERED|recovered) by \\{\\d+\\}|out of bounds) at ' + SPOT, tail)
    end = spot(e[1], e[2], e[3], e[4], off)
    if not s or end is None or (at := spot(s[1], s[2], s[3], s[4], off)) is None:
        return gain
    start = end + gain
    if 'and recovers' in tail and 'Lateral' not in tail:
        more = re.match('[^{]*and recovers[^{]*\\{\\d+\\}[^{]*? ' + YD, tail)
        return start - at + (yds(more[1]) if more else 0)
    if at >= end:
        return start - at
    return max(gain, min(0, start - at))

def penalised(seg, pen, gain, lat, P, off):
    m = re.search('PENALTY on (?:\\{(\\d+)\\}|([A-Z]{2,3}))(.*?)enforced at ' + SPOT, pen)
    if not m or (P(m[1])[0] if m[1] else nv(m[2])) != off:
        return (gain, lat)
    e = re.search('(?:to|at) ' + SPOT + ' ' + YD, seg)
    if e:
        end = spot(e[1], e[2], e[3], e[4], off)
    elif 'TOUCHDOWN' in seg:
        end = 0
    else:
        return (gain, lat)
    foul = spot(m[4], m[5], m[6], m[7], off)
    if end is None or foul is None:
        return (gain, lat)
    los = end + gain
    if end < foul:
        return (los - foul, [])
    return (gain, lat)

def order(drives):
    key = lambda p: (p['q'], -p['c'])
    drives = [d[::-1] if len(d) > 1 and key(d[0]) > key(d[-1]) else d for d in drives if d]
    if len(drives) > 1 and key(drives[0][0]) > key(drives[-1][0]):
        drives.reverse()
    out = []
    for d in drives:
        for p in d:
            if not out or (out[-1]['q'], out[-1]['c'], out[-1]['d']) != (p['q'], p['c'], p['d']):
                out.append(p)
    return out

def read_page(h):
    i = h.find('id="play-by-play-all-container"')
    j = h.find('id="play-by-play-scoring-container"', i)
    body = h[i:j if j > i else len(h)] if i >= 0 else ''
    drives, team, q, c = ([], '', 1, 900)
    txt = lambda x: re.sub('\\s+', ' ', H.unescape(re.sub('<[^>]+>', ' ', x))).strip()
    for m in re.finditer('<h4 class="TableBase-title(.*?)</h4>|<tr class="TableBase-bodyTr[^>]*>(.*?)</tr>', body, re.S):
        if m[1] is not None:
            a = re.search('/nfl/teams/([A-Z]{2,3})/', m[1])
            team = nv(a[1]) if a else team
            drives.append([])
            continue
        td = re.findall('<td[^>]*>(.*?)</td>', m[2], re.S)
        if len(td) < 2:
            continue
        dd = re.search('<div class="play-by-play-down-distance">(.*?)</div>', td[1], re.S)
        at = re.search('([A-Z]{2,3}) (\\d+)$', txt(dd[1])) if dd else None
        d = txt(re.sub('<div class="play-by-play-down-distance">.*?</div>', '', td[1], flags=re.S))
        k = re.match('\\((\\d*):(\\d\\d) - (\\d|OT|\\d?OT)\\w*\\)\\s*', d)
        if k:
            q = int(k[3]) if k[3].isdigit() else 5
            c = int(k[1] or 0) * 60 + int(k[2])
            d = d[k.end():]
        if not d:
            continue
        if not drives:
            drives.append([])
        drives[-1].append({'team': team, 'q': q, 'c': c, 'd': d, 'at': (nv(at[1]), int(at[2])) if at else None})
    st = re.search("game_status: '([A-Za-z_ ]+)'", h) or re.search('&quot;status&quot;:&quot;(FINAL|INPROGRESS)', h)
    pts = {}
    for side in ('away', 'home'):
        a = re.search(side + 'score&quot;:\\{&quot;total&quot;:&quot;(\\d+)&quot;', h)
        if a:
            pts[side] = int(a[1])
    return (order(drives), bool(st and st[1].upper().startswith('FINAL')), (pts['away'], pts['home']) if len(pts) == 2 else None)

def build(plays, away, home, week):
    names = Names(week, (away, home))
    pts, out = ({away: 0, home: 0}, [])
    for n, p in enumerate(plays, 1):
        off = p['team'] if p['team'] in pts else home
        dfn = names.other(off)
        los = None
        if p.get('at'):
            los = 100 - p['at'][1] if p['at'][0] == off else p['at'][1]
        o, off, dfn = parse(p['d'], off, dfn, names, los)
        if o['touchdown'] == '1':
            pts[o['td_team']] += 6
        if o.get('extra_point_result') == 'good':
            pts[off] += 1
        if o.get('two_point_conv_result') == 'success':
            pts[off] += 2
        if o.pop('_def2', ''):
            pts[dfn] += 2
        if o.get('field_goal_result') == 'made':
            pts[off] += 3
        if o['safety'] == '1':
            pts[off if o.pop('_own_saf', '') else dfn] += 2
        r = dict.fromkeys(FIELDS, '')
        r.update(o)
        r.update(play_id=str(n), qtr=str(p['q']), time='%d:%02d' % divmod(p['c'], 60), desc=p['d'], total_home_score=str(pts[home]), total_away_score=str(pts[away]), game_seconds_remaining=str((4 - p['q']) * 900 + p['c'] if p['q'] <= 4 else p['c']))
        out.append(r)
    return (out, names)

def fetch(away, home, date):
    keep = '/tmp/pull/closing/cbs_%s_%s_%s.html' % (date, away, home)
    why = 'no plays on the page'
    for wait in (0, 4):
        time.sleep(wait)
        try:
            body = fetch1(away, home, date)
            if plays_on(body) or not os.path.exists(keep):
                if plays_on(body):
                    open(keep, 'w', encoding='utf-8').write(body)
                return body
        except (RuntimeError, OSError) as e:
            why = str(e)
    if os.path.exists(keep):
        print(f'WARNING {away} @ {home}: {why}, using the last good page')
        return open(keep, encoding='utf-8').read()
    raise RuntimeError(why)

def plays_on(body):
    try:
        return bool(read_page(body)[0])
    except Exception:
        return False

def fetch1(away, home, date):
    u = 'https://www.cbssports.com/nfl/gametracker/playbyplay/NFL_%s_%s@%s/' % (date.replace('-', ''), CBS.get(away, away), CBS.get(home, home))
    p = subprocess.run(['curl', '-sS', '-m', '60', '-A', UA, '-w', '\n%{http_code}', u], capture_output=True, text=True, encoding='utf-8', errors='replace')
    body, _, code = p.stdout.rpartition('\n')
    if code != '200':
        raise RuntimeError(f'CBS answered {code or p.stderr.strip()} for {u}')
    return body

def lines(gid):
    if os.path.exists(SCHED):
        with open(SCHED, encoding='utf-8') as f:
            for r in csv.DictReader(f):
                if r['game_id'] == gid:
                    return (r['spread_line'], r['total_line'])
    return ('', '')

def rows(away, home, date, kickoff_ts, week, html=None, end_ts=None, now=None):
    away, home, date = (nv(away), nv(home), str(date))
    date = date if '-' in date else f'{date[:4]}-{date[4:6]}-{date[6:]}'
    if isinstance(kickoff_ts, str):
        kickoff_ts = dt.datetime.fromisoformat(kickoff_ts.replace('Z', '+00:00')).timestamp()
    plays, done, final = read_page(html if html is not None else fetch(away, home, date))
    if not plays:
        return []
    out, names = build(plays, away, home, week)
    season = int(date[:4]) - (int(date[5:7]) < 3)
    gid = f'{season}_{int(week):02d}_{away}_{home}'
    if done:
        z = dict.fromkeys(FIELDS, '')
        z.update(dict.fromkeys(FLAGS, '0'), play_id=str(len(out) + 1), qtr=out[-1]['qtr'], time='0:00', desc='END GAME', game_seconds_remaining='0', total_home_score=out[-1]['total_home_score'], total_away_score=out[-1]['total_away_score'])
        out.append(z)
    now = now or time.time()
    played = lambda r: (int(r['qtr']) - 1) * 900 + 900 - _sec(r) if int(r['qtr']) <= 4 else 3600 + 600 - _sec(r)
    tot, brk = (max(1, played(out[-1])), HALF if int(out[-1]['qtr']) >= 3 else 0)
    end = end_ts or (min(now, kickoff_ts + tot * RATE + brk) if done else now)
    rate = max(0, end - kickoff_ts - brk) / tot
    if not done:
        rate = min(rate, RATE * 1.2)
    sp, tl = lines(gid)
    for r in out:
        t = min(kickoff_ts + played(r) * rate + (HALF if int(r['qtr']) >= 3 else 0), max(end, kickoff_ts))
        r.update(game_id=gid, home_team=home, away_team=away, season=str(season), season_type='REG' if int(week) <= 18 else 'POST', week=str(int(week)), game_date=date, spread_line=sp, total_line=tl, time_of_day=dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z'))
    got = (int(out[-1]['total_away_score']), int(out[-1]['total_home_score']))
    if final and got != final:
        print(f'WARNING {gid}: plays add up to {got[0]}-{got[1]}, page says {final[0]}-{final[1]}', file=sys.stderr)
    if names.miss:
        print(f'WARNING {gid}: no roster match for', sorted(names.miss), file=sys.stderr)
    return out

def _sec(r):
    m, s = r['time'].split(':')
    return int(m) * 60 + int(s)
if __name__ == '__main__':
    a = sys.argv[1:]
    saved = open(a[6], encoding='utf-8').read() if len(a) > 6 else None
    R = rows(a[0], a[1], a[2], a[3] if ':' in a[3] else float(a[3]), a[4], html=saved)
    if len(a) > 5:
        with open(a[5], 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, FIELDS)
            w.writeheader()
            w.writerows(R)
    print(len(R), 'rows', *((R[-1]['total_away_score'] + '-' + R[-1]['total_home_score'], R[-1]['desc'][:60], R[-1]['time_of_day']) if R else ()))
