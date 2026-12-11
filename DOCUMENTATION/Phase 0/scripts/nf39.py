import pandas as pd, numpy as np, json, warnings
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score, roc_auc_score, confusion_matrix
warnings.filterwarnings('ignore')
U='/mnt/user-data/uploads/EDI/Datasets'
DROP=['IPV4_SRC_ADDR','IPV4_DST_ADDR','L4_SRC_PORT','L4_DST_PORT','Label','Attack']
A=pd.read_csv(f'{U}/NF_sampled/NF-ToN-IoT-v2.csv',low_memory=False)
B=pd.read_csv(f'{U}/NF_sampled/NF-CSE-CIC-IDS2018-v2.csv',low_memory=False)
F=[c for c in A.columns if c not in DROP]
print(f'{len(F)} NetFlow features (identifiers + labels excluded)')
def prep(d):
    M=d[F].apply(pd.to_numeric,errors='coerce').replace([np.inf,-np.inf],np.nan).fillna(0.0)
    return np.clip(M.values.astype(np.float64),-1e12,1e12)
def dd(d): return d.drop_duplicates(subset=F+['Label']).reset_index(drop=True)
# note: inf values in *_SECOND_BYTES / *_AVG_THROUGHPUT are clipped in prep()
def base(y):
    a=f1_score(y,np.ones_like(y),average='macro',zero_division=0); b=f1_score(y,np.zeros_like(y),average='macro',zero_division=0)
    return max(a,b)
for nm,d in [('NF-ToN-IoT',A),('NF-CIC2018',B)]:
    print(f'  {nm:11s} {len(d):>8,} rows | benign {int((d.Label==0).sum()):>7,} ({100*(d.Label==0).mean():5.2f}%) | dup {100*(1-len(dd(d))/len(d)):5.1f}%')
TRA,TRB=dd(A).sample(min(250000,len(dd(A))),random_state=7),dd(B).sample(min(250000,len(dd(B))),random_state=7)
TEA,TEB=A.sample(min(300000,len(A)),random_state=11),B.sample(min(300000,len(B)),random_state=11)
print('\n'+'='*92); print('NF-ToN-IoT <-> NF-CSE-CIC-IDS2018 — ALL 39 NetFlow features, 3 seeds'); print('='*92)
res={}
for nm,mkf in [('RandomForest(120)',lambda s:RandomForestClassifier(n_estimators=120,random_state=s,n_jobs=-1,min_samples_leaf=5,class_weight='balanced')),
               ('DecisionTree(d=8)',lambda s:DecisionTreeClassifier(max_depth=8,random_state=s,class_weight='balanced'))]:
    r={k:[] for k in ['same_A','same_B','A2B','B2A']}; au={'A2B':[],'B2A':[]}
    XA,yA,XB,yB=prep(TRA),TRA.Label.values,prep(TRB),TRB.Label.values
    Xa,ya,Xb,yb=prep(TEA),TEA.Label.values,prep(TEB),TEB.Label.values
    for s in (0,1,2):
        p,q,u,v=train_test_split(XA,yA,test_size=.3,random_state=s,stratify=yA)
        r['same_A'].append(f1_score(v,mkf(s).fit(p,u).predict(q),average='macro',zero_division=0))
        p,q,u,v=train_test_split(XB,yB,test_size=.3,random_state=s,stratify=yB)
        r['same_B'].append(f1_score(v,mkf(s).fit(p,u).predict(q),average='macro',zero_division=0))
        mA=mkf(s).fit(XA,yA); mB=mkf(s).fit(XB,yB)
        r['A2B'].append(f1_score(yb,mA.predict(Xb),average='macro',zero_division=0)); au['A2B'].append(roc_auc_score(yb,mA.predict_proba(Xb)[:,1]))
        r['B2A'].append(f1_score(ya,mB.predict(Xa),average='macro',zero_division=0)); au['B2A'].append(roc_auc_score(ya,mB.predict_proba(Xa)[:,1]))
    bA,bB=base(ya),base(yb)
    print(f'\n{nm}')
    print(f'  same-network NF-ToN-IoT      {np.mean(r["same_A"]):.4f} +/- {np.std(r["same_A"]):.4f}')
    print(f'  same-network NF-CIC2018      {np.mean(r["same_B"]):.4f} +/- {np.std(r["same_B"]):.4f}')
    print(f'  NF-ToN-IoT -> NF-CIC2018     {np.mean(r["A2B"]):.4f} +/- {np.std(r["A2B"]):.4f}   ROC {np.mean(au["A2B"]):.4f}   base {bB:.4f}   {"PASS" if np.mean(r["A2B"])>bB else "FAIL"}   gap {np.mean(r["same_A"])-np.mean(r["A2B"]):+.4f}')
    print(f'  NF-CIC2018 -> NF-ToN-IoT     {np.mean(r["B2A"]):.4f} +/- {np.std(r["B2A"]):.4f}   ROC {np.mean(au["B2A"]):.4f}   base {bA:.4f}   {"PASS" if np.mean(r["B2A"])>bA else "FAIL"}   gap {np.mean(r["same_B"])-np.mean(r["B2A"]):+.4f}')
    res[nm]={k:[round(float(np.mean(v)),4),round(float(np.std(v)),4)] for k,v in r.items()}; res[nm]['auc']={k:round(float(np.mean(v)),4) for k,v in au.items()}
    res[nm]['base']={'A':round(float(bA),4),'B':round(float(bB),4)}
# oracle / bootstrap on the strong direction
m=RandomForestClassifier(n_estimators=120,random_state=0,n_jobs=-1,min_samples_leaf=5,class_weight='balanced').fit(prep(TRA),TRA.Label.values)
Xb,yb=prep(TEB),TEB.Label.values; p=m.predict(Xb); s=m.predict_proba(Xb)[:,1]
hon=f1_score(yb,p,average='macro',zero_division=0)
bt=max(((f1_score(yb,(s>=t).astype(int),average='macro',zero_division=0),t) for t in np.arange(.02,1,.02)))
bi=max(((f1_score(yb,(s< t).astype(int),average='macro',zero_division=0),t) for t in np.arange(.02,1,.02)))
rng=np.random.default_rng(0)
bs=[f1_score(yb[i],p[i],average='macro',zero_division=0) for i in (rng.integers(0,len(yb),len(yb)) for _ in range(1000))]
lo,hi=np.percentile(bs,[2.5,97.5])
print(f'\nNF-ToN-IoT -> NF-CIC2018 detail:  honest {hon:.4f}  oracle {bt[0]:.4f}  oracle-INVERTED {bi[0]:.4f}  -> {"GENUINE" if bi[0]<hon else "ARTIFACT"}')
print(f'  95% CI [{lo:.4f},{hi:.4f}] width {hi-lo:.4f}   confusion {confusion_matrix(yb,p,labels=[0,1]).tolist()}')
res['detail']={'honest':round(float(hon),4),'oracle':round(float(bt[0]),4),'oracle_inv':round(float(bi[0]),4),'ci':[round(float(lo),4),round(float(hi),4)],'ci_width':round(float(hi-lo),4)}
json.dump(res,open('/tmp/nf/nf39.json','w'),indent=1)
