import datetime as dt, glob, json, os, re, sys, time, urllib.request
B = '/tmp/pull/'
sys.path.insert(0, B + 'tools')
import implied
from blend import nk, short, FIX
C = os.environ.get('SB_CLOSING', B + 'closing/')
ET = dt.timezone(dt.timedelta(hours=-5))
WK = int(next((a for a in sys.argv[1:] if a.isdigit())))
NOW = dt.datetime.now(ET)
STAMP = NOW.strftime('%m%d_%H%M')
get = lambda u: json.load(urllib.request.urlopen(u, timeout=60))
GAMES = {f'{a}@{h}': k for a, h, k in implied.schedule(WK)}
KINDS = ('CBS', 'DS', 'POLYMARKET', 'BOOKS', 'PROPS', 'FP', 'OG', 'PUBLIC', 'WEATHER')
ROOF = ('ARI', 'ATL', 'DAL', 'DET', 'HOU', 'IND', 'LAC', 'LAR', 'LV', 'MIN', 'NO')
WHO = {}
CBS_JS = "await new Promise(r=>setTimeout(r,900));const u=location.pathname.split('/'),pos=u[4],N=v=>parseFloat(v)||0,rows=[...document.querySelectorAll('table tbody tr')].slice(0,{RB:95,WR:110,TE:50}[pos]||40).map(x=>{const c=[...x.children].map(c=>c.innerText.trim()),nm=pos==='DST'?x.querySelector('a[href*=teams]').getAttribute('href').split('/')[3]:(x.querySelector('.CellPlayerName--long a')?.innerText||c[0]);return nm+'|'+(pos==='QB'?(.04*N(c[4])+4*N(c[6])-N(c[7])+.1*N(c[10])+6*N(c[12])-2*N(c[13])).toFixed(1):c[c.length-2])}).filter(r=>!/RB|WR|TE/.test(pos)||+r.split('|')[1]>=3);['CBS '+pos+' wk '+u[6]].concat(rows.join(';').match(/.{1,950}/g))"
DS_JS = "let n=-1;for(let i=0;i<40;i++){const c=document.querySelectorAll('tbody tr').length;if(c===n&&i>5)break;n=c;window.scrollTo(0,document.body.scrollHeight);await new Promise(r=>setTimeout(r,450))}const cl=e=>e.innerText.trim().split(/[^!-~]+/).join(' '),ix=[...document.querySelectorAll('thead th')].findIndex(x=>/^DS Proj/i.test(cl(x))),rs=[...document.querySelectorAll('tbody tr')].map(r=>[...r.children].map(cl)).filter(c=>c.length>9).slice(0,180).map(c=>{const w=c[1].split(' '),p=w.pop().replace(/[0-9]/g,'');w.pop();return w.join(' ')+'|'+p+'|'+c[ix]}).filter(r=>+r.split('|')[2]>=3);['DS wk '+location.pathname.split('/')[2]].concat(rs.join(';').match(/.{1,950}/g))"
PM_JS = "const ev=[];for(let o=0;o<3000;){const r=await fetch('https://gamma-api.polymarket.com/events?tag_slug=nfl&closed=false&limit=200&offset='+o).then(r=>r.json()).catch(e=>[]);if(!r.length)break;ev.push(...r);o+=r.length}const C=s=>({la:'LAR',jac:'JAX',wsh:'WAS'})[s]||s.toUpperCase(),J=JSON.parse,out=ev.filter(e=>e.slug.startsWith('nfl-')&&e.slug.split('-').length===6&&e.slug.slice(-10)>='%s'&&e.slug.slice(-10)<='%s').map(e=>{const s6=e.slug.split('-'),k=C(s6[1])+'@'+C(s6[2]),near=t=>e.markets.filter(m=>m.sportsMarketType===t&&m.bestAsk-m.bestBid<=.08).map(m=>({m,p:(+m.bestBid+ +m.bestAsk)/2})).sort((x,y)=>Math.abs(x.p-.5)-Math.abs(y.p-.5))[0],s=near('spreads'),t=near('totals'),ml=e.markets.find(m=>m.sportsMarketType==='moneyline');if(!s||!t||!ml)return k+' none';const mar=(J(s.m.outcomes)[0]===J(ml.outcomes)[0]?1:-1)*(-s.m.line+(s.p-.5)/.0295),tot=+t.m.line+(t.p-.5)/.04;return k+' '+((tot+mar)/2).toFixed(2)+' '+((tot-mar)/2).toFixed(2)});['POLYMARKET wk %d'].concat(out.join(';').match(/.{1,950}/g))"
LOAD = "const W=ms=>new Promise(r=>setTimeout(r,ms)),O=()=>document.querySelectorAll('.odds-offer').length,t0=Date.now();for(let i=0;i<40&&!O();i++)await W(250);let nn=O(),last=Date.now();while(Date.now()-t0<%d&&O()<%d){const s=document.getElementById('offersIntersectionObserver');if(!s)break;s.scrollIntoView({block:'end'});await W(100);window.scrollBy(0,-900);await W(50);if(O()!==nn){nn=O();last=Date.now()}else if(Date.now()-last>%d)break}window.__go=(window.__go||0)+1;const MORE=O()<%d&&window.__go<%d&&O()!==window.__n&&!!document.getElementById('offersIntersectionObserver');window.__n=O()"
BOOKS_JS = "const N={cardinals:'ARI',falcons:'ATL',ravens:'BAL',bills:'BUF',panthers:'CAR',bears:'CHI',bengals:'CIN',browns:'CLE',cowboys:'DAL',broncos:'DEN',lions:'DET',packers:'GB',texans:'HOU',colts:'IND',jaguars:'JAX',chiefs:'KC',raiders:'LV',chargers:'LAC',rams:'LAR',dolphins:'MIA',vikings:'MIN',patriots:'NE',saints:'NO',giants:'NYG',jets:'NYJ',eagles:'PHI',steelers:'PIT','49ers':'SF',seahawks:'SEA',buccaneers:'TB',titans:'TEN',commanders:'WAS'},code=s=>N[s.split('-').pop()],T=location.pathname.includes('total'),im=o=>{o=o==='EVEN'?100:+o;return o>0?100/(o+100):-o/(100-o)},med=v=>[...v].sort((a,b)=>a-b)[v.length>>1],B=[...document.querySelector('.odds-offers-header').children].map(c=>(c.querySelector('img')||{alt:''}).alt.replace('Logo for ','')),R=[...document.querySelectorAll('.odds-offer')].filter(x=>x.children.length>15),A=[...document.querySelectorAll('a')].filter(a=>/View Matchup/i.test(a.innerText)),S={},out=R.map((r,i)=>{const s=A[i].getAttribute('href').split('/')[3].split('-vs-'),city=r.children[0].innerText.split('(')[0].trim().toLowerCase().replace(/[^a-z0-9]+/g,'-'),aw=s.find(x=>x.startsWith(city))||s[0],ho=s.find(x=>x!==aw),L=[...r.children].map((c,j)=>{if(!B[j]||/Best|Kalshi|Polymarket/.test(B[j]))return null;const t=c.innerText.replace(/[()]/g,'').split(/[^!-~]+/).filter(x=>x&&x!=='O'&&x!=='U'),a=t[0]==='PK'?0:+t[0],p=im(t[1]),q=im(t[3]);if(t.length<4||isNaN(a+p+q)||p+q<.95||p+q>1.25)return null;S[B[j]]=1;const e=p/(p+q)-.5;return a+(T?e/.04:-e/.0295)}).filter(x=>x!==null);if(!L.length)return code(aw)+'@'+code(ho)+' NaN 0';const m=med(L),k=L.filter(x=>Math.abs(x-m)<=1.5);return code(aw)+'@'+code(ho)+' '+(k.reduce((a,b)=>a+b)/k.length).toFixed(2)+' '+k.length});['BOOKS '+(T?'total':'spread')+' wk '+new URLSearchParams(location.search).get('week')+' from '+Object.keys(S).join(', ')].concat(out.join(';').match(/.{1,950}/g))"
FP_JS = "const KEEP='%s'.split(','),key=n=>{const w=n.toLowerCase().replace(/[^a-z ]/g,'').split(' ').filter(x=>x&&!['jr','sr','ii','iii','iv'].includes(x));return w[0][0]+' '+w.slice(1).join('')},T=e=>e.innerText.trim().split(/[^!-~]+/).join(' '),H=[...document.querySelector('.odds-offers-header').children].map(c=>(c.querySelector('img')||{alt:''}).alt.replace('Logo for ','').trim()),R=MORE?[]:[...document.querySelectorAll('.odds-offer')].map(r=>{const k=[...r.children],m=T(k[0]).match(/^[A-Z]+ at [A-Z]+ (.+) ([A-Z]{2,3}) - (QB|RB|WR|TE|K)$/);if(!m||!KEEP.includes(key(m[1])))return 0;const a=['PrizePicks','Underdog'].map(b=>{const e=k[H.indexOf(b)],x=(e?T(e):'').match(/^O ([0-9.]+) [(]([^)]+)[)] U [0-9.]+ [(]([^)]+)[)]/);return x?x.slice(1).join(' '):''});return a[0]||a[1]?m[1].replace(/[.]/g,'')+'|'+m[2]+'|'+m[3]+'|'+a.join('|'):0}).filter(Boolean);['FP wk '+(document.title.match(/Week ([0-9]+)/)||[])[1]+' '+O()+' rows on the page'].concat(R.join(';').match(/.{1,950}/g)||[])"
OG_JS = "const W=ms=>new Promise(r=>setTimeout(r,ms)),nl=String.fromCharCode(10),t0=Date.now(),KEEP='%s'.split(','),key=n=>{const w=n.toLowerCase().replace(/[^a-z ]/g,'').split(' ').filter(x=>x&&!['jr','sr','ii','iii','iv'].includes(x));return w[0][0]+' '+w.slice(1).join('')},S=window.__og??=(()=>{const L=[...new Set([...document.querySelectorAll('a[href*=markets]')].map(a=>a.getAttribute('href')).filter(h=>/-at-.+-20[0-9][0-9]-[0-9]+-[0-9]+-/.test(h)))],n=Math.ceil(L.length/3);return {L:L.slice(%d*n,(%d+1)*n),i:0,G:[],P:{},bad:0,np:0,last:''}})(),btn=n=>[...document.querySelectorAll('button,[role=tab]')].find(b=>b.innerText.trim()===n),rd=()=>{const o={};let y=0,n=0;for(const s of document.body.innerText.split(nl).map(s=>s.trim())){let m;if(m=s.match(/^Yes ([0-9]+)/))y=+m[1];else if(m=s.match(/^No ([0-9]+)/))n=+m[1];else if((m=s.match(/^(.+) Yes$/))&&m[1]!=='Trade'){if(y&&n)o[m[1]]=(y/(y+n)).toFixed(3);y=n=0}}return o};while(S.i<S.L.length&&Date.now()-t0<30000){const h=S.L[S.i];if(location.pathname!==h)window.next.router.push(h);let g={},was='';for(let k=0;k<22;k++){await W(200);if(location.pathname!==h)continue;g=rd();was=Object.keys(g).join();if(was&&was!==S.last&&/Over/.test(was))break}if(!was||was===S.last){S.bad++;S.i++;continue}S.last=was;S.G.push(h.split('/')[2]+'~'+Object.entries(g).map(([k,v])=>k+' '+v).join('~'));for(let k=0;k<6&&!btn('Player Props');k++)await W(200);if(!btn('Player Props')){S.np++;S.i++;continue}btn('Player Props').click();await W(600);for(const [c,t] of [['Touchdowns','TD'],['Passing Yards','PY'],['Rushing Yards','RY'],['Receiving Yards','CY'],['Total Receptions','R'],['Total Passing Touchdowns','PT']]){const b=btn(c);if(!b)continue;b.click();let o={},k='';for(let i=0;i<12;i++){await W(130);o=rd();k=Object.keys(o).join();if(k&&k!==was)break}if(!k||k===was)continue;was=k;for(const [n,v] of Object.entries(o)){const m=n.match(/^(.+) over ([0-9.]+)$/),w=m?m[1]:n;if(KEEP.includes(key(w)))(S.P[w]??=[]).push(t+' '+(m?m[2]:'0.5')+' '+v)}}S.i++}S.i<S.L.length?['STILL GOING, '+S.i+' of '+S.L.length+' games read. Run the same script again.']:['OG %d wk %d '+S.G.length+' games, '+S.np+' without player props yet, '+S.bad+' did not load'].concat((S.G.join(';')+'!!'+Object.entries(S.P).map(([n,v])=>n+'|'+v.join(',')).join(';')).match(/.{1,950}/g))"
PUBLIC_JS = "await new Promise(r=>setTimeout(r,1500));const N={cardinals:'ARI',falcons:'ATL',ravens:'BAL',bills:'BUF',panthers:'CAR',bears:'CHI',bengals:'CIN',browns:'CLE',cowboys:'DAL',broncos:'DEN',lions:'DET',packers:'GB',texans:'HOU',colts:'IND',jaguars:'JAX',chiefs:'KC',raiders:'LV',chargers:'LAC',rams:'LAR',dolphins:'MIA',vikings:'MIN',patriots:'NE',saints:'NO',giants:'NYG',jets:'NYJ',eagles:'PHI',steelers:'PIT','49ers':'SF',seahawks:'SEA',buccaneers:'TB',titans:'TEN',commanders:'WAS'},T=e=>e.innerText.trim().split(/[^!-~]+/).join(' '),code=s=>N[s.toLowerCase().split(' ').pop()],V=location.host.includes('vsin'),X=location.pathname.includes('/games'),out=[];if(X){const L=document.body.innerText.split(String.fromCharCode(10)).map(s=>s.trim());L.forEach((s,i)=>{if(s==='AT'&&code(L[i-1]||'')&&code(L[i+1]||'')){const w=L[i+2].split(String.fromCharCode(183)).slice(2).join(' ');out.push(code(L[i-1])+'@'+code(L[i+1])+'|'+w.replace(/[^A-Za-z0-9 ]/g,'').trim())}})}else if(V){const R=[...document.querySelectorAll('tr')].map(r=>[...r.children].map(T)).filter(c=>c.length>9&&code(c[1]));for(let i=0;i+1<R.length;i+=2){const a=R[i],b=R[i+1],n=x=>parseInt(x);out.push(code(a[1])+'@'+code(b[1])+' '+[a[4],a[3],a[7],a[6]].map(n).join(' '))}}else{const C=k=>[...document.querySelectorAll('.consensus-table-'+k+'--0')],P=x=>[...x.querySelectorAll('.trend-graph-percentage')].map(e=>parseInt(T(e))),A=C('spread'),B=C('total');A.forEach((x,i)=>{const w=T(x.querySelector('.event-header')).split(' '),p=P(x),q=B[i]?P(B[i]):[];out.push(code(w[0])+'@'+code(w.pop())+' '+[p[0],p[1],q[0],q[1]].join(' '))})}[(X?'WEATHER ':'PUBLIC ')+(V?'vsin':'scoresandodds')+' wk %d '+out.length+' games'].concat(out.join(';').match(/.{1,950}/g)||[])"
VSIN_JS = ''
PROPS_JS = "const KEEP='%s'.split(','),key=n=>{const w=n.toLowerCase().replace(/[^a-z ]/g,'').split(' ').filter(x=>x&&!['jr','sr','ii','iii','iv'].includes(x));return w[0][0]+' '+w.slice(1).join('')},mk=s=>{s=s.toLowerCase();if(/long|att|comp|first|1st|alt|[+&]|half|quarter/.test(s))return 0;const y=/y(ar)?ds/.test(s);return /^anytime/.test(s)?'TD':/^(tds?|touchdowns?)$/.test(s)?'TDS':/^pass/.test(s)?(y?'PY':/td|touchdown/.test(s)?'PT':0):/^rush/.test(s)&&y?'RY':/^rec/.test(s)&&y?'CY':/^(receptions|catches|recs?)$/.test(s)?'R':/^int/.test(s)?'I':0},G={},un={},nl=String.fromCharCode(10),T=()=>(document.querySelector('main')||document.body).innerText,P=()=>T().match(/Page ([0-9]+) of ([0-9]+)/)||[0,1,1],read=()=>{const L=T().split(nl).map(s=>s.trim());L.forEach((s,i)=>{const m=s.match(/^(QB|RB|WR|TE|FB) - ([A-Z]{2,3}) /);if(!m||!L[i-1]||!KEEP.includes(key(L[i-1])))return;const t=mk(L[i+1]);if(!t){un[L[i+1]]=(un[L[i+1]]||0)+1;return}const p=(L[i+3]||'').match(/O ([^ ]+)(?: [|] U ([^ ]+))?/)||[],pr=(p[1]||'NL')+'/'+(p[2]||'');if(!/^[0-9.]+$/.test(L[i+2]||'')||/NL/.test(pr)&&!/Y$|^R$/.test(t))return;(G[L[i-1].replace(/[.]/g,'')+'|'+m[2]]??={})[t]=L[i+2]+' '+pr})};const nx=()=>[...document.querySelectorAll('button,a')].find(x=>/next page/i.test(x.innerText+(x.getAttribute('aria-label')||'')+(x.querySelector('[aria-label]')?.getAttribute('aria-label')||''))),up=()=>{const L=T().split(nl).map(s=>s.trim()),at=L.findIndex(s=>/^(QB|RB|WR|TE|FB) - [A-Z]{2,3} /.test(s));return P()[0]&&at>0&&/^[0-9.]+$/.test(L[at+2]||'')},ok=async n=>{for(let i=0;i<n&&!up();i++)await new Promise(r=>setTimeout(r,250))};await ok(60);for(let i=0;i<20&&!nx();i++)await new Promise(r=>setTimeout(r,250));window.__sb={G,un};read();const tot=+P()[2];for(let k=1;k<tot&&k<60;k++){const b=nx();if(!b)break;const c=P()[1];b.click();for(let w=0;w<50&&P()[1]===c;w++)await new Promise(r=>setTimeout(r,100));await new Promise(r=>setTimeout(r,150));await ok(12);read()}['PROPS wk '+(document.title.match(/Week ([0-9]+)/)||[])[1]+' read '+P()[1]+' of '+tot+' pages, other markets '+JSON.stringify(un).replace(/[^A-Za-z0-9:, ]/g,'')].concat((Object.entries(G).map(([k,v])=>k+'|'+Object.entries(v).map(([a,b])=>a+' '+b).join(',')).join(';').match(/.{1,950}/g))||[])"
HASH = "const HH=a=>(a||[]).map((p,i)=>p+'#'+(i+1)+'/'+a.length+'/'+[...p.replace(/ /g,'')].reduce((s,c)=>(s*31+c.charCodeAt(0))%9973,7));"

