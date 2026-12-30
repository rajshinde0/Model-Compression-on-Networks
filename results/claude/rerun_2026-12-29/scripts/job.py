"""job.py MODE SOURCE FAM[dtlr|mlp|mlp_reference] SEEDS  - drives the project's own harness/sweep/crosseval code on one workspace"""
import os,sys,json,time
mode,src,fam,seeds=sys.argv[1:5];seeds=[int(s) for s in seeds.split(',')]
os.environ.update(TF_USE_LEGACY_KERAS='1',OMP_NUM_THREADS='1',TF_NUM_INTRAOP_THREADS='1',TF_NUM_INTEROP_THREADS='1',TF_CPP_MIN_LOG_LEVEL='3')
D=f'/tmp/r2/{mode}/DOCUMENTATION/'
for p in (1,2,3):sys.path.insert(0,D+f'Phase {p}/scripts')
import phase3_crosseval as pc
h,cs=pc.h,pc.cs
assert str(h.FROZEN).startswith(D)
T={'Bot-IoT':['IoT-23','TON_IoT'],'UNSW-NB15':['NF-ToN-IoT'],'NF-BoT-IoT':['NF-ToN-IoT','NF-CIC2018','NF-UNSW'],'NF-ToN-IoT':['NF-CIC2018']}
cs.CONFIG['sources']=[src]
t0=time.time();p1=[];recs=[];acc=[]
def ev(vs):
    for v in vs:
        if v['technique']=='ptq_int8_io':continue
        tm,err=pc.load_variant_model(v);assert tm,err
        recs.append(pc.record(v,h.evaluate(tm,src,same_network=True),'same',src))
        for t in pc.DIRECTIONS.get(src,[]):recs.append(pc.record(v,h.evaluate(tm,t),'cross',t))
def save():json.dump(dict(phase1=p1,records=recs,acc=acc),open(f'/tmp/r2/out/{mode}_{src}_{fam}{'' if fam=='dtlr' else '_'+str(seeds[0])}.json','w'))
def tr(f,s,a='default',hs=(32,16)):
    tm=h.train_one(f,src,{'sample':7,'split':11,'model':s},architecture=a,hidden_sizes=hs)
    p1.append(h.evaluate(tm,src,same_network=True));p1.extend(h.evaluate(tm,t) for t in T[src])
os.makedirs('/tmp/r2/out',exist_ok=True)
if fam=='dtlr':
    for f in('decision_tree','logistic_regression'):
        cs.CONFIG[f]['seeds']=seeds
        for s in seeds:tr(f,s)
    save()
    if src in pc.DIRECTIONS:cs.sweep_dt(acc);cs.sweep_lr(acc);ev(acc)
else:
    c=cs.CONFIG[fam]
    for s in seeds:
        tr('keras_mlp',s,c['architecture'],tuple(c['hidden_sizes']))
        if src in pc.DIRECTIONS:
            c['seeds']=[s];n=len(acc);cs.sweep_mlp(acc,fam);ev(acc[n:]);pc._mlp_ctx.clear()
        save();print(mode,src,fam,s,round(time.time()-t0),flush=True)
save();print('DONE',mode,src,fam,round(time.time()-t0),flush=True)
