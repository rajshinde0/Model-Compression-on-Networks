"""Rerun against my first run, on the repaired data."""
import json,glob,os,numpy as np
from collections import defaultdict
for m in('drop','mag'):
    a={};b={}
    for t,D in(('/tmp/lt',a),('/tmp/r2',b)):
        for f in glob.glob(f'{t}/out/{m}_*.json'):
            j=json.load(open(f))
            for r in j['records']:D[r['variant_id'],r['kind'],r['target']]=r['macro_f1_at_0.5']
            for r in j['phase1']:D[r['base_model_id'],'p1',r['target']]=r['macro_f1_at_0.5']
    g=defaultdict(list)
    for k in a:g[k[0].split('_s7-')[0].rsplit('_',1)[0]+' '+(k[0].split('__')[1] if '__' in k[0] else 'base')].append(abs(a[k]-b.get(k,9)))
    print(m,len(a),len(b),{k:(len(v),sum(x==0 for x in v),round(max(v),4)) for k,v in sorted(g.items())})
