"""job_fp.py MODE SOURCE ARCH SEEDS - fp32-only comparison networks of Phase 1 (64,32 everywhere; 32,16 on UNSW-NB15)"""
import os,sys,json,time
mode,src,arch,seeds=sys.argv[1:5];seeds=[int(s) for s in seeds.split(',')]
os.environ.update(TF_USE_LEGACY_KERAS='1',OMP_NUM_THREADS='1',TF_NUM_INTRAOP_THREADS='1',TF_NUM_INTEROP_THREADS='1',TF_CPP_MIN_LOG_LEVEL='3')
D=f'/tmp/r2/{mode}/DOCUMENTATION/'
for p in (1,2,3):sys.path.insert(0,D+f'Phase {p}/scripts')
import phase3_crosseval as pc
h=pc.h;assert str(h.FROZEN).startswith(D)
T={'Bot-IoT':['IoT-23','TON_IoT'],'UNSW-NB15':['NF-ToN-IoT'],'NF-BoT-IoT':['NF-ToN-IoT','NF-CIC2018','NF-UNSW'],'NF-ToN-IoT':['NF-CIC2018']}
a=arch.replace('-',',');hs=tuple(int(x) for x in a.split(','));p1=[]
for s in seeds:
    tm=h.train_one('keras_mlp',src,{'sample':7,'split':11,'model':s},architecture=a,hidden_sizes=hs)
    p1.append(h.evaluate(tm,src,same_network=True));p1.extend(h.evaluate(tm,t) for t in T[src])
    json.dump(dict(phase1=p1,records=[],acc=[]),open(f'/tmp/r2/out3/{mode}_{src}_{arch}_{seeds[0]}.json','w'));print(s,flush=True)
print('DONE')