def script(kind, keep='', n=0):
    ks = sorted((k.astimezone(dt.timezone.utc).date().isoformat() for k in GAMES.values()))
    ahead = sum((k > NOW for k in GAMES.values()))
    s = {'CBS': lambda: CBS_JS, 'DS': lambda: DS_JS, 'POLYMARKET': lambda: PM_JS % (ks[0], ks[-1], WK), 'BOOKS': lambda: LOAD % (28000, ahead, 24000, ahead, 4) + ';' + BOOKS_JS, 'PROPS': lambda: PROPS_JS % keep if not n else (PROPS_JS % keep).replace("['PROPS wk '", f"['PROPS {n} wk '"), 'FP': lambda: LOAD % (30000, 190 if n else min(170, 11 * ahead), 9000 if n else 24000, 190 if n else min(170, 11 * ahead), n or 3) + ';' + FP_JS % keep, 'OG': lambda: OG_JS % (keep, n, n, n + 1, WK), 'PUBLIC': lambda: PUBLIC_JS % WK, 'VSIN': lambda: VSIN_JS % (WK, keep, WK)}[kind]()
    if kind == 'VSIN':
        return s
    i = s.rindex('.concat(')
    s = HASH + s[:i] + '.concat(HH(' + s[i + 8:-1] + '))'
    if kind in ('BOOKS', 'FP'):
        j = s.rindex("['" + kind)
        s = s[:j] + "MORE?['STILL GOING, '+O()+' rows so far. Run the same script again.']:" + s[j:]
    return s

