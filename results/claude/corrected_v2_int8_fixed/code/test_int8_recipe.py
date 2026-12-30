"""Checks on the new int8 calibration recipe, run before the rerun. Stops at the first failure."""
import os,sys,importlib.util
os.environ.update(TF_USE_LEGACY_KERAS='1',OMP_NUM_THREADS='1',TF_NUM_INTRAOP_THREADS='1',TF_NUM_INTEROP_THREADS='1',TF_CPP_MIN_LOG_LEVEL='3')
import numpy as np
W=sys.argv[1];D=f'/tmp/ed/{W}/DOCUMENTATION/';sys.path.insert(0,D+'Security/scripts');sys.path.insert(0,D+'Phase 3/scripts')
import phase3_crosseval as pc
h,cs=pc.h,pc.cs;bad=0
def old_rows(ctx):X=ctx['X_calib'];return X[np.random.default_rng(0).choice(len(X),size=200,replace=False)].astype(np.float32)
for src in(('Bot-IoT','NF-BoT-IoT','NF-ToN-IoT') if W=='removed' else ('NF-BoT-IoT','NF-ToN-IoT')):
    n=[];eq=0
    for s in range(20):
        ctx=cs.load_mlp_context(src,s,'mlp',split=s);R=cs.calibration_rows(ctx);o=old_rows(ctx);i=np.random.default_rng(0).choice(len(ctx['y_calib']),size=200,replace=False)
        assert R.shape==o.shape;ch=(R!=o).any(1);b=int((ctx['y_calib'][i]==0).sum());assert ch.sum()==max(0,5-b),(src,s,b,ch.sum())
        tr={r.tobytes() for r in ctx['X_train'][ctx['y_train']==0].astype(np.float32)};assert all(r.tobytes() in tr for r in R[ch])
        assert (cs.calibration_rows(ctx)==R).all();n.append(int(ch.sum()));eq+=not ch.any()
    print('ok',W,src,'flows replaced per split',n,'| samples unchanged',eq)
    if src!='Bot-IoT':   # unchanged sample -> byte-identical int8 file as in the finished run
        for key,a in(('mlp','128-64-32'),('mlp_reference','32-16')):
            for s in(0,7,19):
                ctx=cs.load_mlp_context(src,s,key,split=s);b=cs.convert_tflite(ctx['model'],ctx,quantize=True);old=(cs.ZOO/f"{ctx['base_id']}__ptq-int8.tflite").read_bytes();assert b==old,(src,key,s)
        print('ok 6 of 6 int8 files identical to the finished run')
ctx['y_train']=np.ones_like(ctx['y_train']);ctx['y_calib']=np.ones_like(ctx['y_calib'])
try:cs.calibration_rows(ctx)
except Exception as e:print('ok a source with no benign flows stops the run:',type(e).__name__)
else:raise SystemExit('FAIL')
