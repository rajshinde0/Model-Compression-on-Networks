"""How many benign flows does the int8 calibration sample need? Bot-IoT, both networks, 20 splits.
0 = benign flows taken out; n = exactly n benign training flows in a 200-flow sample, five random draws each;
r1000 = a plain random sample of 1,000 flows, five draws. Score: own-network F1 and share of benign flows called an attack."""
import os,sys,json
os.environ.update(TF_USE_LEGACY_KERAS='1',OMP_NUM_THREADS='1',TF_NUM_INTRAOP_THREADS='1',TF_NUM_INTEROP_THREADS='1',TF_CPP_MIN_LOG_LEVEL='3')
import numpy as np
D='/tmp/ed/removed/DOCUMENTATION/';sys.path.insert(0,D+'Security/scripts');sys.path.insert(0,D+'Phase 3/scripts')
import phase3_crosseval as pc
from sklearn.metrics import f1_score
h,cs=pc.h,pc.cs;key,part=sys.argv[1],int(sys.argv[2]);res=[]
def conv(m,rows):
    c=cs.tf.lite.TFLiteConverter.from_keras_model(m);c.optimizations=[cs.tf.lite.Optimize.DEFAULT];rows=rows.astype(np.float32)
    c.representative_dataset=lambda:([r.reshape(1,-1)] for r in rows);return c.convert()
for s in range(20):
    if s%2!=part:continue
    ctx=cs.load_mlp_context('Bot-IoT',s,key,split=s);X,y=ctx['X_calib'],ctx['y_calib'];XT,yt=ctx['X_train'],ctx['y_train'];ben=np.where(yt==0)[0]
    i=np.random.default_rng(0).choice(len(X),size=200,replace=False);att=X[i][y[i]==1]
    def rec(kind,draw,rows):
        p=cs.TFLiteAdapter(conv(ctx['model'],rows)).predict(X).ravel();res.append(dict(network=ctx['arch'],split=s,sample=kind,draw=draw,own_f1=round(float(f1_score(y,(p>=.5).astype(int),average='macro')),4),benign_called_attack=round(float((p[y==0]>=.5).mean()),3)))
    p=cs.TFLiteAdapter(cs.convert_tflite(ctx['model'])).predict(X).ravel();res.append(dict(network=ctx['arch'],split=s,sample='uncompressed',draw=0,own_f1=round(float(f1_score(y,(p>=.5).astype(int),average='macro')),4),benign_called_attack=round(float((p[y==0]>=.5).mean()),3)))
    rec('0',0,att)
    for n in(1,2,3,5,10,20):
        for d in range(5):rec(str(n),d,np.vstack([att[:200-n],XT[np.random.default_rng([99,s,n,d]).choice(ben,n,replace=False)]]))
    for d in range(5):rec('r1000',d,X[np.random.default_rng([98,s,d]).choice(len(X),1000,replace=False)])
    print(key,s,'done',flush=True)
json.dump(res,open(f'/tmp/ed/sens_{key}_{part}.json','w'))
