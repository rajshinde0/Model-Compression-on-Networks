import sys,os,json,copy,time
from pathlib import Path
root=Path(__file__).resolve().parent
case=sys.argv[1]
assert case in ('ORIGINAL','REMOVED','REPAIRED')
home=root/case
assert (home/'copied.ok').exists()
os.chdir(home)
doc=home/'DOCUMENTATION'
out=home/'rerun'
out.mkdir(exist_ok=True)
temp=home/'temp';temp.mkdir(exist_ok=True)
os.environ.update(TMP=str(temp),TEMP=str(temp),KERAS_HOME=str(temp/'keras'),MPLCONFIGDIR=str(temp/'mpl'),TF_USE_LEGACY_KERAS='1',CUDA_VISIBLE_DEVICES='-1',TF_CPP_MIN_LOG_LEVEL='2',PYTHONDONTWRITEBYTECODE='1')
for v in 'TF_NUM_INTEROP_THREADS TF_NUM_INTRAOP_THREADS OMP_NUM_THREADS OPENBLAS_NUM_THREADS NUMEXPR_NUM_THREADS MKL_NUM_THREADS'.split():os.environ[v]='1'
import numpy as np,pandas as pd,pyarrow as pa,joblib,sklearn
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
pa.set_cpu_count(1);pa.set_io_thread_count(1)
def read(p):return json.loads(p.read_text('utf-8-sig'))
def save(p,x):
    tmp=p.with_suffix('.part')
    tmp.write_text(json.dumps(x,default=lambda a:a.item(),allow_nan=False),'utf8');tmp.replace(p)
def results(n,s):return read(doc/('Phase '+str(n) if type(n)==int else n)/'scripts'/('results_'+s+'.json'))
F=doc/'Phase 0/frozen'
B,T,C,U,W='NF-BoT-IoT','NF-ToN-IoT','NF-CIC2018','UNSW-NB15','NF-UNSW'
gate={B:[T,C,W],T:[C],U:[T]}
cols=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']
dt,lr,nn='decision_tree','logistic_regression','keras_mlp'
def load(kind,name):return pd.read_parquet(F/f'{kind}_{name}.parquet',use_threads=False)
def prep(d,tree=False):
    p=d.proto.map({'tcp':0,'udp':1,'icmp':2}).fillna(3).to_numpy(dtype=int)
    a=d[cols[1:]].to_numpy(dtype=float)
    return np.column_stack((p,a)) if tree else np.column_stack((np.eye(4)[p],np.log1p(np.maximum(a,0))))
def split(s):
    d=load('source',s)
    i,j=train_test_split(np.arange(len(d)),test_size=.1,stratify=d.y.to_numpy(),random_state=11)
    return d.iloc[i],d.iloc[j]
def f1(y,p,t):
    a,b,c,d=np.bincount(2*y+(p>=t),minlength=4)
    return float(a/(2*a+b+c)+d/(2*d+b+c))
def threshold(y,p):
    # identical rounded candidates and >= rule. Count suffixes without rescoring every row.
    cand=np.unique(np.round(p,3))
    tp=(y==1).sum()-np.searchsorted(np.sort(p[y==1]),cand)
    tn=np.searchsorted(np.sort(p[y==0]),cand)
    err=len(y)-tp-tn
    return float(cand[np.argmax(tp/(2*tp+err)+tn/(2*tn+err))])
def metric(y,p,t,same):
    f=f1(y,p,.5); n=max(sum(y),len(y)-sum(y)); bl=n/(n+len(y));roc=float(roc_auc_score(y,p))
    return dict(f=round(f,4),auc=round(roc,4),base=round(float(bl),4),exact=f,passed=bool(f>bl+.02 and roc>.55),cal=None if same else round(f1(y,p,t),4),tau=t)
def fit(s,f,k):
    a,b=split(s);X=prep(a,f==dt);y=a.y.to_numpy()
    sc=None
    if f==dt: m=DecisionTreeClassifier(max_depth=8,random_state=k,class_weight='balanced').fit(X,y)
    else:
        sc=StandardScaler().fit(X)
        m=LogisticRegression(class_weight='balanced',max_iter=500,random_state=k).fit(sc.transform(X),y)
    return m,sc,X,y
def family(s,f,k):
    m,sc,X,y=fit(s,f,k)
    yield 'fp32',None,m,sc
    if s==U:return
    if f==dt:
        alphas=m.cost_complexity_pruning_path(X,y).ccp_alphas
        trees=[]
        for alpha in alphas[alphas>0]:
            z=copy.copy(m);z.ccp_alpha=float(alpha);z._prune_tree()
            trees.append(z)
        for l in (.2,.4,.6,.8):
            z=min(trees,key=lambda a:abs(1-a.tree_.node_count/m.tree_.node_count-l))
            yield 'ccp',l,z,sc
    else:
        w=np.r_[m.coef_.ravel(),m.intercept_];scale=np.max(abs(w))/127 or 1
        w=np.rint(w/scale).astype('int8').astype(float)*scale
        z=copy.deepcopy(m);z.coef_=w[:-1][None,:];z.intercept_=w[-1:]
        yield 'wq_int8',None,z,sc
def simple():
    ref=results(3,'phase3_records')['records']
    rows=[]
    for s in ([B,T] if case=='ORIGINAL' else gate):
        _,te=split(s)
        testnames=[s]+(gate[s][:1] if case=='ORIGINAL' else gate[s])
        for f in [dt,lr]:
            data={}
            for target in testnames:
                d=te if s==target else load('target',target)
                data[target]=prep(d,f==dt),d.y.to_numpy()
            for k in range(3):
                p=out/f'{s}_{f}_{k}.json'
                if not p.exists():
                    batch=[]
                    for meth,l,m,sc in family(s,f,k):
                        v=f'{s}_{f}_{k}_{meth}_{l}'
                        def proba(a):return m.predict_proba(sc.transform(a) if sc else a)[:,1]
                        t=threshold(data[s][1],proba(data[s][0]))
                        joblib.dump((m,sc,t),out/(v+'.joblib'))
                        for target in (testnames if meth=='fp32' else testnames[:2]):
                            x,y=data[target]
                            r=dict(source=s,target=target,family=f,arch='default',method=meth,level=l,seed=k,vid=v,alpha=getattr(m,'ccp_alpha',None),nodes=m.tree_.node_count if f==dt else None,**metric(y,proba(x),t,s==target))
                            if case=='ORIGINAL':
                                old,=[a for a in ref if (a['family'],a['source'],a['target'],a['technique'],a['level'],a['seed'])==(f,s,target,meth,l,k)]
                                r.update(old_f=old['macro_f1_at_0.5'],old_auc=old['roc_auc'],old_base=old['trivial_baseline'],old_cal=old['macro_f1_at_source_threshold'],old_tau=old['source_calibrated_threshold'])
                            batch.append(r)
                    save(p,batch)
                rows+=read(p);print(time.strftime('%H:%M:%S'),p.name,flush=True)
    save(out/'simple.json',rows)
    if case=='ORIGINAL':
        diff=[r for r in rows if any(r[field]!=r['old_'+field] for field in ('f','base','auc'))]
        print('rows',len(rows),'diffs',len(diff),'cal changes',sum(r['old_cal']!=r['cal'] for r in rows),diff[:3])
        assert not diff
        (out/'matched.ok').touch()
if __name__=='__main__':simple()

