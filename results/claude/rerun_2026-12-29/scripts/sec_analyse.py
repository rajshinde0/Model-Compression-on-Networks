"""Recorded security results against the two repairs, using the project's own aggregation functions."""
import json,glob,sys,csv,statistics as st
from collections import defaultdict
S='/tmp/r2/clean/DOCUMENTATION/Security/scripts/';sys.path.insert(0,S)
import margin_analyse as ma, evasion_analyse as ea
L=lambda ps:[r for p in ps for r in json.load(open(p))['records']]
recM=L([S+'results_margin_records.part1.json',S+'results_margin_records.part2.json']);recE=L([S+'results_evasion_records.json'])
def runM(R):
    rows=[r for r in ma.build_percell(R)]
    c=ma.paired_reach_cells(ma.pair_reach(rows));return rows,c,ma.gap_reach(c)
def runE(R):
    s=ea.build_seed_rows(R);p=ea.paired_cells(ea.pair(s));return s,ea.aggregate(s),p,ea.gap(p)
modes={'published':(recM,recE)}
for m in('drop','mag'):
    M=L(sorted(glob.glob(f'/tmp/r2/sec/{m}_margin_*.json')));E=L(sorted(glob.glob(f'/tmp/r2/sec/{m}_evasion_*.json')))
    assert len({r['variant_id'] for r in M})==len({r['variant_id'] for r in E})==236,(m,len({r['variant_id'] for r in M}),len({r['variant_id'] for r in E}))
    modes[m]=([r for r in recM if r['source']=='Bot-IoT']+M,[r for r in recE if r['source']=='Bot-IoT']+E)
res={}
for m,(M,E) in modes.items():
    rm,cm,gm=runM(M);se,ce,pe,ge=runE(E);res[m]=dict(cm=cm,gm=gm,pe=pe,ge=ge,ce=ce)
    A=[g for g in gm if g['detectable_conservative'] and g['direction']=='all'];B=[g for g in ge if g['detectable_conservative']]
    print('\n##',m,'| established gap cells: margin(all) own-worse',sum(g['d_unreach_gap']>0 for g in A),'unseen-worse',sum(g['d_unreach_gap']<0 for g in A),'| evasion own-worse',sum(g['d_evade_gap']<0 for g in B),'unseen-worse',sum(g['d_evade_gap']>0 for g in B))
    for g in A:print('  M',g['technique'],g['level'],g['family'][:8],g['architecture'],g['source'],round(g['d_unreach_same'],4),round(g['d_unreach_cross'],4),'gap',round(g['d_unreach_gap'],4),'floor',round(g['mde_conservative_combined'],4))
    for g in B:print('  E',g['technique'],g['level'],g['family'][:8],g['architecture'],g['source'],round(g['d_evade_same'],4),round(g['d_evade_cross'],4),'gap',round(g['d_evade_gap'],4),'floor',round(g['mde_conservative_combined'],4))
    est=[c for c in pe if c['detectable_conservative']];nf=[c for c in est if c['source'].startswith('NF')]
    print('  paired evasion established',len(est),'easier',sum(c['mean_d_evade']>0 for c in est),'| NF only',len(nf),'easier',sum(c['mean_d_evade']>0 for c in nf),'of',sum(c['source'].startswith('NF') for c in pe))
    x=[c for c in cm if c['direction']=='all' and c['detectable_conservative']];xn=[c for c in x if c['source'].startswith('NF')]
    print('  paired margin(all) established',len(x),'weaker',sum(c['mean_d_unreach']<0 for c in x),'| NF only',len(xn),'weaker',sum(c['mean_d_unreach']<0 for c in xn))
    for lab,f in(('all sources',lambda c:1),('NF only',lambda c:c['source'].startswith('NF'))):
        g=defaultdict(list)
        for c in ce:
            if c['technique'].startswith('fp32') and c['threshold']=='fixed_0.5' and f(c):g[c['family'][:8]+c['architecture']].append(c['evasion_best'])
        print('  fp32 evadable',lab,{k:round(100*st.fmean(v),1) for k,v in g.items()})
    q=[r for r in se if r['evasion_best'] is not None];print('  non-monotonic',round(100*(1-st.fmean([r['monotonic_in_eps'] for r in se])),1),'%')
    print('  fp32 clean Rule 6 passes, NF:',sum(r['baseline_pass_rule6'] for r in se if r['source'].startswith('NF') and r['technique'].startswith('fp32')),'of',sum(1 for r in se if r['source'].startswith('NF') and r['technique'].startswith('fp32')))
key=lambda c:(c['family'],c['architecture'],c['technique'],c['level'],c['source'],c.get('pool') or c.get('cross_pool'),c.get('kind','gap'),c['threshold'])
W=csv.writer(open('/tmp/r2/sec/recheck_security_cells.csv','w'))
W.writerow('measure family architecture technique level source pool kind threshold'.split()+[f'{m}_{x}' for m in modes for x in('value','floor','established')])
print('\n## NF cells established in any mode (fixed 0.5)')
for meas,kk,val,fl in(('d_evade','pe','mean_d_evade','mde_conservative'),('d_evade_gap','ge','d_evade_gap','mde_conservative_combined'),('d_unreach','cm','mean_d_unreach','mde_conservative'),('d_unreach_gap','gm','d_unreach_gap','mde_conservative_combined')):
    T={m:{key(c):c for c in res[m][kk] if c['source'].startswith('NF') and c.get('direction','all')=='all'} for m in modes}
    for k in sorted(set().union(*T.values()),key=str):
        row=[]
        for m in modes:
            c=T[m].get(k);row+=['','',''] if c is None else [round(c[val],4),None if c[fl] is None else round(c[fl],4),c['detectable_conservative']]
        W.writerow([meas,*k,*row])
        if k[-1]=='fixed_0.5' and (row[2] or row[5] or row[8]):print(meas,k[0][:8],k[1:7],[f"{row[i]}{'*' if row[i+2] else ''} ({row[i+1]})" for i in(0,3,6)])
