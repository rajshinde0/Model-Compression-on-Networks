"""Rerun on ORIGINAL data against the recorded results."""
import json,glob,numpy as np
D='/tmp/r2/clean/DOCUMENTATION/';S=D+'Security/scripts/'
J=lambda p:json.load(open(p))
# accuracy
rec={(r['variant_id'],r['kind'],r['target']):r for r in J(D+'Phase 3/scripts/results_phase3_records.json')['records']}
new=[r for f in glob.glob('/tmp/r2/out/asis_*.json') for r in J(f)['records']]
from collections import defaultdict
g=defaultdict(list);miss=0
for r in new:
    o=rec.get((r['variant_id'],r['kind'],r['target']))
    if o is None:miss+=1;continue
    g[(r['family'],r['architecture'],r['technique'])].append((abs(r['macro_f1_at_0.5']-o['macro_f1_at_0.5']),abs(r['roc_auc']-o['roc_auc'])))
print('accuracy records rerun',len(new),'recorded',len(rec),'unmatched',miss)
for k,v in sorted(g.items()):v=np.array(v);print(' ',k,len(v),'exact',int((v[:,0]==0).sum()),'mean|dF1|',v[:,0].mean().round(4),'max|dF1|',v[:,0].max().round(4))
p1={(r['base_model_id'],r['target']):r for r in J(D+'Phase 1/scripts/results_phase1_matrix.json')}
n1=[r for f in glob.glob('/tmp/r2/out/asis_*.json') for r in J(f)['phase1']];d=defaultdict(list)
for r in n1:
    o=p1[(r['base_model_id'],r['target'])];d[r['family'],r['architecture']].append(abs(r['macro_f1_at_0.5']-o['macro_f1_at_0.5']))
print('phase 1 matrix',len(n1),'of',len(p1),{k:(len(v),'exact',sum(x==0 for x in v),'max',round(max(v),4)) for k,v in d.items()})
# security
k=lambda r:(r['variant_id'],r['pool'],r['kind'],r['threshold'],r.get('direction'),r.get('eps'))
for w,fs in(('evasion',['results_evasion_records.json']),('margin',['results_margin_records.part1.json','results_margin_records.part2.json'])):
    try:n=J(f'/tmp/r2/sec/ws_{w}_0.json')['records']
    except FileNotFoundError:continue
    o={k(r):r for f in fs for r in J(S+f)['records']}
    print(w,'records',len(n),'recorded',len(o),'keys equal',set(map(k,n))==set(o))
    for lab,sel in(('no-feedback',lambda r:r.get('direction')!='search'),('16-query',lambda r:r.get('direction')=='search')):
        d=[]
        for r in n:
            q=o.get(k(r))
            if q is None or not sel(r):continue
            f='evasion_rate' if w=='evasion' else 'frac_unreachable'
            if r.get(f) is None or q.get(f) is None:assert r.get(f)==q.get(f);continue
            d.append(abs(r[f]-q[f]))
        d=np.array(d)
        if len(d):print('  ',lab,len(d),'exact',int((d==0).sum()),'max diff',d.max())
