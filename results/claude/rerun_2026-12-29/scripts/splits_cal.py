"""Bot-IoT trees over split seeds FROM..TO: evadable at 0.5 and at the threshold calibrated on the own-network held-out split (project's own function)."""
import os,sys,json,numpy as np
a,b=int(sys.argv[1]),int(sys.argv[2])
os.environ.update(TF_USE_LEGACY_KERAS='1',OMP_NUM_THREADS='1',TF_CPP_MIN_LOG_LEVEL='3')
D='/tmp/r2/asis/DOCUMENTATION/';sys.path.insert(0,D+'Security/scripts')
import evasion_driver as ev,margin_driver as md,copy
from sklearn.tree import DecisionTreeClassifier as DT
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score
h=md.h;grid=ev.frozen_grid()[0];src='Bot-IoT';out=[]
def rec(tm,name,s):
    c=ev.Cell(tm,src,True);thr=h.source_calibrated_threshold(c.y,c.full(c.proba_atk0));r=dict(split=s,variant=name,thr=thr)
    for pool,same in((src,True),('IoT-23',False),('TON_IoT',False)):
        c=ev.Cell(tm,pool,same);PR=[c.score_perturbed('all',x) for x in grid];p=c.full(c.proba_atk0);r[pool]={}
        for n,t in(('fixed',.5),('calibrated',thr)):
            d=c.proba_atk0>=t;e=np.zeros(len(d),bool)
            for q in PR:e|=d&(q<t)
            r[pool][n]=dict(ev=float(e.sum()/d.sum()),f1=float(f1_score(c.y,p>=t,average='macro')),detected=float(d.mean()),false_alarm=float((c.proba_ben>=t).mean()))
    out.append(r)
for s in range(a,b):
    tm=h.train_one('decision_tree',src,{'sample':7,'split':s,'model':0},architecture='default',save=False);rec(tm,'full',s)
    df=h.load_pool('source',src);y=df.y.values.astype(int);tr,_=train_test_split(np.arange(len(df)),test_size=h.CALIB_FRACTION,random_state=s,stratify=y);X=h.treeprep(df.iloc[tr]);y=y[tr];n0=tm.model.tree_.node_count
    C=[DT(max_depth=8,random_state=0,class_weight='balanced',ccp_alpha=q).fit(X,y) for q in tm.model.cost_complexity_pruning_path(X,y).ccp_alphas if q>0]
    for t in(.4,.6,.8):
        k=copy.copy(tm);k.model=min(C,key=lambda c:abs(1-c.tree_.node_count/n0-t));rec(k,f'ccp{int(t*100)}',s)
    json.dump(out,open(f'/tmp/r2/cal_{a}.json','w'))
print('DONE')
