"""int8_compare.py RESDIR: the paper's int8 recipe beside the new one, Bot-IoT, same trained networks, 20 splits.
Tested against the network each int8 file was made from (uncompressed for int8 alone, the pruned one for pruning then int8)."""
import json,glob,csv,sys,statistics as st
O=sys.argv[1];sys.argv=['x','/tmp/ed/scratch_res'];import analyse as an
def load(d):
    F={};E={}
    for f in glob.glob(f'/tmp/ed/{d}/removed_Bot-IoT_*-*_*.json'):
        x=json.load(open(f))
        if x['part']=='sk':continue
        for r in x['accuracy']:F[r['architecture'],r['technique'],r['level'],r['target'],x['split']]=r['macro_f1_at_0.5']
        for r in x['evasion']:
            if r['direction']=='all_union' and r['threshold']=='fixed_0.5':E[r['architecture'],r['technique'],r['level'],r['pool'],x['split']]=r['evasion_rate']
    return F,E
(Fo,Eo),(Fn,En)=load('out'),load('out2');rows=[]
for what,o,n in(('macro-F1',Fo,Fn),('evadable',Eo,En)):
    for net in('128,64,32','32,16'):
        for t,l in[('ptq_int8',None)]+[('prune_then_int8',x) for x in(.2,.4,.6,.8)]:
            for net2 in('Bot-IoT','IoT-23','TON_IoT'):
                S=[s for s in range(20) if (net,t,l,net2,s) in n]
                if not S:continue
                parent=('fp32_tflite',None) if t=='ptq_int8' else ('prune',l);p=[n[(net,)+parent+(net2,s)] for s in S];a=[o[net,t,l,net2,s] for s in S];b=[n[net,t,l,net2,s] for s in S]
                T=an.test([y-x for x,y in zip(p,b)]);To=an.test([y-x for x,y in zip(p,a)])
                rows.append(dict(measure=what,network=net,method='int8' if t=='ptq_int8' else 'pruned then int8',level=l,tested_on=net2,splits=len(S),before_int8=st.fmean(p),old_recipe=st.fmean(a),new_recipe=st.fmean(b),new_lowest=min(b),new_highest=max(b),change_old=To['mean'],change_new=T['mean'],change_new_ci95=T['ci95'],p=T['p'],
                    broken_splits_old=sum(x<.55 for x in a) if what=='macro-F1' and net2=='Bot-IoT' else None,broken_splits_new=sum(x<.55 for x in b) if what=='macro-F1' and net2=='Bot-IoT' else None,broken_before_int8=sum(x<.55 for x in p) if what=='macro-F1' and net2=='Bot-IoT' else None))
for w in('macro-F1','evadable'):an.bh([r for r in rows if r['measure']==w])
if rows:
    an.OUT=O;an.write('int8_old_and_new_recipe_bot_iot',rows)
    for r in rows:print(r['measure'],r['network'],r['method'],r['level'],r['tested_on'],r['splits'],'before %.3f old %.3f new %.3f (%+.3f) q %.2g'%(r['before_int8'],r['old_recipe'],r['new_recipe'],r['change_new'],r['q']),'EST' if r['established'] else '','broken',r['broken_before_int8'],r['broken_splits_old'],r['broken_splits_new'])
# agreement with the earlier 5-flow test (different random draw, so equal only where no flow or the same flows changed)
X=json.load(open('/tmp/ed/ptq_benign_calibration.json'));e={(d['architecture'],d['split'],r['target']):r['macro_f1_at_0.5'] for d in X for r in d['accuracy']}
d=[abs(e[k[0],k[4],k[3]]-v) for k,v in Fn.items() if k[1]=='ptq_int8' and (k[0],k[4],k[3]) in e];print('earlier 5-flow test against the rerun: values',len(d),'equal',sum(x==0 for x in d),'mean difference %.4f largest %.4f'%(st.fmean(d),max(d)))