def checksum(p):
    s = 7
    for c in p.replace(' ', ''):
        s = (s * 31 + ord(c)) % 9973
    return s
CBS_URL = 'https://www.cbssports.com/fantasy/football/stats/%s/2026/%d/projections/ppr/'
keepers = lambda: ','.join(sorted({v[0] for v in priced().values() if v[3] and v[2] != 'K'}))

def priced():
    pl = get('https://api.sleeper.app/v1/players/nfl')
    out = {}
    for r in get('https://api.sleeper.app/v1/league/1388202906267680768/rosters?t=%d' % time.time()):
        for i in r.get('players') or []:
            x = pl.get(i, {})
            if x.get('position') in ('QB', 'RB', 'WR', 'TE', 'K'):
                n = x.get('full_name') or f"{x.get('first_name')} {x.get('last_name')}"
                out[n] = (short(n), FIX.get(x.get('team'), x.get('team')), x['position'], 'league')
    return out

def blocks(txt):
    s = [json.loads(f'"{m}"') for m in re.findall('"((?:[^"\\\\]|\\\\.)*)"', txt)] or [l for l in txt.splitlines() if l.strip()]
    out = []
    for x in s:
        if x.split(' ')[0] in KINDS and ' wk ' in x[:40]:
            out.append([x.split(' ')[0], x, []])
        elif out:
            out[-1][2].append(x.strip('\n'))
    return out
