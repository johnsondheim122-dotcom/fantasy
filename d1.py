import json
j=json.load(open('form.json'));print('@@ FORM size',len(json.dumps(j)));L=[(k,v) for k,v in j['m'].items() if 'a' in v and 'h' in v]
for k,v in L[:2]:print('@@ F',k,json.dumps(v))
print('@@ h2h',sum('b' in v for v in j['m'].values()),'both',len(L),'all',len(j['m']))
