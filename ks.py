import subprocess,json,time,os
t=time.time();print(subprocess.run(['python3','esform.py'],capture_output=True,text=True));print('secs',time.time()-t)
j=json.load(open('esform.json'));print('SIZE',os.path.getsize('esform.json'),os.path.getsize('eshist.json'))
print({k:len(v) for k,v in j['t'].items()});print({k:(len(v) if hasattr(v,'__len__') else v) for k,v in j['rk'].items()})
for k in j['t']:print(k,[(n,r[:3]) for n,r in sorted((j['t'].get(k) or {}).items(),key=lambda x:x[1][0] or 9999)[:12]],sum(1 for r in j['t'].get(k,{}).values() if r[0]),len(j['t'].get(k,{})))
print('@@'+json.dumps(j,ensure_ascii=False,separators=(',',':')))
