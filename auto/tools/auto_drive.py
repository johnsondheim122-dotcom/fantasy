import datetime as dt, json, os, shutil, subprocess, sys, time
from zoneinfo import ZoneInfo
W, R, WF = ('/tmp/pull/', os.environ['GITHUB_REPOSITORY'], 'pull.yml')
t0, nxt, kind = (time.time(), os.environ.get('NEXT') == '1', os.environ['GITHUB_EVENT_NAME'])

def gh(*a):
    r = subprocess.run(['gh', 'api', *a], capture_output=True, text=True, timeout=60)
    if r.returncode:
        print('gh:', (r.stderr or r.stdout).strip()[:200])
    return r.stdout.strip() if not r.returncode else ''

def ts(s):
    return dt.datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp() if s else 0

def age():
    try:
        return (time.time() - json.load(open(W + 'feed.json'))['at']) / 60
    except Exception:
        return 1000000.0

def newest():
    subprocess.run('cd "$GITHUB_WORKSPACE" && git fetch -q --depth 1 origin main && git checkout -q -f FETCH_HEAD && cp -r auto/tools /tmp/pull/', shell=True, timeout=120)

def last():
    subprocess.run('cd "$GITHUB_WORKSPACE" && git fetch -q --depth 1 origin feed && for f in feed.json graph.json lp.json bd.json $(git show FETCH_HEAD:bd.json 2>/dev/null | grep -o "board-[0-9-]*.json"); do git show FETCH_HEAD:$f > /tmp/pull/$f 2>/dev/null || rm -f /tmp/pull/$f; done; mkdir -p /tmp/pull/closing; mv -f /tmp/pull/lp.json /tmp/pull/closing/lp_log.json 2>/dev/null; true', shell=True, timeout=120)

def seal():
    F, c = (json.load(open(W + 'feed.json')), W + 'closing/close.json')
    if not os.path.exists(c) and (F.get('cl') or OLD.get('cl')):
        json.dump(F.get('cl') or OLD['cl'], open(c, 'w'))
    q = json.load(open(c)) if os.path.exists(c) else None
    if q and q['wk'] == F['wk'] and (F.get('cl') != q):
        F['cl'] = q
        json.dump(F, open(W + 'feed.json.new', 'w'), ensure_ascii=False, separators=(',', ':'))
        os.replace(W + 'feed.json.new', W + 'feed.json')
OLD, SEEN = ({}, set())

def closing():
    try:
        import auto_inj
        wk, now = (json.load(open(W + 'feed.json'))['wk'], time.time())
        due = {(k, z) for over, k in auto_inj.schedule(wk)[0].values() if k and (not over) for z in (100, 330) if 0 < k - now <= z} - SEEN
    except Exception as e:
        print('closing lines: no schedule', type(e).__name__, flush=True)
        return
    if due:
        SEEN.update(due)
        close_()
        push()

def close_(wait=True):
    o, r = R.split('/')
    p = subprocess.Popen(['timeout', '70', 'node', W + 'tools/auto_close.js', f'https://{o}.github.io/{r}/', W + 'closing/close.json'], stdout=sys.stdout, stderr=subprocess.DEVNULL)
    if wait:
        p.wait()

