"""Does pruning at one level change the network that the next level starts from? And does QAT? Tiny random data, no files written."""
import os;os.environ.update(TF_USE_LEGACY_KERAS='1',TF_CPP_MIN_LOG_LEVEL='3',OMP_NUM_THREADS='1')
import sys,numpy as np
D='/tmp/ed/removed/DOCUMENTATION/';sys.path.insert(0,D+'Security/scripts');sys.path.insert(0,D+'Phase 3/scripts')
import phase3_crosseval as pc;cs=pc.cs
p=sorted(cs.h.MODELS_DIR.glob('keras_mlp_128-64-32_*.keras')) or sorted(__import__('pathlib').Path('/tmp/ed/removed/DOCUMENTATION/Phase 1/models').glob('keras_mlp_128-64-32_NF-BoT*.keras'))
r=np.random.default_rng(0);m=cs.tf.keras.models.load_model(p[0]);X=r.normal(size=(60000,m.input_shape[1])).astype('float32');y=(X[:,0]>0).astype(int)
ctx=dict(model=m,X_train=X,y_train=y);w=[a.copy() for a in m.get_weights()];same=lambda:all(np.array_equal(a,b) for a,b in zip(w,m.get_weights()))
z=lambda:round(float(np.mean([np.mean(a==0) for a in m.get_weights() if a.ndim==2])),3)
cs.do_qat(ctx,dict(finetune_epochs=1,batch_size=256));print('after QAT the starting network is unchanged:',same())
for l in(.2,.8):cs.do_prune(ctx,l,dict(finetune_epochs=1,batch_size=256));print('after pruning at',l,'unchanged:',same(),'zero weights in the starting network',z())
