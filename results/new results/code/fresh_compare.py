"""fresh_compare.py RESDIR: pruning levels that start fresh, beside the paper's chained procedure. Duration removed, 20 splits. Rules in PLAN_ADDENDUM_PRUNING.md."""
import json,glob,sys,statistics as st
from collections import Counter
O=sys.argv[1];sys.argv=['x','/tmp/ed/scratch_res'];import analyse as an
an.OUT=O;C={};CE={};F={};FE={}
for f in glob.glob('/tmp/ed/out_final/removed_*_*-*_*.json'):
    x=json.load(open(f))
    if x['part']=='sk':continue
    for r in x['accuracy']:C[x['source'],r['architecture'],r['technique'],r['level'],r['target'],x['split']]=r['macro_f1_at_0.5']
    for r in x['evasion']:
        if r['direction']=='all_union' and r['threshold']=='fixed_0.5':CE[x['source'],r['architecture'],r['technique'],r['level'],r['pool'],x['split']]=r['evasion_rate']
for f in glob.glob('/tmp/ed/out_fresh/*.json'):
    x=json.load(open(f))
    for r in x['accuracy']:F[x['source'],r['architecture'],r['technique'],r['level'],r['target'],x['split']]=r['macro_f1_at_0.5']
    for r in x['evasion']:FE[x['source'],r['architecture'],r['technique'],r['level'],r['pool'],x['split']]=r['evasion_rate']
bad=[k for k in F if k[2]=='fp32_tflite' and F[k]!=C[k]];print('uncompressed scores that differ from the main run:',len(bad),'of',sum(k[2]=='fp32_tflite' for k in F))
rows=[];SR=('Bot-IoT','NF-BoT-IoT','NF-ToN-IoT');NT=('128,64,32','32,16')
def T(D,k,p):
    S=[s for s in range(20) if k+(s,) in D and p+(s,) in D and D[k+(s,)] is not None and D[p+(s,)] is not None];return S,an.test([D[k+(s,)]-D[p+(s,)] for s in S])
for src in SR:
    for net in NT:
        for t,l in[('retrain_only',0),('retrain_then_int8',0)]+[(t,l) for t in('prune','prune_then_int8') for l in(.2,.4,.6,.8)]:
            z=dict(source=src,network=net,method=t,level=l);par=lambda tg:(src,net,'fp32_tflite',None,tg)
            for tg in[src]+an.DIR[src]:
                k=(src,net,t,l,tg);S,a=T(F,k,par(tg));r=dict(z,measure='macro-F1',tested_on=tg,kind='own' if tg==src else 'unseen',splits=len(S),uncompressed=st.fmean(F[par(tg)+(s,)] for s in S),fresh=st.fmean(F[k+(s,)] for s in S),fresh_lowest=min(F[k+(s,)] for s in S),fresh_change=a['mean'],fresh_p=a['p'])
                if k+(0,) in C:S,b=T(C,k,par(tg));r.update(chained=st.fmean(C[k+(s,)] for s in S),chained_lowest=min(C[k+(s,)] for s in S),chained_change=b['mean'],chained_p=b['p'],chained_minus_fresh=st.fmean(C[k+(s,)]-F[k+(s,)] for s in S),chained_minus_fresh_p=an.test([C[k+(s,)]-F[k+(s,)] for s in S])['p'])
                rows.append(r)
                if tg!=src:
                    g=lambda D:[(D[(src,net,t,l,src,s)]-D[(src,net,t,l,tg,s)])-(F[par(src)+(s,)]-F[par(tg)+(s,)]) for s in range(20)];a=an.test(g(F));r=dict(z,measure='accuracy gap',tested_on=tg,kind='gap',splits=20,fresh_change=a['mean'],fresh_p=a['p'])
                    if k+(0,) in C:b=an.test(g(C));r.update(chained_change=b['mean'],chained_p=b['p'])
                    rows.append(r)
                if k+(0,) in FE:
                    S,a=T(FE,k,par(tg));r=dict(z,measure='evadable',tested_on=tg,kind='own' if tg==src else 'unseen',splits=len(S),uncompressed=st.fmean(FE[par(tg)+(s,)] for s in S),fresh=st.fmean(FE[k+(s,)] for s in S),fresh_change=a['mean'],fresh_p=a['p'])
                    if k+(0,) in CE:S,b=T(CE,k,par(tg));r.update(chained=st.fmean(CE[k+(s,)] for s in S),chained_change=b['mean'],chained_p=b['p'])
                    rows.append(r)
groups=sorted({(r['measure'],r['kind']) for r in rows})
for g in groups:
    R=[r for r in rows if (r['measure'],r['kind'])==g]
    for v in('fresh','chained','chained_minus_fresh'):
        q=[dict(p=r[v+'_p'],r=r) for r in R if r.get(v+'_p') is not None];an.bh(q) if q else None
        for x in q:x['r'][v+'_established']=x['established']
an.write('removed_pruning_fresh_start',rows)
for g in groups:
    R=[r for r in rows if (r['measure'],r['kind'])==g and 'chained_change' in r];e=lambda r,v:0 if not r[v+'_established'] else 1 if r[v+'_change']>0 else -1
    print('\n##',*g,'comparisons',len(R),'(chained, fresh) outcomes',dict(Counter((e(r,'chained'),e(r,'fresh')) for r in R)),'| chained and fresh differ, established',sum(r.get('chained_minus_fresh_established',0) for r in R))
    for r in [r for r in rows if (r['measure'],r['kind'])==g]:print('  %-10s %-9s %-17s %.1f on %-10s'%(r['source'],r['network'],r['method'],r['level'],r['tested_on']),'before %s'%('%.3f'%r['uncompressed'] if 'uncompressed' in r else ''),'| chained',*(['%.3f'%r['chained'] if 'chained' in r else '','%+.4f'%r['chained_change'],'EST' if r['chained_established'] else ''] if 'chained_change' in r else ['-']),'| fresh','%.3f'%r['fresh'] if 'fresh' in r else '','%+.4f'%r['fresh_change'],'EST' if r['fresh_established'] else '')
