"""Recomputes headline numbers straight from the raw files with plain loops, without analyse.py."""
import json,glob,math,os,statistics as st;IN=os.environ.get('ED_IN','/tmp/ed/out')
from scipy.stats import t
R=[json.load(open(f)) for f in glob.glob(IN+'/removed_*.json')];P=[json.load(open(f)) for f in glob.glob(IN+'/repaired_*.json')]
def acc(D,src,arch,tech,lvl,tgt,key='macro_f1_at_0.5'):
    o={}
    for d in D:
        for r in d['accuracy']:
            if (r['source'],r['architecture'],r['technique'],r['level'],r['target'])==(src,arch,tech,lvl,tgt) and r['family']!='logistic_regression':o.setdefault(d['split'],[]).append(r[key])
    return {s:sum(v)/len(v) for s,v in o.items()}
def ev(D,src,fam,arch,tech,lvl,pool,thr='fixed_0.5'):
    o={}
    for d in D:
        for r in d['evasion']:
            if (r['source'],r['family'],r['architecture'],r['technique'],r['level'],r['pool'],r['threshold'],r['direction'])==(src,fam,arch,tech,lvl,pool,thr,'all_union'):o.setdefault(d['split'],[]).append(r['evasion_rate'])
    return {s:sum(v)/len(v) for s,v in o.items()}
def show(n,v):
    m=st.mean(v);se=st.stdev(v)*math.sqrt(1/20+1/9);print(f'{n}: mean {m:+.4f} [{min(v):+.3f},{max(v):+.3f}] up {sum(x>0 for x in v)} n {len(v)} p {2*t.sf(abs(m/se),19):.3g}')
def gap(D,src,arch,tech,lvl,tgt,base):
    a,b,c,d=acc(D,src,arch,tech,lvl,src),acc(D,src,arch,tech,lvl,tgt),acc(D,src,arch,base,None,src),acc(D,src,arch,base,None,tgt);return [(a[s]-b[s])-(c[s]-d[s]) for s in range(20)]
for n,D in(('removed',R),('repaired',P)):
    for l in(.4,.6,.8):show(f'{n} tree {l} NF-BoT->NF-ToN',gap(D,'NF-BoT-IoT','default','ccp',l,'NF-ToN-IoT','fp32'))
    show(f'{n} tree .8 NF-ToN->CIC',gap(D,'NF-ToN-IoT','default','ccp',.8,'NF-CIC2018','fp32'));show(f'{n} MLP p+i .2 NF-BoT->NF-ToN',gap(D,'NF-BoT-IoT','128,64,32','prune_then_int8',.2,'NF-ToN-IoT','fp32_tflite'))
for a in('128,64,32','32,16'):
    x=acc(R,'Bot-IoT',a,'ptq_int8',None,'Bot-IoT');y=acc(R,'Bot-IoT',a,'fp32_tflite',None,'Bot-IoT');print(a,'int8 own F1',st.mean(x.values()),'uncompressed',st.mean(y.values()),'splits at ~0.5',sorted(s for s in x if x[s]<.51))
for l in(None,.4,.6,.8):
    for p in('Bot-IoT','IoT-23','TON_IoT'):
        x=ev(R,'Bot-IoT','decision_tree','default','ccp' if l else 'fp32',l,p);print('tree',l,p,'%.3f'%st.mean(x.values()),'>95%:',sum(v>.95 for v in x.values()),'split 11: %.3f'%x[11])
for a in('128,64,32','32,16'):
    for te,l in[('ptq_int8',None)]+[('prune_then_int8',q) for q in(.2,.4,.6,.8)]:
        x=acc(R,'Bot-IoT',a,te,l,'Bot-IoT');print(a,te,l,'own F1 %.3f'%st.mean(x.values()),'broken',sum(v<.55 for v in x.values()),'IoT-23 %.3f'%st.mean(acc(R,'Bot-IoT',a,te,l,'IoT-23').values()),'ROC %.3f'%st.mean(acc(R,'Bot-IoT',a,te,l,'IoT-23','roc_auc').values()))
    print(a,'uncompressed IoT-23 ROC %.3f'%st.mean(acc(R,'Bot-IoT',a,'fp32_tflite',None,'IoT-23','roc_auc').values()),'pruned own F1',[(l,round(st.mean(acc(R,'Bot-IoT',a,'prune',l,'Bot-IoT').values()),3)) for l in(.2,.4,.6,.8)])
