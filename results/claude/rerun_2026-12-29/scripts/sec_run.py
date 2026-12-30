"""sec_run.py MODE margin|evasion SHARD NSHARDS [MAXSEED]
Drives the project's own margin_driver / evasion_driver, unchanged, on one work copy, NF-* sources only for drop/mag.
MODE drop: duration is not a model input, so no perturbation may touch it. The frozen budget grid is untouched.
MODE ws: recorded models, original data, all sources, unsharded so the random stream matches the recorded run.
The 16-query stronger-attacker arm IS included."""
import os,sys
mode,what,sh,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
os.environ.update(TF_USE_LEGACY_KERAS='1',OMP_NUM_THREADS='1',TF_NUM_INTRAOP_THREADS='1',TF_NUM_INTEROP_THREADS='1',TF_CPP_MIN_LOG_LEVEL='3')
sys.path.insert(0,f'/tmp/r2/{mode}/DOCUMENTATION/Security/scripts')
import margin_driver as md, perturb as P
assert str(md.h.FROZEN).startswith(f'/tmp/r2/{mode}/')
if mode=='drop':
    P.DIRECTIONS.update(dur=(0.,0.,0.),all=(0.,1.,1.))
# load_mlp_context also opens the fp32 .keras parent, whose saved format this TF version cannot read. The security
# drivers never use that object (only the scaler, refitted from the frozen pool), so the load is skipped.
md.cs.tf.keras.models.load_model=lambda *a,**k:None
sel=md.select_variants
def pick(acc,limit=None):
    v=[x for x in sel(acc,limit) if mode=='ws' or x['source'].startswith('NF-')]
    return v[sh::n]
md.select_variants=pick
out=f'/tmp/r2/sec/{mode}_{what}_{sh}.json'
if what=='margin':
    sys.argv=['x','--out',out,'--fresh'];md.main()
else:
    import evasion_driver as ev
    assert ev.select_variants is pick
    assert ev.frozen_grid()[0]==[0.12,0.45,1.6,5.6,20.0,69.0]
    sys.argv=['x','--out',out,'--fresh'];ev.main()
print('DONE')
