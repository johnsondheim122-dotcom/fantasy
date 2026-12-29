import json, os, re, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
CUT = {'q': 0.13, 'rb': -0.07, 'dnp': 0.09, 'rep': 0.04, 'repdnp': 0.02}
CAP = 0.75
_MAY = re.compile('\\b(?:will|could|may|might|would|should|expected|likely|figures|plans?|planning|anticipat\\w+|probably|set to|if (?:he|available|active))\\b', re.I)
_LESS = re.compile("\\b(?:won't|will not|may not|might not|wouldn't|not (?:be )?(?:expected|ready|able|likely) (?:to|for)|unlikely to|don't expect)\\b[^,;]{0,40}\\b(?:full|usual|normal|regular|typical|customary) (?:workload|complement|allotment|role|load|snaps|slate|snap share)\\b", re.I)
_FREE = re.compile("\\b(?:no|without(?: an?)?|won't (?:be on|have) an?|not (?:be )?on an?|isn't on an?|off (?:his|the|a)) (?:snap|pitch|play)[- ]count\\b|\\b(?:full|usual|normal|regular|typical|customary) (?:workload|complement of snaps|allotment|slate of snaps|snap share)\\b", re.I)
_CAP = re.compile('\\bpitch[- ]count\\b|\\bon (?:a|some)(?: \\w+){0,3} (?:snap|play)[- ]count\\b|\\b(?:be|been) eased (?:back )?in(?:to)?\\b|\\beas(?:e|es|ing) (?:\\w+ ){0,3}(?:back )?in(?:to)?\\b|\\b(?:monitor|manage|limit|cap|restrict)(?:s|ed|ing)? (?:his |the )(?:workload|snaps|touches|playing time)\\b|\\bas a decoy\\b|\\bemergency (?:role|option|only)\\b', re.I)
_SOFT = re.compile('\\b(?:limited|reduced|smaller|lighter|scaled[- ]back|diminished|part[- ]time) (?:\\w+ )?(?:role|snaps|snap share|workload|capacity|duty|usage|touches)\\b|\\b(?:workload|snaps|touches|playing time|usage)\\b[^,;]{0,30}\\b(?:limited|managed|monitored|restricted|capped|reduced|scaled back)\\b|\\blimited (?:to|in terms of) (?:\\w+ ){0,4}(?:snaps|touches|plays)\\b', re.I)

def words(pieces):
    got = None
    for s in pieces:
        s = re.sub('["“”]', '', s)
        if re.search('\\bif\\b.{0,60}\\bruled out\\b', s, re.I):
            continue
        if _LESS.search(s):
            got = 'cap'
        elif _FREE.search(s):
            got = 'free'
        elif _CAP.search(s) or (_SOFT.search(s) and _MAY.search(s)):
            got = 'cap'
    return got

def role(pos, tag, last, part, say):
    if pos not in ('QB', 'RB', 'WR', 'TE'):
        return None
    if say == 'cap':
        return [CAP, 1, 'on a snap count']
    if tag and say != 'free':
        x = CUT['q'] + (CUT['rb'] if pos == 'RB' else 0) + (CUT['dnp'] if last == 'dnp' else 0)
        return [round(1 - x, 3), 0, 'may play fewer snaps']
    if 'rest' in (part or '') or (not last and (not tag)):
        return None
    return [round(1 - CUT['rep'] - (CUT['repdnp'] if last == 'dnp' else 0), 3), 0, 'on the injury report']

def left(v, usual, r):
    k = v / usual if usual else 1
    if r[1]:
        return v * min(1, max(r[0], (r[0] + 0.03) / k))
    return v * (1 - (1 - r[0]) * min(1, max(0, (k - 0.75) / 0.2)))

def cuts(players, roles, old=None, begun=()):
    out = {n: v for n, v in (old or {}).items() if n in players and players[n]['team'] in begun}
    for n, r in roles.items():
        p = players.get(n)
        if p and p.get('pj') and (p['team'] not in begun):
            d = round(sum((w * (v - left(v, p.get('us'), r)) for v, w in p['pj'])), 2)
            if d >= 0.05:
                out[n] = [d, r[2], r[0], r[1]]
    return out

def usual(week, folder):
    f = f'{folder}usual_wk{week}.json'
    try:
        return json.load(open(f))
    except Exception:
        pass
    q = '&'.join((f'position[]={p}' for p in ('QB', 'RB', 'WR', 'TE')))

    def one(w):
        with urllib.request.urlopen(f'https://api.sleeper.app/projections/nfl/2026/{w}?season_type=regular&{q}', timeout=30) as r:
            return {x['player_id']: (x.get('stats') or {}).get('pts_ppr') or 0 for x in json.load(r)}
    with ThreadPoolExecutor(4) as ex:
        L = list(ex.map(one, range(week - 1, 0, -1)))
    out = {}
    for i in set().union(*L):
        v = [d[i] for d in L if d.get(i, 0) > 3][:4]
        if len(v) > 1:
            out[i] = round(sum(v) / len(v), 2)
    json.dump(out, open(f, 'w'))
    return out

def now(week, folder):
    f = f'{folder}roles_wk{week}.json'
    try:
        with urllib.request.urlopen('https://raw.githubusercontent.com/johnsondheim122-dotcom/fantasy/refs/heads/feed/f%d.json' % (time.time() // 15), timeout=30) as r:
            F = json.load(r)
        if F['wk'] == week and 'ro' in F and (time.time() - F['at'] < 3 * 3600):
            json.dump(F['ro'], open(f, 'w'), ensure_ascii=False)
    except Exception as e:
        print('snap counts: the automatic pull was not reached,', str(e)[:60])
    if os.path.exists(f) and time.time() - os.path.getmtime(f) < 20 * 3600:
        return {n: [v[2], v[3], v[1]] for n, v in json.load(open(f)).items()}
    return {}
