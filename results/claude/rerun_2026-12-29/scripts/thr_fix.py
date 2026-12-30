"""thr_fix.py MODE: calibrated threshold for the tree and LR variants, computed with the project's own function on the own-network held-out split (never on target data). The project's loader falls back to 0.5 because the accounting files have none for these families."""
import os,sys,json
mode=sys.argv[1];os.environ.update(TF_USE_LEGACY_KERAS='1',OMP_NUM_THREADS='1',TF_CPP_MIN_LOG_LEVEL='3')
import numpy as np
D=f'/tmp/r2/{mode}/DOCUMENTATION/';sys.path.insert(0,D+'Security/scripts')
import margin_driver as md,evasion_driver as ev,perturb as P
from sklearn.metrics import f1_score
h=md.h;assert str(h.FROZEN).startswith(D)
if mode=='drop':P.DIRECTIONS.update(dur=(0.,0.,0.),all=(0.,1.,1.))
grid=ev.frozen_grid()[0];out=[]
V=[v for v in json.load(open(D+'Phase 2/scripts/results_compression_accounting.json'))['variants'] if v['family'] in('decision_tree','logistic_regression') and (mode=='ws' or v['source'].startswith('NF'))]
for v in V:
    tm,e=md.load_variant(v)
    if tm is None:print('skip',v['variant_id'],e);continue
    s=ev.Cell(tm,v['source'],True);thr=h.source_calibrated_threshold(s.y,s.full(s.proba_atk0))
    for t in ev.DIRECTIONS[v['source']]:
        c=ev.Cell(tm,t,False);PR=[c.score_perturbed('all',x) for x in grid];r=dict(variant=v['variant_id'],family=v['family'],technique=v['technique'],level=v.get('level',v.get('sparsity_target')),seed=v['seeds']['model'],source=v['source'],pool=t,mode=mode,thr=thr)
        for n,tau in(('fixed',.5),('calibrated',thr)):
            d=c.proba_atk0>=tau;E=np.zeros(len(d),bool);cur=[]
            for p in PR:m=d&(p<tau);E|=m;cur.append(float(m.sum()/d.sum()) if d.sum() else None)
            r[n]=dict(evadable=float(E.sum()/d.sum()) if d.sum() else None,detected=int(d.sum()),curve=cur,f1=float(f1_score(c.y,c.full(c.proba_atk0)>=tau,average='macro')))
        out.append(r)
    json.dump(out,open(f'/tmp/r2/thr_{mode}.json','w'))
print('DONE',len(out))
