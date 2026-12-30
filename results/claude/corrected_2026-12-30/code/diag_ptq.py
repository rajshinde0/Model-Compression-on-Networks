"""Why does post-training int8 fail on Bot-IoT on some splits? Counts benign flows among the 200 calibration flows, then converts
the SAME trained network again with calibration sets that do or do not contain benign flows."""
import os,sys,json
os.environ.update(TF_USE_LEGACY_KERAS='1',OMP_NUM_THREADS='1',TF_NUM_INTRAOP_THREADS='1',TF_NUM_INTEROP_THREADS='1',TF_CPP_MIN_LOG_LEVEL='3')
import numpy as np
D='/tmp/ed/removed/DOCUMENTATION/';sys.path.insert(0,D+'Security/scripts');sys.path.insert(0,D+'Phase 3/scripts')
import phase3_crosseval as pc
h,cs=pc.h,pc.cs
from sklearn.metrics import f1_score
def f1(b,X,y):
    p=cs.TFLiteAdapter(b).predict(X).ravel();return round(f1_score(y,(p>=.5).astype(int),average='macro'),3),round(float((p[y==0]>=.5).mean()),2)
def conv(model,rows):
    c=cs.tf.lite.TFLiteConverter.from_keras_model(model);c.optimizations=[cs.tf.lite.Optimize.DEFAULT]
    c.representative_dataset=lambda:([r.reshape(1,-1).astype(np.float32)] for r in rows);return c.convert()
src=sys.argv[1];res=[]
for key in('mlp','mlp_reference'):
    for s in range(20):
        ctx=cs.load_mlp_context(src,s,key,split=s);X,y=ctx['X_calib'],ctx['y_calib'];i=np.random.default_rng(0).choice(len(X),size=200,replace=False)
        b=np.where(y==0)[0];a=i[y[i]==1];r=dict(source=src,net=key,split=s,benign_in_test=len(b),benign_in_sample=int((y[i]==0).sum()))
        r['paper_method']=f1(conv(ctx['model'],X[i]),X,y)
        r['no_benign']=f1(conv(ctx['model'],X[a]),X,y)
        r['5_benign_added']=f1(conv(ctx['model'],np.vstack([X[a][:195],X[b[:5]]])),X,y)
        r['uncompressed']=f1(cs.convert_tflite(ctx['model']),X,y)
        res.append(r);print(json.dumps(r),flush=True)
json.dump(res,open(f'/tmp/ed/diag_{src}.json','w'))
