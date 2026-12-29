import sys,json;sys.path.insert(0,'funny-money')
import live
live.RUN=200;r=live.main();M=r[5]['m'];print('@@ TEN bytes',len(json.dumps(r[5])))
for m in M:
    if m['st']=='in':print('@@ L',json.dumps(m)[:1500])
