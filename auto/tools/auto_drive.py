import datetime as dt, json, os, subprocess, sys, time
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
    return (time.time() - ts(gh(f'repos/{R}/commits/feed', '-q', '.commit.committer.date'))) / 60

def pull():
    try:
        subprocess.run('cd "$GITHUB_WORKSPACE" && git fetch -q --depth 1 origin main && git checkout -q -f FETCH_HEAD && cp -r auto/tools /tmp/pull/', shell=True, timeout=120)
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
    sh = 'rm -rf /tmp/feed && mkdir /tmp/feed && cp /tmp/pull/feed.json /tmp/feed/ && (cp /tmp/pull/graph.json /tmp/feed/ 2>/dev/null || true) && cd /tmp/feed && git init -q -b feed && git add . && git -c user.name=pull -c user.email=noreply@github.com commit -q -m feed && git push -q -f "https://x-access-token:$GH_TOKEN@github.com/$GITHUB_REPOSITORY" feed'
    return subprocess.run(sh, shell=True).returncode == 0

def chain():
    if gh(f'repos/{R}/actions/workflows/{WF}/runs?per_page=10', '-q', '[.workflow_runs[]|select(.status=="pending" or .status=="queued" or .status=="waiting")]|length') in ('', '0'):
        gh('-X', 'POST', f'repos/{R}/actions/workflows/{WF}/dispatches', '-f', 'ref=main', '-f', 'inputs[next]=1')
        print('started the next one')
day = lambda: dt.datetime.now(ZoneInfo('America/New_York')).hour >= 6
since = t0 - ts(gh(f"repos/{R}/actions/runs/{os.environ['GITHUB_RUN_ID']}", '-q', '.created_at'))
timer = nxt and since > 240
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
    time.sleep(max(0, min(600, (9.2 - age()) * 60)))
    while True:
        a = time.time()
        ok = pull() or ok
        if time.time() - t0 > 42 * 60 or not day():
            break
        time.sleep(max(0, 600 - (time.time() - a)))
sys.exit(0 if ok else 1)
