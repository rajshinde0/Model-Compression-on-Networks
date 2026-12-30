"""Extra check, added AFTER seeing the main results (not part of PLAN.md).
Same trained Bot-IoT networks, same int8 conversion, same 200 calibration flows, except that 5 of them are replaced by 5 benign
flows from the TRAINING rows. Then accuracy and evasion are measured exactly as in split_job.py."""
import os,sys,json,zlib
os.environ.update(TF_USE_LEGACY_KERAS='1',OMP_NUM_THREADS='1',TF_NUM_INTRAOP_THREADS='1',TF_NUM_INTEROP_THREADS='1',TF_CPP_MIN_LOG_LEVEL='3')
from pathlib import Path
import numpy as np
D='/tmp/ed/removed/DOCUMENTATION/';sys.path.insert(0,D+'Security/scripts');sys.path.insert(0,D+'Phase 3/scripts')
import evasion_driver as ev,margin_driver as md,phase3_crosseval as pc
h,cs=pc.h,pc.cs;src='Bot-IoT';Z=Path('/tmp/ed/zoo_fix');Z.mkdir(exist_ok=True);cs.ZOO=pc.ZOO=md.ZOO=Z
grid=ev.frozen_grid()[0];res=[]
for key in('mlp','mlp_reference'):
    for s in range(20):
        ctx=cs.load_mlp_context(src,s,key,split=s);X=ctx['X_calib'];i=np.random.default_rng(0).choice(len(X),size=200,replace=False)
        rows=X[i].copy();ben=np.where(ctx['y_train']==0)[0];pick=np.random.default_rng([7,s]).choice(ben,5,replace=False)
        att=np.where(ctx['y_calib'][i]==1)[0][:5];rows[att]=ctx['X_train'][pick];rows=rows.astype(np.float32)
        cs._rep_gen=lambda _:(lambda:([r.reshape(1,-1)] for r in rows))
        b=cs.convert_tflite(ctx['model'],X,quantize=True);vid=ctx['base_id']+'__ptq-int8';p=cs.write_variant(b,vid)
        v=cs.row_mlp(ctx,vid,'ptq_int8',None,p,ctx['model'],'float32',True,cs.variant_threshold(b,ctx))
        tm,err=pc.load_variant_model(v);assert tm,err
        A=[pc.record(v,h.evaluate(tm,src,same_network=True),'same',src)]+[pc.record(v,h.evaluate(tm,t),'cross',t) for t in pc.DIRECTIONS[src]]
        tm,err=md.load_variant(v);assert tm,err;E=[]
        for pool,same in[(src,True)]+[(t,False) for t in ev.DIRECTIONS[src]]:
            E+=ev.run_cell(tm,v,pool,same,grid,np.random.default_rng([7,s,zlib.crc32(f"{vid}|{pool}|evasion".encode())]),True)
        for r in A+E:r['split']=s
        res+=[dict(split=s,architecture=v['architecture'],accuracy=A,evasion=E)]
        print(key,s,[(r['macro_f1_at_0.5'],r['roc_auc']) for r in A],[round(r['evasion_rate'],3) for r in E if r['direction']=='all_union' and r['threshold']=='fixed_0.5'],flush=True)
json.dump(res,open('/tmp/ed/ptq_benign_calibration.json','w'))
