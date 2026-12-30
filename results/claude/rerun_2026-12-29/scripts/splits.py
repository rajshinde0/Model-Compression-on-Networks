"""splits.py FAM[tree|lr|128-64-32|32-16] SOURCE MODE[asis|drop|mag] FROM TO
The project's OWN training, pruning recipe, scoring and attack code; the only change is the train/test split seed (published: 11)."""
import os,sys,json,numpy as np
fam,src,mode,a,b=sys.argv[1:6]
os.environ.update(TF_USE_LEGACY_KERAS='1',OMP_NUM_THREADS='1',TF_NUM_INTRAOP_THREADS='1',TF_NUM_INTEROP_THREADS='1',TF_CPP_MIN_LOG_LEVEL='3')
D=f'/tmp/r2/{mode}/DOCUMENTATION/'
sys.path.insert(0,D+'Security/scripts')
import evasion_driver as ev
import margin_driver as md, perturb as P, copy
from sklearn.tree import DecisionTreeClassifier as DT
from sklearn.metrics import f1_score
h=md.h;assert str(h.FROZEN).startswith(D)
if mode=='drop':P.DIRECTIONS.update(dur=(0.,0.,0.),all=(0.,1.,1.))
grid=[0.12,0.45,1.6,5.6,20.0,69.0];assert ev.frozen_grid()[0]==grid
TG=ev.DIRECTIONS[src];out=[]
def rec(tm,name,s):
    r=dict(split=s,family=fam,variant=name,source=src,mode=mode)
    for pool,same in [(src,True)]+[(t,False) for t in TG]:
        c=ev.Cell(tm,pool,same);d=c.proba_atk0>=.5;e=np.zeros(len(d),bool)
        for x in grid:e|=d&(c.score_perturbed('all',x)<.5)
        p=c.full(c.proba_atk0)
        r['same' if same else pool]=dict(ev=float(e.sum()/d.sum()) if d.sum() else None,f1=float(f1_score(c.y,p>=.5,average='macro')),benign=int((c.y==0).sum()),detected=int(d.sum()))
    out.append(r)
for s in range(int(a),int(b)):
    m=0 if fam in('tree','lr') else s
    F={'tree':'decision_tree','lr':'logistic_regression'}.get(fam,'keras_mlp');hs=tuple(int(x) for x in fam.split('-')) if F=='keras_mlp' else (32,16)
    tm=h.train_one(F,src,{'sample':7,'split':s,'model':m},architecture='default' if F!='keras_mlp' else fam.replace('-',','),hidden_sizes=hs,save=False)
    rec(tm,'full',s)
    if fam=='tree':
        df=h.load_pool('source',src);y=df.y.values.astype(int)
        from sklearn.model_selection import train_test_split
        tr,_=train_test_split(np.arange(len(df)),test_size=h.CALIB_FRACTION,random_state=s,stratify=y);X=h.treeprep(df.iloc[tr]);y=y[tr];n0=tm.model.tree_.node_count
        C=[DT(max_depth=8,random_state=m,class_weight='balanced',ccp_alpha=q).fit(X,y) for q in tm.model.cost_complexity_pruning_path(X,y).ccp_alphas if q>0]
        for t in(.4,.6,.8):
            k=copy.copy(tm);k.model=min(C,key=lambda c:abs(1-c.tree_.node_count/n0-t));rec(k,f'ccp{int(t*100)}',s)
    json.dump(out,open(f'/tmp/r2/splits/{fam}_{src}_{mode}_{a}.json','w'));print(s,flush=True)
print('DONE')
