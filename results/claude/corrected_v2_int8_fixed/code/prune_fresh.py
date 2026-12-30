"""prune_fresh.py SOURCE KEY SPLIT: pruning levels that each start from the saved uncompressed network. See PLAN_ADDENDUM_PRUNING.md."""
import os,sys,json,time,zlib
os.environ.update(TF_USE_LEGACY_KERAS='1',OMP_NUM_THREADS='1',TF_NUM_INTRAOP_THREADS='1',TF_NUM_INTEROP_THREADS='1',TF_CPP_MIN_LOG_LEVEL='3')
from pathlib import Path
import numpy as np
D='/tmp/ed/removed/DOCUMENTATION/';sys.path.insert(0,D+'Security/scripts');sys.path.insert(0,D+'Phase 3/scripts')
import evasion_driver as ev,margin_driver as md,phase3_crosseval as pc
h,cs=pc.h,pc.cs;tf=cs.tf;src,key,s=sys.argv[1],sys.argv[2],int(sys.argv[3]);O=Path('/tmp/ed/out_fresh');O.mkdir(exist_ok=True);out=O/f'{src}_{key}_{s}.json'
if out.exists():sys.exit()
t0=time.time();Z=Path('/tmp/ed/zoo_fresh');Z.mkdir(exist_ok=True);cs.ZOO=pc.ZOO=md.ZOO=Z;cs.SPLIT_SEED=s;grid=ev.frozen_grid()[0]
ctx=cs.load_mlp_context(src,s,key,split=s);w0=[a.copy() for a in ctx['model'].get_weights()];cfg=dict(finetune_epochs=15,batch_size=256);V=[]
assert cs.CONFIG[key]['techniques']['prune']['finetune_epochs']==15 and cs.CONFIG[key]['techniques']['prune']['batch_size']==256
def add(m,tech,lvl,q):
    b=cs.convert_tflite(m,ctx,quantize=True) if q else cs.convert_tflite(m);vid=f"{ctx['base_id']}__fresh-{tech}-{lvl}";p=cs.write_variant(b,vid)
    V.append(cs.row_mlp(ctx,vid,tech,lvl,p,m,'float32',q,cs.variant_threshold(b,ctx)))
add(ctx['model'],'fp32_tflite',None,False)
for l in(0,.2,.4,.6,.8):
    tf.keras.backend.clear_session();ctx['model']=tf.keras.models.load_model(ctx['parent_path']);assert all(np.array_equal(a,b) for a,b in zip(w0,ctx['model'].get_weights()))
    tf.keras.utils.set_random_seed(1000*s+int(l*100))
    if l:m=cs.do_prune(ctx,l,cfg)
    else:
        m=ctx['model'];m.compile(optimizer='adam',loss='binary_crossentropy',metrics=['AUC']);m.fit(ctx['X_train'],ctx['y_train'],class_weight=h.class_weights(ctx['y_train']),epochs=15,batch_size=256,verbose=0)
    add(m,'prune' if l else 'retrain_only',l,False);add(m,'prune_then_int8' if l else 'retrain_then_int8',l,True)
A=[];E=[];W=md.WANT[('keras_mlp',ctx['arch'])]
for v in V:
    tm,err=pc.load_variant_model(v);assert tm,err
    A.append(pc.record(v,h.evaluate(tm,src,same_network=True),'same',src));A+=[pc.record(v,h.evaluate(tm,t),'cross',t) for t in pc.DIRECTIONS[src]]
    if (v['technique'],v['level']) in W or v['level']==0:
        tm,err=md.load_variant(v);assert tm,err
        for pool,same in[(src,True)]+[(t,False) for t in ev.DIRECTIONS[src]]:
            E+=[r for r in ev.run_cell(tm,v,pool,same,grid,np.random.default_rng([7,s,zlib.crc32(f"{v['variant_id']}|{pool}|evasion".encode())]),False) if r['direction']=='all_union' and r['threshold']=='fixed_0.5']
for r in A+E:r['split']=s
json.dump(dict(source=src,network=ctx['arch'],split=s,seconds=round(time.time()-t0),sparsity=[(v['technique'],v['level'],v['sparsity_measured'],v['file_bytes']) for v in V],accuracy=A,evasion=E),open(str(out)+'.tmp','w'));os.replace(str(out)+'.tmp',out);print('ok',round(time.time()-t0))
