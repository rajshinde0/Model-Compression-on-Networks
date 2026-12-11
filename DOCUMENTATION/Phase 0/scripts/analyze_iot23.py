import pandas as pd, numpy as np, json, warnings
from scipy.stats import ks_2samp
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import cross_val_score, StratifiedKFold, train_test_split
from sklearn.metrics import f1_score, roc_auc_score, classification_report, confusion_matrix
warnings.filterwarnings('ignore')
RS=42
U='/mnt/user-data/uploads/EDI/Datasets'
F11=['proto','service','duration','src_bytes','dst_bytes','conn_state','missed_bytes',
     'src_pkts','src_ip_bytes','dst_pkts','dst_ip_bytes']
NUM=['duration','src_bytes','dst_bytes','missed_bytes','src_pkts','src_ip_bytes','dst_pkts','dst_ip_bytes']
CAT=['proto','service','conn_state']

# ---------- TON_IoT with 11 features ----------
use=F11+['label','type']
tons=[]
for f in ['Network_dataset_1.csv','Network_dataset_12.csv']:
    tons.append(pd.read_csv(f'{U}/TON_IOT[USNW]/Processed_datasets/Processed_Network_dataset/{f}',
                            usecols=use, low_memory=False))
tons.append(pd.read_csv(f'{U}/TON_IOT[Kaggle]/train_test_network.csv', usecols=use, low_memory=False))
ton=pd.concat(tons,ignore_index=True).rename(columns={'label':'y'})
iot=pd.read_parquet('/tmp/gate1/iot23.parquet')

def clean(df):
    df=df.copy()
    for c in NUM:
        df[c]=pd.to_numeric(df[c].replace('-',np.nan),errors='coerce').fillna(0.0)
    for c in CAT:
        df[c]=df[c].astype(str).str.strip().str.lower()
    df['y']=pd.to_numeric(df['y'],errors='coerce')
    return df.dropna(subset=['y']).reset_index(drop=True)
ton=clean(ton); iot=clean(iot)

def dd(d): return d.drop_duplicates(subset=F11+['y']).reset_index(drop=True)
TON=dd(ton); IOT=dd(iot)
print(f'TON_IoT : {len(ton):,} rows -> {len(TON):,} after dedup ({100*(1-len(TON)/len(ton)):.1f}% dup) | benign {int((TON.y==0).sum()):,} ({100*(TON.y==0).mean():.2f}%)')
print(f'IoT-23  : {len(iot):,} rows -> {len(IOT):,} after dedup ({100*(1-len(IOT)/len(iot)):.1f}% dup) | benign {int((IOT.y==0).sum()):,} ({100*(IOT.y==0).mean():.2f}%)')
if len(TON)>250000: TON=TON.sample(250000,random_state=7).reset_index(drop=True)
print(f'TON_IoT sampled to {len(TON):,} | benign {int((TON.y==0).sum()):,}')
out={'n':{'TON':len(TON),'IOT':len(IOT),'TON_benign':int((TON.y==0).sum()),'IOT_benign':int((IOT.y==0).sum())}}

# ---------- shared categorical vocabulary ----------
print('\n'+'='*72); print('CATEGORICAL VOCABULARY OVERLAP (impossible with Bot-IoT)'); print('='*72)
for c in CAT:
    a=set(TON[c].unique()); b=set(IOT[c].unique())
    print(f'\n{c}:  shared={sorted(a&b)}')
    print(f'   TON-only={sorted(a-b)}\n   IoT23-only={sorted(b-a)}')
    out.setdefault('vocab',{})[c]={'shared':sorted(a&b),'ton_only':sorted(a-b),'iot_only':sorted(b-a)}

# ---------- encoding ----------
maps={c:{v:i for i,v in enumerate(sorted(set(TON[c])|set(IOT[c])))} for c in CAT}
def prep(d, cols=F11):
    X=d[cols].copy()
    for c in CAT:
        if c in cols: X[c]=X[c].map(maps[c]).fillna(-1).astype(int)
    return X.values.astype(float)

