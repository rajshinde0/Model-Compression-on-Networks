import sys,json,statistics as st
sys.argv=['x','/tmp/ed/res']
import analyse as an
from collections import defaultdict,Counter
FX='/tmp/r2/fx/orig/DOCUMENTATION/'
# 1. new code vs recorded networks at split 11 model seed 0 (Bot-IoT)
P={};E={}
for r in json.load(open(FX+'Phase 3/scripts/results_phase3_records.json'))['records']:
    if r['source']=='Bot-IoT' and r['family']=='keras_mlp' and r['seed']==0:P[r['architecture'],r['technique'],r['level'],r['target']]=(r['macro_f1_at_0.5'],r['roc_auc'])
for r in json.load(open(FX+'Security/scripts/results_evasion_records.json'))['records']:
    if r['source']=='Bot-IoT' and r['family']=='keras_mlp' and r['seed']==0 and r['direction']=='all_union' and r['threshold']=='fixed_0.5':E[r['architecture'],r['technique'],r['level'],r['pool']]=r['evasion_rate']
for p in('32-16','128-64-32'):
    d=json.load(open(f'out/original_Bot-IoT_{p}_11.json'));a=[];e=[]
    for r in d['accuracy']:
        k=(r['architecture'],r['technique'],r['level'],r['target'])
        if k in P:a.append((abs(r['macro_f1_at_0.5']-P[k][0]),abs(r['roc_auc']-P[k][1]),k,r['macro_f1_at_0.5'],P[k][0]))
    for r in d['evasion']:
        k=(r['architecture'],r['technique'],r['level'],r['pool'])
        if r['direction']=='all_union' and r['threshold']=='fixed_0.5' and k in E:e.append((abs(r['evasion_rate']-E[k]),k,r['evasion_rate'],E[k]))
    print(p,'accuracy records',len(a),'F1 within .02:',sum(x[0]<.02 for x in a),'max',max(a)[0],max(a)[2:],'| evasion',len(e),'within .05:',sum(x[0]<.05 for x in e),'worst',sorted(e)[-3:])
# 2. queries
for m,z in an.S.items():
    q=z['query'];print('\n',m,'cells',len(q),'top',[(r['family'],r['technique'],r['source'],r['pool'],round(r['without'],3),round(r['with_queries'],3)) for r in sorted(q,key=lambda r:-r['gain'])[:4]])
    for nm,f in(('all',lambda r:1),('NF only',lambda r:r['source']!='Bot-IoT'),('Bot',lambda r:r['source']=='Bot-IoT')):
        x=[r for r in q if f(r)];print('  ',nm,len(x),'without %.3f with %.3f gain %.3f'%tuple(st.fmean(r[k] for r in x) for k in('without','with_queries','gain')))
    fp=defaultdict(list)
    for r in q:
        if r['technique'] in an.FP:fp[r['family'],r['architecture']].append(r)
    for k,x in fp.items():print('   uncompressed',k,len(x),'without %.3f with %.3f'%tuple(st.fmean(r[c] for r in x) for c in('without','with_queries')))
    # 3. narrowed cells: why
    w=Counter()
    for r in z['acc']:
        if r['established'] and r['mean']<0:w[(r['source'],'own loss' if -r['own_change']>r['unseen_change'] else 'unseen gain')]+=1
    print('  narrowed because',dict(w))
    # 4. gate lost/gained by pruning, one count per split
    g=defaultdict(dict)
    for x in an.RUN[m]:
        for r in x['accuracy']:
            if r['kind']=='cross' and r['family']=='keras_mlp':g[r['architecture'],r['target'],x['split']][r['technique'],r['level']]=r['pass_rule6']
    for t in('prune','prune_then_int8','ptq_int8','qat_int8'):
        L=G=N=0
        for c in g.values():
            for k,v in c.items():
                if k[0]==t:N+=1;b=c['fp32_tflite',None];L+=b and not v;G+=v and not b
        print('  gate',t,'n',N,'lost',L,'gained',G)
    # paper's own version of gate counts
r=json.load(open(FX+'Phase 3/scripts/results_phase3_records.json'))['records'];g=defaultdict(dict)
for x in r:
    if x['kind']=='cross' and x['family']=='keras_mlp':g[x['architecture'],x['source'],x['target'],x['seed']][x['technique'],x['level']]=x['pass_rule6']
for t in('prune','prune_then_int8','ptq_int8','qat_int8'):
    L=G=N=0
    for c in g.values():
        for k,v in c.items():
            if k[0]==t:N+=1;b=c['fp32_tflite',None];L+=b and not v;G+=v and not b
    print('PAPER gate',t,N,'lost',L,'gained',G)
# 5. int8 with benign calibration flows
X=json.load(open('ptq_benign_calibration.json'));fpA={};fpE={};pq={};pe={}
for x in an.RUN['removed']:
    if x['source']=='Bot-IoT' and x['part']!='sk':
        for r in x['accuracy']:
            if r['technique'] in('fp32_tflite','ptq_int8'):(fpA if r['technique']=='fp32_tflite' else pq)[r['architecture'],r['target'],x['split']]=(r['macro_f1_at_0.5'],r['roc_auc'])
        for r in x['evasion']:
            if r['technique'] in('fp32_tflite','ptq_int8') and r['direction']=='all_union' and r['threshold']=='fixed_0.5':(fpE if r['technique']=='fp32_tflite' else pe)[r['architecture'],r['pool'],x['split']]=r['evasion_rate']
D=defaultdict(dict)
for d in X:
    for r in d['accuracy']:D['F1',d['architecture'],r['target']][d['split']]=(fpA[d['architecture'],r['target'],d['split']][0],pq[d['architecture'],r['target'],d['split']][0],r['macro_f1_at_0.5'])
    for r in d['evasion']:
        if r['direction']=='all_union' and r['threshold']=='fixed_0.5':k=(d['architecture'],r['pool'],d['split']);D['evade',d['architecture'],r['pool']][d['split']]=(fpE[k],pe[k],r['evasion_rate'])
rows=[]
for k,v in D.items():
    u,p,f=zip(*[v[s] for s in sorted(v)]);t=an.test([c-a for a,c in zip(u,f)]);rows.append(dict(measure=k[0],network=k[1],tested_on=k[2],uncompressed=st.fmean(u),int8_paper_recipe=st.fmean(p),int8_with_benign_flows=st.fmean(f),**{'change_'+a:b for a,b in t.items()},splits_f1_below_055_paper_recipe=sum(x<.55 for x in p) if k[0]=='F1' and k[2]=='Bot-IoT' else None,splits_f1_below_055_with_benign=sum(x<.55 for x in f) if k[0]=='F1' and k[2]=='Bot-IoT' else None))
    print(k,'fp %.3f paper-int8 %.3f fixed %.3f | change %+.3f [%.3f,%.3f] p %.3g'%(st.fmean(u),st.fmean(p),st.fmean(f),t['mean'],t['lowest'],t['highest'],t['p']))
an.write('int8_with_benign_calibration_flows',rows)
