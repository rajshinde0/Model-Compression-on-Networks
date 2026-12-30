from core import *
assert (out/'simple.json').exists() and case!='ORIGINAL'
sys.path[:0]=[str(doc/f'Phase {n}/scripts') for n in (1,2)]
import compression_sweep as cs
import harness as h
import tensorflow as tf
from mde_pilot import TFLiteAdapter
import functools,gc
for d in (cs.ZOO,cs.HERE,cs.P1_SCRIPTS,h.FROZEN,h.MODELS_DIR):assert d.resolve().is_relative_to(home)
assert not tf.config.list_physical_devices('GPU')
h.load_pool=functools.lru_cache(12)(h.load_pool)
h.source_calibrated_threshold=threshold
def predict(m,X):
    return np.concatenate([m(X[i:i+32],training=False).numpy().ravel() for i in range(0,len(X),32)])
def evaluate(s,arch,k,method,l,m,sc,t,targets,vid):
    rows=[]
    _,test=split(s)
    for tar in targets:
        d=test if tar==s else h.load_pool('target',tar)
        a=sc.transform(h.smoothfeat(d))
        p=m.predict(a,verbose=0).ravel()
        rows.append(dict(source=s,target=tar,family=nn,arch=arch,method=method,level=l,seed=k,vid=vid,**metric(d.y.to_numpy(),p,t,tar==s)))
    return rows
def run(s,arch,k,task):
    key='mlp' if arch=='128,64,32' else 'mlp_reference'
    cfg=cs.CONFIG[key]
    seeds={'sample':7,'split':11,'model':k}
    bid=h.make_base_model_id(nn,s,arch,seeds)
    g=out/f'gate_{bid}.json';p=out/f'mlp_{bid}.json'
    def log(*msg):print(time.strftime('%H:%M:%S'),bid,*msg,flush=True)
    if not g.exists():
        tf.keras.backend.clear_session()
        log('training')
        tm=h.train_one(nn,s,seeds,architecture=arch,hidden_sizes=tuple(cfg['hidden_sizes']))
        rows=evaluate(s,arch,k,'keras',None,tm.model,tm.scaler,tm.calib_threshold,gate[s],bid)
        save(g,rows);log('Gate',[(r['target'],r['f'],r['auc']) for r in rows])
        del tm
    if s==U or task=='train' or p.exists():return
    tf.keras.backend.clear_session()
    log('compress')
    ctx=cs.load_mlp_context(s,k,key)
    a=ctx['model'];X=ctx['X_calib']
    joblib.dump(ctx['scaler'],out/(bid+'.scaler'))
    rows=[]
    def emit(m,method,l=None):
        tag=bid+'__'+method+('_'+str(l) if l else '')
        dest=out/(tag+'.tflite')
        b=cs.convert_tflite(m,X,quantize=method in ('ptq_int8','prune_then_int8'),is_qat=method=='qat_int8')
        dest.write_bytes(b)
        am=TFLiteAdapter(b)
        t=threshold(ctx['y_calib'],am.predict(X).ravel())
        rows.extend(evaluate(s,arch,k,method,l,am,ctx['scaler'],t,[s,gate[s][0]],tag))
        log(method,l,rows[-1]['f'],rows[-1]['auc'])
        save(p.with_suffix('.partial'),rows)
    emit(a,'fp32_tflite');emit(a,'ptq_int8')
    (out/(bid+'__ptq_int8_io.tflite')).write_bytes(cs.convert_tflite(a,X,quantize=True,int8_io=True))
    q=cs.do_qat(ctx,cfg['techniques']['qat_int8']);emit(q,'qat_int8');del q
    for level in cfg['techniques']['prune']['levels']:
        z=cs.do_prune(ctx,level,cfg['techniques']['prune'])
        emit(z,'prune',level);emit(z,'prune_then_int8',level)
    save(p,rows);log('done')
for k in range(int(sys.argv[3]),int(sys.argv[4])):
    for arch in ['128,64,32','32,16']:
        for s in ([B,T,U] if arch=='128,64,32' else [B,T]):
            run(s,arch,k,sys.argv[2]);gc.collect()
