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
    subprocess.run('cd "$GITHUB_WORKSPACE" && git fetch -q --depth 1 origin feed && for f in feed.json graph.json; do git show FETCH_HEAD:$f > /tmp/pull/$f 2>/dev/null || rm -f /tmp/pull/$f; done', shell=True, timeout=120)

def push():
    D, s = ('/tmp/feed/', int(time.time() // 30))
    shutil.rmtree(D, ignore_errors=True)
    os.makedirs(D)
    for n in ['feed.json'] + [f'f{k}.json' for k in range(s - 6, s + 180)]:
        shutil.copy(W + 'feed.json', D + n)
    if os.path.exists(W + 'graph.json'):
        shutil.copy(W + 'graph.json', D + 'graph.json')
        shutil.copy(W + 'graph.json', D + f"graph-{json.load(open(W + 'graph.json'))['at']}.json")
    return subprocess.run('cd /tmp/feed && git init -q -b feed && git add . && git -c user.name=pull -c user.email=noreply@github.com commit -q -m feed && git push -q -f "https://x-access-token:$GH_TOKEN@github.com/$GITHUB_REPOSITORY" feed', shell=True).returncode == 0

def watch(until, line=False):
    n = 0
    while time.time() < until:
        a = time.time()
        try:
            if n % 5 == 0:
                newest()
            r = subprocess.run([sys.executable, '-I', W + 'tools/auto_quick.py'], cwd=W, capture_output=True, text=True, timeout=90)
            out = (r.stdout or '').strip().splitlines()
            if out and out[-1].startswith('new'):
                push()
            if r.returncode or n == 0 or out[-1:] != ['nothing new']:
                print(dt.datetime.now(ZoneInfo('America/New_York')).strftime('%-I:%M:%S %p'), f'look, {time.time() - a:.0f} s:', ' | '.join(out)[-300:], (r.stderr or '')[-300:], flush=True)
        except Exception as e:
            print('look failed', type(e).__name__, flush=True)
        n += 1
        if line and gh(f'repos/{R}/actions/workflows/{WF}/runs?per_page=5', '-q', '[.workflow_runs[]|select(.status=="pending" or .status=="queued" or .status=="waiting")]|length') not in ('', '0'):
            return
        time.sleep(max(0, min(until - time.time(), 45 - (time.time() - a))))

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
    return push()

def chain():
    if gh(f'repos/{R}/actions/workflows/{WF}/runs?per_page=10', '-q', '[.workflow_runs[]|select(.status=="pending" or .status=="queued" or .status=="waiting")]|length') in ('', '0'):
        gh('-X', 'POST', f'repos/{R}/actions/workflows/{WF}/dispatches', '-f', 'ref=main', '-f', 'inputs[next]=1')
        print('started the next one')
day = lambda: dt.datetime.now(ZoneInfo('America/New_York')).hour >= 6
since = t0 - ts(gh(f"repos/{R}/actions/runs/{os.environ['GITHUB_RUN_ID']}", '-q', '.created_at'))
timer = nxt and since > 240
last()
print(f'{kind}, next {nxt}, waited {since:.0f} s, feed {age():.0f} min old', flush=True)
ok = True
if timer or not nxt:
    if not nxt and kind == 'schedule' and (age() < 6):
        print('fresh enough')
    else:
        ok = pull()
    chain()
elif day():
    ok = False
    watch(time.time() + min(600, (9.2 - age()) * 60))
    while True:
        a = time.time()
        ok = pull() or ok
        if time.time() - t0 > 42 * 60 or not day():
            break
        watch(a + 600)
    if day():
        watch(t0 + 64 * 60, True)
sys.exit(0 if ok else 1)