PD = f'/tmp/pull/tmp/parts_wk{WK}/'

def settle(bl):
    os.makedirs(PD, exist_ok=True)
    out, wrong = ([], [])
    for kind, head, parts in bl:
        if parts and (not any((re.search('#\\d+/\\d+/\\d+$', p) for p in parts))):
            out.append([kind, head, ''.join(parts)])
            continue
        tag = re.match('.*? wk \\d+', head).group(0)
        f = PD + re.sub('\\W+', '_', tag) + '.json'
        have = json.load(open(f)) if os.path.exists(f) and time.time() - os.path.getmtime(f) < 900 else {}
        for p in parts:
            m = re.fullmatch('(.*)#(\\d+)/(\\d+)/(\\d+)', p, re.S)
            if not m:
                wrong.append(f'{tag}: a piece has no #number at its end ({p[:30]!r} ...)')
            elif checksum(m[1]) != int(m[4]):
                wrong.append(f'{tag}: piece {m[2]} of {m[3]} was not copied exactly ({m[1][:25]!r} ... {m[1][-25:]!r})')
            else:
                if have.get('n') != m[3] or len(have['p']) == int(have['n']):
                    have = {'n': m[3], 'p': {}}
                have['p'][m[2]] = m[1]
        have['head'] = head
        json.dump(have, open(f, 'w'))
        n = int(have.get('n') or 0)
        if n and len(have['p']) == n:
            out.append([kind, head, ''.join((have['p'][str(i + 1)] for i in range(n)))])
        else:
            wrong.append(f"{tag}: still missing piece {', '.join((str(i + 1) for i in range(n) if str(i + 1) not in have.get('p', {}))) or '(all)'}")
    return (out, wrong)

