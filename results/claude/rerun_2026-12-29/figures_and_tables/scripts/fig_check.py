import json,statistics as st
from collections import Counter,defaultdict
W=lambda m,p:json.load(open(f'/tmp/r2/fx/{m}/DOCUMENTATION/{p}'))
T={m:{(r['family'],r['architecture'],r['technique'],r['level']):r for r in W(m,'Phase 5/scripts/results_tradeoff.json')['rows']} for m in('orig','drop','mag')}
rec={(r['family'],r['architecture'],r['technique'],r['level']):r['verdict'] for r in json.load(open('/tmp/r2/clean/DOCUMENTATION/Phase 5/scripts/results_tradeoff.json'))['rows']}
print('orig tradeoff reproduces recorded',rec=={k:r['verdict'] for k,r in T['orig'].items()},len(rec))
for k in T['orig']:
    v=[T[m][k]['verdict'] for m in T]
    if len(set(v))>1:print('VERDICT CHANGE',k,v,[T[m][k]['reason'] for m in('drop','mag')])
for m in T:print(m,Counter(r['verdict'] for r in T[m].values()))
for m in T:
    C=W(m,'Phase 3/scripts/results_phase3_summary.json')['cells'];n=len(C)
    det=[c for c in C if c['detectable_at_n']];est=[c for c in C if c['detectable_conservative']]
    print(m,'cells',n,'null',n-len(det),'detectable',len(det),'neg',sum(c['mean_d_gap']<0 for c in det),'pos',sum(c['mean_d_gap']>0 for c in det),'| established',len(est),'widened',sum(c['mean_d_gap']>0 for c in est))
    for c in sorted((c for c in det if c['mean_d_gap']>0),key=lambda c:-c['mean_d_gap']):print('   +',c['direction'],c['architecture'],c['technique'],c['level'],round(c['mean_d_gap'],4),'primary',round(c['mde_cell'],4),'cons',round(c['mde_conservative'],4),'EST' if c['detectable_conservative'] else '')
    b=max(C,key=lambda c:c['mean_d_gap']);print('   largest',b['direction'],b['architecture'],b['technique'],b['level'],round(b['mean_d_gap'],4))
    E=W(m,'Security/scripts/results_evasion_summary.json');print('   non-mono',round(100*E['frac_curves_non_monotonic'],2), [k for k in E if 'mono' in k])
    # decomposition: same dead band rule 0.005
    neg=[c for c in det if c['mean_d_gap']<0]
    A=[c for c in neg if c['mean_d_same']<-.005 and abs(c['mean_d_cross'])<=.005 or (c['mean_d_same']<-.005 and c['mean_d_cross']>.005 and False)]