def push():
    D, s = ('/tmp/feed/', int(time.time() // 15))
    shutil.rmtree(D, ignore_errors=True)
    os.makedirs(D)
    seal()
    for n in ['feed.json'] + [f'f{k}.json' for k in range(s - 8, s + 360)]:
        shutil.copy(W + 'feed.json', D + n)
    if os.path.exists(W + 'graph.json'):
        shutil.copy(W + 'graph.json', D + 'graph.json')
        shutil.copy(W + 'graph.json', D + f"graph-{json.load(open(W + 'graph.json'))['at']}.json")
    bd = W + 'bd.json'
    if not os.path.exists(bd):
        open(bd, 'w').write('{}')
    for n in ['bd.json'] + [f'b{k}.json' for k in range(s // 4 - 2, s // 4 + 90)]:
        shutil.copy(bd, D + n)
    f = json.load(open(bd)).get('f')
    if f:
        shutil.copy(W + f, D + f)
    if os.path.exists(W + 'closing/lp_log.json'):
        shutil.copy(W + 'closing/lp_log.json', D + 'lp.json')
    return subprocess.run('cd /tmp/feed && git init -q -b feed && git add . && git -c user.name=pull -c user.email=noreply@github.com commit -q -m feed && git push -q -f "https://x-access-token:$GH_TOKEN@github.com/$GITHUB_REPOSITORY" feed', shell=True).returncode == 0

def ahead(wait=False):
    f = W + 'closing/ahead.json'
    old = time.time() - json.load(open(f))['at'] if os.path.exists(f) else 1000000000.0
    if json.load(open(W + 'feed.json'))['wk'] >= 17 or old < (20 if wait else 55) * 60:
        return
    if wait or not NEXT or NEXT[0].poll() is not None:
        NEXT[:] = [subprocess.Popen(['timeout', '400', sys.executable, '-I', W + 'tools/pull.py', '--ahead'], cwd=W, stdout=open('/tmp/ahead.txt', 'w'), stderr=subprocess.STDOUT)]
        if wait:
            NEXT[0].wait()
            print('next week read:', open('/tmp/ahead.txt').read().strip().splitlines()[-1:], flush=True)
NEXT, ASKED = ([], [0])

def board():
    if time.time() - ASKED[0] < 200:
        return False
    ASKED[0] = time.time()
    for i in range(2):
        r = subprocess.run([sys.executable, '-I', W + 'tools/auto_board.py'], cwd=W, capture_output=True, text=True, timeout=200)
        said = (r.stdout.strip() or r.stderr.strip() or '-').splitlines()[-1][:200]
        if said != 'needs next week':
            break
        ahead(True)
    if not said.startswith(('not yet', 'board is up')):
        print('board:', said, flush=True)
    if said.startswith(('posted', 'fixed')):
        push()
    return said.startswith('posted')

def watch(until):
    n = 0
    while time.time() < until:
        a, out = (time.time(), [])
        try:
            if n % 5 == 0:
                newest()
            r = subprocess.run([sys.executable, '-I', W + 'tools/auto_quick.py'], cwd=W, capture_output=True, text=True, timeout=90)
            out = (r.stdout or '').strip().splitlines()
            if out and out[-1].startswith('new'):
                push()
            if r.returncode or n == 0 or out[-1:] != ['nothing new']:
                print(dt.datetime.now(ZoneInfo('America/New_York')).strftime('%-I:%M:%S %p'), f'look, {time.time() - a:.0f} s:', ' | '.join(out)[-300:], (r.stderr or '')[-300:], flush=True)
            if out and out[0] == 'on: 0' and board():
                return
        except Exception as e:
            print('look failed', type(e).__name__, flush=True)
        closing()
        gap = 20 if out and out[0].startswith('on:') and (int(out[0][3:]) in (1, 2, 3)) else 45
        n += 1
        time.sleep(max(0, min(until - time.time(), gap - (time.time() - a))))

def pull():
    try:
        newest()
        r = subprocess.run([sys.executable, '-I', W + 'tools/pull.py'], cwd=W, capture_output=True, text=True, timeout=780)
    except subprocess.TimeoutExpired as e:
        print('pull took too long', str(e.cmd)[-40:], flush=True)
        return False
    print(dt.datetime.now(ZoneInfo('America/New_York')).strftime('%-I:%M %p'), 'pull', 'ok' if not r.returncode else 'failed: ' + r.stderr[-1500:], flush=True)
    if 'season over' in r.stderr:
        sys.exit(0)
    if r.returncode:
        return False
    for l in r.stdout.splitlines():
        if l.startswith(('feed:', 'graph:', 'FAILED')):
            print('  ', l[:200], flush=True)
    sent = push()
    ahead()
    o, r = R.split('/')
    subprocess.Popen(['timeout', '100', 'node', W + 'tools/auto_gaps.js', f'https://{o}.github.io/{r}/', W + 'gap.json'], stdout=sys.stdout, stderr=subprocess.DEVNULL, start_new_session=True)
    close_(False)
    return sent

def chain():
    if gh(f'repos/{R}/actions/workflows/{WF}/runs?per_page=10', '-q', '[.workflow_runs[]|select(.status=="pending" or .status=="queued" or .status=="waiting")]|length') in ('', '0'):
        gh('-X', 'POST', f'repos/{R}/actions/workflows/{WF}/dispatches', '-f', 'ref=main', '-f', 'inputs[next]=1')
        print('started the next one')
last()
sys.path.insert(0, W + 'tools')
try:
    OLD.update(json.load(open(W + 'feed.json')))
except Exception:
    pass
print(f'{kind}, next {nxt}, feed {age():.0f} min old', flush=True)
ok, bad = (False, 0)
watch(time.time() + max(0, min(600, (9.2 - age()) * 60)))
while True:
    a = time.time()
    good = pull()
    ok, bad = (good or ok, 0 if good else bad + 1)
    if not good:
        shutil.rmtree('/tmp/nfv', ignore_errors=True)
    if time.time() - t0 > 42 * 60:
        break
    watch(a + (600 if good or bad > 2 else 150))
chain()
watch(time.time() + 60)
sys.exit(0 if ok else 1)
