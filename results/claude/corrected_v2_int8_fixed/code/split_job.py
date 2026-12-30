"""split_job.py COPY SOURCE SPLIT PART[sk|128-64-32|32-16] [SEEDS]
One train/test split of the study, end to end, with the project's own (corrected) code: train, compress, score on the own and
unseen networks, then the margin and evasion tests. Trees use 3 model seeds per split, logistic regression 1 (it has no
randomness), networks 1 model seed equal to the split number."""
import os,sys,json,time
W,src,split,part=sys.argv[1:5];split=int(split)
os.environ.update(TF_USE_LEGACY_KERAS='1',OMP_NUM_THREADS='1',TF_NUM_INTRAOP_THREADS='1',TF_NUM_INTEROP_THREADS='1',TF_CPP_MIN_LOG_LEVEL='3')
import zlib,numpy as np
D=f'/tmp/ed/{W}/DOCUMENTATION/';sys.path.insert(0,D+'Security/scripts');sys.path.insert(0,D+'Phase 3/scripts')
import evasion_driver as ev,margin_driver as md,margin_analyse as ma,phase3_crosseval as pc
h,cs=pc.h,pc.cs
assert h is md.h and cs is md.cs and str(h.FROZEN).startswith(D)
OD=os.environ.get('ED_OUT','/tmp/ed/out');out=f'{OD}/{W}_{src}_{part}_{split}.json';os.makedirs(OD,exist_ok=True)
if os.path.exists(out):print('already done');sys.exit()
T={};t0=time.time()
def lap(n):
    global t0;T[n]=round(time.time()-t0,1);t0=time.time()
cs.SPLIT_SEED=split;cs.CONFIG['sources']=[src];acc=[]
sd=lambda m:{'sample':7,'split':split,'model':m}
if part=='sk':
    for m in(0,1,2):h.train_one('decision_tree',src,sd(m))
    h.train_one('logistic_regression',src,sd(0));cs.CONFIG['decision_tree']['seeds']=[0,1,2];cs.CONFIG['logistic_regression']['seeds']=[0]
    lap('train');cs.sweep_dt(acc);cs.sweep_lr(acc)
else:
    k={'128-64-32':'mlp','32-16':'mlp_reference'}[part];m=split if len(sys.argv)<6 else int(sys.argv[5])
    h.train_one('keras_mlp',src,sd(m),architecture=part.replace('-',','),hidden_sizes=tuple(int(x) for x in part.split('-')))
    cs.CONFIG[k]['seeds']=[m];lap('train');cs.sweep_mlp(acc,k)
lap('compress')
A=[]
for v in acc:
    if v['technique'] in pc.EXCLUDE_TECHNIQUES:continue
    tm,err=pc.load_variant_model(v);assert tm,err
    A.append(pc.record(v,h.evaluate(tm,src,same_network=True),'same',src))
    A+=[pc.record(v,h.evaluate(tm,t),'cross',t) for t in pc.DIRECTIONS[src]]
lap('accuracy')
grid=ev.frozen_grid()[0];E=[];M=[]
for v in acc:
    if (v['technique'],v['level']) not in md.WANT[(v['family'],v['architecture'])]:continue
    tm,err=md.load_variant(v);assert tm,err
    for pool,same in[(src,True)]+[(t,False) for t in ev.DIRECTIONS[src]]:
        rng=lambda a:np.random.default_rng([7,split,zlib.crc32(f"{v['variant_id']}|{pool}|{a}".encode())])
        E+=ev.run_cell(tm,v,pool,same,grid,rng('evasion'),True)
        thr=[('fixed_0.5',.5)]+([] if same else [('source_calibrated',tm.calib_threshold)])
        M+=md.run_cell(tm,v,pool,same,rng('margin'),thr)
lap('attacks')
P=ma.build_percell(M);tag=dict(split=split)
for r in A+E+P:r.update(tag)
json.dump(dict(copy=W,source=src,split=split,part=part,grid=grid,seconds=T,accounting=acc,accuracy=A,evasion=E,margin=P,margin_empty=[r for r in M if 'eps_star' not in r]),open(out+'.tmp','w'));os.replace(out+'.tmp',out);print('DONE',T)
