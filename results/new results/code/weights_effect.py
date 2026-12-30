"""weights_effect.py RESDIR: fresh pruned networks against the same network retrained for the same 15 epochs without pruning (level 0)."""
import json,glob,sys,statistics as st
O=sys.argv[1];sys.argv=['x','/tmp/ed/scratch_res'];import analyse as an
an.OUT=O;F={};FE={}
for f in glob.glob('/tmp/ed/out_fresh/*.json'):
    x=json.load(open(f))
    for r in x['accuracy']:F[x['source'],r['architecture'],r['technique'],r['level'],r['target'],x['split']]=r['macro_f1_at_0.5']
    for r in x['evasion']:FE[x['source'],r['architecture'],r['technique'],r['level'],r['pool'],x['split']]=r['evasion_rate']
rows=[]
for src in('Bot-IoT','NF-BoT-IoT','NF-ToN-IoT'):
    for net in('128,64,32','32,16'):
        for t,c in(('prune','retrain_only'),('prune_then_int8','retrain_then_int8')):
            for l in(.2,.4,.6,.8):
                z=dict(source=src,network=net,method=t,level=l)
                for tg in[src]+an.DIR[src]:
                    k=(src,net,t,l,tg);p=(src,net,c,0,tg)
                    for D,m in((F,'macro-F1'),(FE,'evadable')):
                        S=[s for s in range(20) if D.get(k+(s,)) is not None and D.get(p+(s,)) is not None]
                        if not S:continue
                        a=an.test([D[k+(s,)]-D[p+(s,)] for s in S]);rows.append(dict(z,measure=m,kind='own' if tg==src else 'unseen',tested_on=tg,splits=len(S),retrained_not_pruned=st.fmean(D[p+(s,)] for s in S),pruned=st.fmean(D[k+(s,)] for s in S),change=a['mean'],p=a['p']))
                    if tg!=src:
                        g=[(F[(src,net,t,l,src,s)]-F[k+(s,)])-(F[(src,net,c,0,src,s)]-F[p+(s,)]) for s in range(20)];a=an.test(g);rows.append(dict(z,measure='accuracy gap',kind='gap',tested_on=tg,splits=20,change=a['mean'],p=a['p']))
for g in sorted({(r['measure'],r['kind']) for r in rows}):
    R=[r for r in rows if (r['measure'],r['kind'])==g];an.bh(R)
    E=[r for r in R if r['established']]
    print('\n##',*g,len(R),'established',len(E),'largest |change|',max(abs(r['change']) for r in R))
    for r in E:print('  ',r['source'],r['network'],r['method'],r['level'],r['tested_on'],'%+.4f'%r['change'])
an.write('removed_pruning_against_retraining_only',rows)