# ---------- 1. distributions ----------
print('\n'+'='*72); print('1. PER-FEATURE DISTRIBUTIONS'); print('='*72)
a_=TON.sample(min(50000,len(TON)),random_state=RS); b_=IOT.sample(min(50000,len(IOT)),random_state=RS)
rows=[]
for c in NUM:
    A,B=a_[c].values.astype(float),b_[c].values.astype(float); k=ks_2samp(A,B)
    rows.append({'feature':c,'KS':round(k.statistic,4),'TON_med':round(float(np.median(A)),2),
                 'IOT_med':round(float(np.median(B)),2)})
print(pd.DataFrame(rows).to_string(index=False)); out['ks']=rows

# ---------- 2. domain classifier ----------
print('\n'+'='*72); print('2. DOMAIN CLASSIFIER (AUC 1.0 = features fingerprint the testbed)'); print('='*72)
def dom(da,db,lab,cols=F11):
    n=min(len(da),len(db),20000)
    if n<50: print(f'\n{lab}\n  SKIPPED (n={n})'); return None
    X=np.vstack([prep(da.sample(n,random_state=RS),cols),prep(db.sample(n,random_state=RS),cols)])
    y=np.r_[np.zeros(n),np.ones(n)]
    auc=cross_val_score(RandomForestClassifier(n_estimators=200,random_state=RS,n_jobs=-1,min_samples_leaf=5),
        X,y,cv=StratifiedKFold(5,shuffle=True,random_state=RS),scoring='roc_auc',n_jobs=-1)
    print(f'\n{lab}\n  n/side={n}  AUC = {auc.mean():.4f} +/- {auc.std():.4f}')
    return {'label':lab,'n':int(n),'auc':round(float(auc.mean()),4)}
out['domain']=[x for x in [
    dom(TON,IOT,'A) all TON_IoT vs all IoT-23  [11 features]'),
    dom(TON,IOT,'B) same, but only the 6 Bot-IoT-comparable features',
        ['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']),
    dom(TON[TON.y==0],IOT[IOT.y==0],'C) CONTROL: benign only vs benign only'),
] if x]
print('\nsingle-feature domain AUC:')
n=min(len(TON),len(IOT),20000)
Xa,Xb=prep(TON.sample(n,random_state=1)),prep(IOT.sample(n,random_state=1))
X=np.vstack([Xa,Xb]); yd=np.r_[np.zeros(n),np.ones(n)]; out['single']={}
for i,c in enumerate(F11):
    auc=cross_val_score(RandomForestClassifier(n_estimators=100,random_state=1,n_jobs=-1,min_samples_leaf=5),
        X[:,[i]],yd,cv=StratifiedKFold(3,shuffle=True,random_state=1),scoring='roc_auc',n_jobs=-1).mean()
    out['single'][c]=round(float(auc),4); print(f'  {c:14s} -> {auc:.4f}')

# ---------- 3. baselines ----------
print('\n'+'='*72); print('3. TRIVIAL BASELINES'); print('='*72)
out['base']={}
for nm,y in [('IoT-23',IOT.y.values),('TON_IoT',TON.y.values)]:
    m=f1_score(y,np.ones_like(y),average='macro',zero_division=0)
    print(f'  {nm:8s} always-attack macro-F1 = {m:.4f}   (attack prevalence {100*y.mean():.2f}%)')
    out['base'][nm]=round(float(m),4)

# ---------- 4. transfer ----------
print('\n'+'='*72); print('4. TRANSFER (3 seeds, macro-F1)'); print('='*72)
XT,yT=prep(TON),TON.y.values; XI,yI=prep(IOT),IOT.y.values
models={'DecisionTree(d=8)':lambda s:DecisionTreeClassifier(max_depth=8,random_state=s,class_weight='balanced'),
        'RandomForest(120)':lambda s:RandomForestClassifier(n_estimators=120,random_state=s,n_jobs=-1,min_samples_leaf=5,class_weight='balanced')}