def other_pages(kind, want, skip):
    out = []
    for p in want:
        f = PD + f'{kind}_{p}_wk_{WK}.json'
        if p not in skip and os.path.exists(f) and (time.time() - os.path.getmtime(f) < 1800):
            h = json.load(open(f))
            if h.get('n') and len(h['p']) == int(h['n']):
                out.append([kind, h['head'], ''.join((h['p'][str(i + 1)] for i in range(int(h['n']))))])
    return out

def save(txt):
    (bl, wrong), said, bad = (settle(blocks(txt)), [], [])

    def fail(why):
        bad.append(why)
        print('NOT SAVED, ' + why)
    if wrong:
        print('SEND AGAIN (its header line and only that piece):\n  ' + '\n  '.join(wrong))
    if not bl and wrong:
        sys.exit(1)
    if not bl:
        sys.exit('Nothing readable in the paste. Each result starts with ' + ', '.join(KINDS) + '.')
    for b in list(bl):
        w = re.search(' wk (\\d+)', b[1])
        if not w or int(w[1]) != WK:
            print(f'SKIPPED {b[1]!r}: it is not Week {WK}')
            bl.remove(b)
    names = priced()
    by = {}
    for n, (k, tm, pos, who) in names.items():
        by.setdefault((k, pos), []).append(n)

    def real(raw, pos):
        c = by.get((short(raw), pos), [])
        return next((n for n in c if nk(n) == nk(raw)), c[0] if len(c) == 1 and nk(c[0]).split()[0][:3] == nk(raw).split()[0][:3] else None)

    def write(f, data, label, old, new, limit):
        json.dump(data, open(C + f, 'w'), ensure_ascii=False, indent=1) if f.endswith('json') else open(C + f, 'w').write(data)
        mv = sorted(((k, old[k], v) for k, v in new.items() if k in old and abs(old[k] - v) >= limit), key=lambda x: -abs(x[2] - x[1]))
        said.append(f'{label}: saved {len(new)} -> closing/{f}' + (f". Moved since the last pull: {', '.join((f'{k} {a} to {b}' for k, a, b in mv[:15]))}" if mv else ', nothing moved much'))
    last = lambda pat: (sorted(glob.glob(C + pat), key=os.path.getmtime) or [None])[-1]
    miss = lambda got, pos: [f'{n} ({v[3]})' for n, v in names.items() if v[3] and v[2] in pos and (n not in got)]
    of = lambda k: [b for b in bl if b[0] == k]
    mine = list(bl)
    if of('CBS'):
        bl += other_pages('CBS', ('QB', 'RB', 'WR', 'TE', 'K', 'DST'), {b[1].split()[1] for b in of('CBS')})
    if of('CBS'):
        pts, dst, seen = ({}, {}, set())
        for _, h, t in of('CBS'):
            pos = h.split()[1]
            seen.add(pos)
            for r in t.split(';'):
                n, v = r.rsplit('|', 1)
                if pos == 'DST':
                    dst[FIX.get(n, n)] = float(v)
                elif real(n, pos):
                    pts[real(n, pos)] = float(v)
        lack = {'QB', 'RB', 'WR', 'TE', 'K', 'DST'} - seen
        if lack:
            said.append(f"CBS: {', '.join(sorted(seen))} are in and checked. Waiting for {', '.join(sorted(lack))} (the other CBS helper)")
        elif len(dst) < 20 or len(pts) < 60:
            fail(f'CBS: {len(pts)} players, {len(dst)} defenses')
        else:
            o = json.load(open(C + f'cbs_wk{WK}.json')) if os.path.exists(C + f'cbs_wk{WK}.json') else {'pts': {}}
            write(f'cbs_wk{WK}.json', {'source': f'cbssports.com/fantasy/football/stats/<POS>/2026/{WK}/projections/ppr/', 'pulled': NOW.isoformat(timespec='minutes'), 'week': WK, 'note': 'QBs rescored to league scoring (4 per pass TD, -1 INT); CBS itself uses 6 and -2. DST is on the CBS scale, standardized in blend.py.', 'pts': pts, 'dst': dst}, 'CBS', o['pts'], pts, 1.5)
            said.append(f"  not on CBS: {', '.join(miss(pts, ('QB', 'RB', 'WR', 'TE', 'K'))) or 'nobody, all there'}")
    if of('DS'):
        pts = {}
        for r in of('DS')[0][2].split(';'):
            n, pos, v = r.rsplit('|', 2)
            if real(n, pos):
                pts[real(n, pos)] = float(v)
        if len(pts) < 40:
            fail(f'Draft Sharks: only {len(pts)} of our players')
        else:
            o = json.load(open(C + f'ds_wk{WK}.json')) if os.path.exists(C + f'ds_wk{WK}.json') else {'pts': {}}
            write(f'ds_wk{WK}.json', {'source': f'draftsharks.com/weekly-rankings/{WK}/flex/ppr (DS Proj column)', 'pulled': NOW.isoformat(timespec='minutes'), 'week': WK, 'pts': pts}, 'Draft Sharks', o['pts'], pts, 1.5)
            said.append(f"  not on Draft Sharks: {', '.join(miss(pts, ('RB', 'WR', 'TE'))) or 'nobody, all there'}")
    if of('POLYMARKET'):
        new = {}
        for r in of('POLYMARKET')[0][2].split(';'):
            w = r.split()
            if len(w) == 3 and w[0] in GAMES and (25 < float(w[1]) + float(w[2]) < 70):
                new[w[0]] = (float(w[1]), float(w[2]))
            else:
                print(f'Polymarket: no usable line in {r!r}')
        if new:
            f = last(f'polymarket_wk{WK}_*.txt')
            o = {l.split()[0]: sum(map(float, l.split()[1:])) for l in open(f)} if f else {}
            write(f'polymarket_wk{WK}_{STAMP}.txt', ''.join((f'{k} {a:.2f} {b:.2f}\n' for k, (a, b) in new.items())), 'Polymarket totals', o, {k: round(a + b, 1) for k, (a, b) in new.items()}, 1)
    if of('BOOKS'):
        g, cnt = ({}, {})
        for _, h, t in of('BOOKS'):
            for r in t.split(';'):
                k, v, *nb = r.split()
                if k in GAMES and v != 'NaN':
                    g.setdefault(k, {})[h.split()[1]] = float(v)
                    cnt[k] = int(nb[0]) if nb else 0
                elif k not in GAMES:
                    print(f'BettingPros game lines: {k} is not on the Week {WK} schedule, left out')
        new = {k: [v['spread'], v['total']] for k, v in g.items() if len(v) == 2}
        if new:
            f = last(f'books_wk{WK}_*.json')
            o = {k: v[1] for k, v in json.load(open(f))['games'].items()} if f else {}
            write(f'books_wk{WK}_{STAMP}.json', {'src': f'average of every sportsbook on BettingPros {NOW:%a %-m/%-d %-I:%M %p}', 'books': of('BOOKS')[0][1].split(' from ')[-1], 'n': cnt, 'games': new}, 'Every-book totals', o, {k: v[1] for k, v in new.items()}, 1)
        else:
            fail('BettingPros game lines: need both the spread page and the total page')
    if of('PROPS'):
        pos = lambda b: b[1].split()[1]
        if pos(of('PROPS')[0]) != 'wk':
            bl += other_pages('PROPS', ('QB', 'RB', 'WR', 'TE'), {pos(b) for b in of('PROPS')})
        P = of('PROPS')
        lack = {'QB', 'RB', 'WR', 'TE'} - {pos(b) for b in P} if pos(P[0]) != 'wk' else set()
        rows, yd = ([], set())
        for r in filter(None, ';'.join((b[2] for b in P)).split(';')):
            if r.count('|') != 2:
                continue
            n, tm, m = r.split('|')
            for x in m.split(','):
                if len(x.split(' ')) != 3:
                    continue
                mk, ln, pr = x.split(' ')
                rows.append(f'{n}|{tm}|{mk}|{ln}|{pr}')
                if mk[-1] == 'Y':
                    yd.add((short(n), FIX.get(tm, tm)))
        print('BettingPros said:', *(b[1] for b in P))
        pg = next((m for m in (re.search('read (\\d+) of (\\d+) pages', b[1]) for b in P) if m and int(m[1]) < 0.8 * int(m[2])), None)
        if pg:
            fail(f'BettingPros player props: only {pg[1]} of {pg[2]} pages were read')
        elif lack:
            said.append(f"BettingPros props: {', '.join(sorted((pos(b) for b in P)))} are in and checked. Waiting for {', '.join(sorted(lack))} (the other props helpers)")
        elif len(yd) < 10:
            fail(f'BettingPros player props: yardage lines for only {len(yd)} of our players, so the books have not posted them yet')
        else:
            open(C + f'bp_props_wk{WK}_{STAMP}.txt', 'w').write(';'.join(rows) + ';\n')
            no = [f'{n} ({v[3]})' for n, v in names.items() if v[3] and v[2] != 'K' and ((v[0], v[1]) not in yd)]
            said.append(f"BettingPros props: saved {len(rows)} lines on {len(yd)} players -> closing/bp_props_wk{WK}_{STAMP}.txt\n  no yardage line: {', '.join(no)}")
    at = NOW.isoformat(timespec='minutes')
    if of('FP'):
        rows = {}
        for x in filter(None, of('FP')[0][2].split(';')):
            n, tm, pos, pp, ud = x.split('|')
            rows[f'{short(n)}|{FIX.get(tm, tm)}'] = {k: float(v.split()[0]) for k, v in (('pp', pp), ('ud', ud)) if v}
        if len(rows) < 5:
            fail(f'fantasy points: only {len(rows)} of our players have a line at PrizePicks or Underdog')
        else:
            json.dump({'pulled': at, 'src': 'PrizePicks and Underdog fantasy points, read on bettingpros.com', 'rows': rows}, open(C + f'fp_wk{WK}.json', 'w'), indent=0)
            said.append(f"Fantasy points: PrizePicks on {sum(('pp' in v for v in rows.values()))} and Underdog on {sum(('ud' in v for v in rows.values()))} of our players -> closing/fp_wk{WK}.json")
    for _, h, t in of('OG'):
        gs, ps = t.split('!!')
        G, P = ({}, {})
        for x in gs.split(';'):
            slug, *L = x.split('~')
            raw = [q.split('-')[0].upper() for q in slug.split('-at-')]
            alt = lambda q: {'NY': ('NYG', 'NYJ'), 'LA': ('LAR', 'LAC')}.get(q, (FIX.get(q, q),))
            a, b = next(((x, y) for x in alt(raw[0]) for y in alt(raw[1]) if f'{x}@{y}' in GAMES), (raw[0], raw[1]))
            if f'{a}@{b}' not in GAMES:
                print(f'OG: {a}@{b} is not on the Week {WK} schedule, left out')
                continue
            mar = tot = None
            for l in L:
                m = re.fullmatch('([A-Z]+) .*? ([+-][\\d.]+) (0\\.\\d+)', l)
                if m:
                    v = -float(m[2]) + (float(m[3]) - 0.5) / 0.0295
                    mar = v if FIX.get(m[1], m[1]) in (a, FIX.get(raw[0], raw[0])) else -v
                m = re.fullmatch('Over ([\\d.]+) (0\\.\\d+)', l)
                if m:
                    tot = float(m[1]) + (float(m[2]) - 0.5) / 0.04
            if mar is not None and tot is not None:
                G[f'{a}@{b}'] = [round((tot + mar) / 2, 2), round((tot - mar) / 2, 2)]
        for x in filter(None, ps.split(';')):
            n, L = x.split('|')
            q = next((w for w in names if nk(w) == nk(n)), None)
            if q:
                P[q] = {k: [float(a), float(b)] for k, a, b in (y.split(' ') for y in L.split(','))}
        json.dump({'pulled': at, 'games': G, 'players': P}, open(C + f'og_wk{WK}_{h.split()[1]}.json', 'w'), indent=0)
        said.append(f'OG: {len(G)} games and {len(P)} of our players -> closing/og_wk{WK}_{h.split()[1]}.json')
    if of('PUBLIC'):
        f = C + f'public_wk{WK}.json'
        o = json.load(open(f)) if os.path.exists(f) and time.time() - os.path.getmtime(f) < 3600 else {'src': {}}
        for _, h, t in of('PUBLIC'):
            o['src'][h.split()[1]] = {x.split()[0]: [float(v) if v not in ('NaN', 'undefined') else None for v in x.split()[1:]] for x in filter(None, t.split(';')) if x.split()[0] in GAMES}
        o['pulled'] = at
        json.dump(o, open(f, 'w'), indent=0)
        said.append('Public splits: ' + ', '.join((f'{k} {len(v)} games' for k, v in o['src'].items())) + f' -> closing/public_wk{WK}.json')
    if of('WEATHER'):
        W = {}
        for x in filter(None, of('WEATHER')[0][2].split(';')):
            g, w = x.split('|')
            m = re.search('Wind [A-Z]* ?(\\d+)', w)
            if g in GAMES:
                W[g] = {'sky': 'indoors' if 'Indoors' in w or g.split('@')[1] in ROOF else w.split(' Wind')[0].strip().lower(), 'wind': 0 if 'Indoors' in w or g.split('@')[1] in ROOF else int(m[1]) if m else 0}
        json.dump({'pulled': at, 'games': W}, open(C + f'weather_wk{WK}.json', 'w'), indent=0)
        rough = [f"{g} {w['sky']}, wind {w['wind']}" for g, w in W.items() if w['wind'] >= 15 or re.search('rain|snow|storm|sleet', w['sky'])]
        said.append(f'Weather for {len(W)} games -> closing/weather_wk{WK}.json' + (': ' + '; '.join(rough) if rough else ', nothing that matters'))
    print('\n'.join(said))
    os.makedirs('/tmp/swarm', exist_ok=True)
    job = next((a.split('=')[1] for a in sys.argv if a.startswith('--job=')), None)
    if job and wrong:
        print('NOT DONE YET: send the pieces named above again.')
    elif job and bad:
        import swarm
        print('NOT DONE. Run the SCRIPT once more in the same tab and save again. If that fails too, close your tab and do this database write: ' + swarm.tell(job, 'not saved: ' + bad[0], False))
    elif job:
        import swarm
        text = {'CBS': lambda: f"{sum((len(b[2].split(';')) for b in of('CBS') if b[1] in {x[1] for x in mine}))} players", 'DS': lambda: f"{len(of('DS')[0][2].split(';'))} players", 'POLYMARKET': lambda: f"{len(of('POLYMARKET')[0][2].split(';'))} games", 'BOOKS': lambda: f"{len(of('BOOKS')[0][2].split(';'))} games at {of('BOOKS')[0][1].count(',') + 1} books", 'PROPS': lambda: f"{len(of('PROPS')[0][2].split(';'))} players", 'FP': lambda: f"{len(of('FP')[0][2].split(';'))} players", 'OG': lambda: f"{len(of('OG')[0][2].split('!!')[0].split(';'))} games, {len(list(filter(None, of('OG')[0][2].split('!!')[1].split(';'))))} players", 'PUBLIC': lambda: f"{max((len(b[2].split(';')) for b in of('PUBLIC')))} games"}[mine[0][0]]()
        print('SAVED. Now close your tab and do this database write: ' + swarm.tell(job, text))
        open('/tmp/pull/tmp/log.txt', 'a').write(f'{time.time():.0f} {job}\n')
    gone = [k for k in KINDS if not of(k)]
    if gone and (not job):
        print('NOT IN THIS PASTE:', ', '.join(gone), '(the last saved pull stays in use)')
if __name__ == '__main__':
    save(sys.stdin.read()) if '--save' in sys.argv else None
