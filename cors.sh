U='https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261229'
O='Origin: https://johnsondheim122-dotcom.github.io'
A='User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36'
f(){ echo "== $1"; shift; curl -s -o /tmp/o -D - "$@" | grep -iE "^HTTP|allow-origin|^vary|x-cache|age:|server:|via|cache-control" | tr -d '\r' | tr '\n' ' '; echo; head -c 160 /tmp/o; echo; }
f "origin, chrome ua" -H "$O" -H "$A" "$U"
f "no origin" -H "$A" "$U"
f "origin again" -H "$O" -H "$A" "$U"
f "origin + extra param" -H "$O" -H "$A" "$U&fm=1"
f "headless ua" -H "$O" -A "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/140.0.0.0 Safari/537.36" "$U&fm=2"
f "iphone + referer" -H "$O" -H "Referer: https://johnsondheim122-dotcom.github.io/" -A "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1" "$U&fm=3"
for h in site.web.api.espn.com; do f "$h" -H "$O" -H "$A" "https://$h/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261229"; done
