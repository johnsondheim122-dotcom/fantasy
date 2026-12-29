import urllib.request as u,base64
for k,p in {'MIA':'nba/500/mia','DAL':'nba/500/dal','CHI':'nba/500/chi','ATL':'nba/500/atl','HOU':'nba/500/hou','LAL':'nba/500/lal','CLEM':'ncaa/500/228','OKST':'ncaa/500/197','UVA':'ncaa/500/258','ORE':'ncaa/500/2483','UH':'ncaa/500/248'}.items():
    b=u.urlopen(u.Request(f'https://a.espncdn.com/combiner/i?img=/i/teamlogos/{p}.png&w=96&h=96',headers={'User-Agent':'Mozilla/5.0'}),timeout=25).read();print('@@LG',k,base64.b64encode(b).decode())