tsamp=TON.sample(min(150000,len(TON)),random_state=7); Xts,yts=prep(tsamp),tsamp.y.values
out['seeds']={}
for nm,mk in models.items():
    r={'same_TON':[],'cross_TON2IOT':[],'same_IOT':[],'cross_IOT2TON':[]}
    for s in (0,1,2):
        a,b,c,d=train_test_split(XT,yT,test_size=.3,random_state=s,stratify=yT)
        r['same_TON'].append(f1_score(d,mk(s).fit(a,c).predict(b),average='macro',zero_division=0))
        r['cross_TON2IOT'].append(f1_score(yI,mk(s).fit(XT,yT).predict(XI),average='macro',zero_division=0))
        a2,b2,c2,d2=train_test_split(XI,yI,test_size=.3,random_state=s,stratify=yI)
        r['same_IOT'].append(f1_score(d2,mk(s).fit(a2,c2).predict(b2),average='macro',zero_division=0))
        r['cross_IOT2TON'].append(f1_score(yts,mk(s).fit(XI,yI).predict(Xts),average='macro',zero_division=0))
    print(f'\n{nm}')
    for k,v in r.items(): print(f'  {k:16s} {np.mean(v):.4f} +/- {np.std(v):.4f}')
    print(f'  GAP TON->IoT23={np.mean(r["same_TON"])-np.mean(r["cross_TON2IOT"]):.4f}  GAP IoT23->TON={np.mean(r["same_IOT"])-np.mean(r["cross_IOT2TON"]):.4f}')
    out['seeds'][nm]={k:[round(float(np.mean(v)),4),round(float(np.std(v)),4)] for k,v in r.items()}

# ---------- 5. detail + ROC-AUC + bootstrap ----------
print('\n'+'='*72); print('5. DETAIL (RandomForest)'); print('='*72)
m=RandomForestClassifier(n_estimators=120,random_state=0,n_jobs=-1,min_samples_leaf=5,class_weight='balanced').fit(XT,yT)
yp=m.predict(XI); sc=m.predict_proba(XI)[:,1]
print('\nTON_IoT -> IoT-23'); print(classification_report(yI,yp,labels=[0,1],target_names=['benign','attack'],zero_division=0,digits=3))
print('confusion:',confusion_matrix(yI,yp,labels=[0,1]).tolist(),' ROC-AUC=%.4f'%roc_auc_score(yI,sc))
rng=np.random.default_rng(0)
bs=[f1_score(yI[i],yp[i],average='macro',zero_division=0) for i in (rng.integers(0,len(yI),len(yI)) for _ in range(1000))]
lo,hi=np.percentile(bs,[2.5,97.5]); print(f'  macro-F1={f1_score(yI,yp,average="macro",zero_division=0):.4f}  95% CI [{lo:.4f},{hi:.4f}] width {hi-lo:.4f}')
out['boot_TON2IOT']={'point':round(float(f1_score(yI,yp,average='macro',zero_division=0)),4),'lo':round(float(lo),4),'hi':round(float(hi),4),'width':round(float(hi-lo),4),'roc_auc':round(float(roc_auc_score(yI,sc)),4)}

m2=RandomForestClassifier(n_estimators=120,random_state=0,n_jobs=-1,min_samples_leaf=5,class_weight='balanced').fit(XI,yI)
yp2=m2.predict(Xts); sc2=m2.predict_proba(Xts)[:,1]
print('\nIoT-23 -> TON_IoT'); print(classification_report(yts,yp2,labels=[0,1],target_names=['benign','attack'],zero_division=0,digits=3))
print('confusion:',confusion_matrix(yts,yp2,labels=[0,1]).tolist(),' ROC-AUC=%.4f'%roc_auc_score(yts,sc2))
bs2=[f1_score(yts[i],yp2[i],average='macro',zero_division=0) for i in (rng.integers(0,len(yts),len(yts)) for _ in range(1000))]
lo2,hi2=np.percentile(bs2,[2.5,97.5]); print(f'  macro-F1={f1_score(yts,yp2,average="macro",zero_division=0):.4f}  95% CI [{lo2:.4f},{hi2:.4f}] width {hi2-lo2:.4f}')
out['boot_IOT2TON']={'point':round(float(f1_score(yts,yp2,average='macro',zero_division=0)),4),'lo':round(float(lo2),4),'hi':round(float(hi2),4),'width':round(float(hi2-lo2),4),'roc_auc':round(float(roc_auc_score(yts,sc2)),4)}
json.dump(out,open('/tmp/gate1/results_iot23.json','w'),indent=1); print('\nsaved')
