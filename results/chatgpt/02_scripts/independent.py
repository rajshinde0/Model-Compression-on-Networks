"""Does not import any project or rerun modules. Independent full-precision metrics."""
from pathlib import Path
import json,os,math,statistics as st
for v in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[v]='1'
os.environ['CUDA_VISIBLE_DEVICES']='-1'
import joblib,numpy as np,pyarrow.parquet as pq
from sklearn.model_selection import StratifiedShuffleSplit
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import f1_score,roc_auc_score
from scipy.stats import chi2
root=Path(__file__).resolve().parent
for case in ['REMOVED','REPAIRED']:
    p=root/case; out=p/'rerun'
    def pool(tag):
        z=pq.read_table(p/'DOCUMENTATION/Phase 0/frozen'/tag,use_threads=False)
        x=np.column_stack([[dict(tcp=0,udp=1,icmp=2).get(j,3) for j in z['proto'].to_pylist()]]+[z[k].to_numpy() for k in ['duration','src_bytes','dst_bytes','src_pkts','dst_pkts']])
        return x,z['y'].to_numpy()
    X,y=pool('source_NF-BoT-IoT.parquet')
    i,j=next(StratifiedShuffleSplit(n_splits=1,test_size=.10,random_state=11).split(X,y))
    tests=[(X[j],y[j]),pool('target_NF-ToN-IoT.parquet')]
    gaps=[];rounded=[];rates=[[],[]];checks=[]
    for k in range(3):
        vid=f'NF-BoT-IoT_decision_tree_{k}_ccp_0.6'
        parent=DecisionTreeClassifier(max_depth=8,random_state=k,class_weight='balanced').fit(X[i],y[i])
        fitted=joblib.load(out/(vid+'.joblib'))[0]
        child=DecisionTreeClassifier(max_depth=8,random_state=k,class_weight='balanced',ccp_alpha=fitted.ccp_alpha).fit(X[i],y[i])
        movement=[];rounded_moves=[]
        for ix,(x,z) in enumerate(tests):
            label=['NF-BoT-IoT','NF-ToN-IoT'][ix]
            a,b=[m.predict_proba(x)[:,1] for m in (parent,child)]
            assert np.array_equal(b,fitted.predict_proba(x)[:,1])
            scores=[]
            for name,q in [('fp32',a),('ccp60',b)]:
                f=float(f1_score(z,q>=.5,average='macro'))
                scores.append(f)
                checks.append(dict(seed=k,pool=label,method=name,f1=f,auc=float(roc_auc_score(z,q)),baseline=max(f1_score(z,np.full(len(z),v),average='macro') for v in [0,1])))
            movement.append(scores[1]-scores[0])
            rounded_moves.append(round(scores[1],4)-round(scores[0],4))
            # From raw row decisions. No union counts or denominators supplied to this check.
            caught=set(np.flatnonzero(b[z==1]>=.5))
            grid=np.load(out/(vid+'_'+label+'_outcomes.npy'))
            assert grid.shape==(6,int(z.sum()))
            remaining=set.intersection(caught,*(set(np.flatnonzero(hit)) for hit in grid))
            rates[ix].append((len(caught)-len(remaining))/len(caught))
        gaps.append(movement[0]-movement[1])
        rounded.append(rounded_moves[0]-rounded_moves[1])
    data=dict(gap=st.mean(gaps),record_precision_gap=st.mean(rounded),conservative_floor=2.8*6.28*st.stdev(rounded)/math.sqrt(3),
              full_precision_floor=2.8*math.sqrt(2/chi2.ppf(.025,2))*st.stdev(gaps)/math.sqrt(3),
              union_same=st.mean(rates[0]),union_cross=st.mean(rates[1]),scores=checks)
    print(case,str(data)[:270])
    (out/'independent.json').write_text(json.dumps(data,indent=1))

