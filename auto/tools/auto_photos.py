import csv, io, json, os, time, urllib.request
APP = 'https://raw.githubusercontent.com/johnsondheim122-dotcom/fantasy/main/ids.json'
NV = 'https://github.com/nflverse/nflverse-data/releases/download/'
POS = {'QB', 'RB', 'WR', 'TE', 'K', 'FB'}

def get(u):
    return urllib.request.urlopen(u, timeout=60).read()

def run(folder):
    f = folder + 'photos.json'
    old = json.load(open(f)) if os.path.exists(f) else {'at': 0, 'ph': {}}
    if time.time() - old['at'] < 12 * 3600:
        return old['ph']
    have, pl, out = (json.loads(get(APP)), json.loads(get('https://api.sleeper.app/v1/players/nfl')), {})
    need = {i for i, x in pl.items() if x.get('team') and i not in have and set(x.get('fantasy_positions') or [x.get('position')]) & POS}
    for i in need:
        if pl[i].get('espn_id'):
            out[i] = str(pl[i]['espn_id'])
    G = {(pl[i].get('gsis_id') or '').strip(): i for i in need if pl[i].get('gsis_id')}
    for u in ('rosters/roster_2026.csv', 'players/players.csv'):
        try:
            for r in csv.DictReader(io.StringIO(get(NV + u).decode())):
                i, e = (r.get('sleeper_id') or G.get(r.get('gsis_id')), (r.get('espn_id') or '').split('.')[0])
                if i in need and e and (i not in out):
                    out[i] = e
        except Exception as x:
            print('FAILED photo list', u, type(x).__name__)
    json.dump({'at': int(time.time()), 'ph': out}, open(f, 'w'))
    return out
