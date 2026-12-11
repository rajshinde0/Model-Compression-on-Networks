import pandas as pd, numpy as np, json, warnings
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.metrics import f1_score, roc_auc_score, classification_report, confusion_matrix
warnings.filterwarnings('ignore')
U='/mnt/user-data/uploads/EDI/Datasets'
F7=['proto','service','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']
F6=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']
NUM=['duration','src_bytes','dst_bytes','src_pkts','dst_pkts']
CAT=['proto','service']

# ---------- TON_IoT ----------
use=F7+['label','type']
tons=[pd.read_csv(f'{U}/TON_IOT[USNW]/Processed_datasets/Processed_Network_dataset/{f}',usecols=use,low_memory=False)
      for f in ['Network_dataset_1.csv','Network_dataset_12.csv']]
tons.append(pd.read_csv(f'{U}/TON_IOT[Kaggle]/train_test_network.csv',usecols=use,low_memory=False))
ton=pd.concat(tons,ignore_index=True).rename(columns={'label':'y'})

# ---------- UNSW-NB15 ----------
un=pd.concat([pd.read_csv(f'{U}/UNSW_NB15/UNSW_NB15_{s}-set.csv',low_memory=False) for s in ('training','testing')],ignore_index=True)
un=un.rename(columns={'dur':'duration','sbytes':'src_bytes','dbytes':'dst_bytes','spkts':'src_pkts','dpkts':'dst_pkts','label':'y'})
un=un[F7+['y','attack_cat']]

def clean(d):
    d=d.copy()
    for c in NUM: d[c]=pd.to_numeric(d[c].replace('-',np.nan),errors='coerce').fillna(0.0)
    for c in CAT: d[c]=d[c].astype(str).str.strip().str.lower()
    d['y']=pd.to_numeric(d['y'],errors='coerce'); return d.dropna(subset=['y']).reset_index(drop=True)
ton=clean(ton); un=clean(un)
print(f'TON_IoT     {len(ton):>9,} rows | benign {int((ton.y==0).sum()):>8,} ({100*(ton.y==0).mean():.2f}%)')
print(f'UNSW-NB15   {len(un):>9,} rows | benign {int((un.y==0).sum()):>8,} ({100*(un.y==0).mean():.2f}%)')
print('\n!! NOTE: these are the curated training/testing SPLIT files (36% normal), not the')
print('   natural 2.54M-row release (87% normal). Class balance is a stated limitation.\n')
print('UNSW attack_cat:',un['attack_cat'].value_counts().to_dict() if 'attack_cat' in un else '-')

print('\n'+'='*80); print('SCREEN 1 — CONCEPT SHIFT. Per-feature AUC in each dataset independently.'); print('='*80)
print('If a feature predicts "attack" in one dataset and "benign" in the other, transfer inverts.')
print('AUC > 0.5 = higher value means attack.  AUC < 0.5 = higher value means benign.\n')
rows=[]
ts=ton.sample(200000,random_state=1); us=un.sample(min(200000,len(un)),random_state=1)
for c in NUM+['proto','service']:
    def auc_of(d):
        v=d[c]
        if c in CAT:
            m=d.groupby(c)['y'].mean(); v=d[c].map(m)
        return roc_auc_score(d.y.values, v.astype(float).values)
    a,b=auc_of(ts),auc_of(us)
    inv = (a-0.5)*(b-0.5) < 0 and min(abs(a-.5),abs(b-.5))>0.05
    rows.append({'feature':c,'TON_AUC':round(a,4),'UNSW_AUC':round(b,4),
                 'direction':'OPPOSITE' if inv else 'same'})
scr=pd.DataFrame(rows); print(scr.to_string(index=False))
nopp=(scr.direction=='OPPOSITE').sum()
print(f'\n  features pointing OPPOSITE ways: {nopp} / {len(scr)}')
print(f'  (for reference, TON_IoT vs IoT-23 inverted on conn_state, SF/REJ/OTH/S3 — 4 of 6 states)')

maps={c:{v:i for i,v in enumerate(sorted(set(ton[c])|set(un[c])))} for c in CAT}
def mkprep(cols):
    def p(d):
        X=d[cols].copy()
        for c in CAT:
            if c in cols: X[c]=X[c].map(maps[c]).fillna(-1).astype(int)
        return X.values.astype(float)
    return p
def base(y): return f1_score(y,np.ones_like(y),average='macro',zero_division=0)

print('\n'+'='*80); print('SCREEN 2 — DOMAIN CLASSIFIER'); print('='*80)
prep=mkprep(F7)
n=min(len(ton),len(un),20000)
X=np.vstack([prep(ton.sample(n,random_state=42)),prep(un.sample(n,random_state=42))]); yd=np.r_[np.zeros(n),np.ones(n)]
auc=cross_val_score(RandomForestClassifier(n_estimators=200,random_state=42,n_jobs=-1,min_samples_leaf=5),
    X,yd,cv=StratifiedKFold(5,shuffle=True,random_state=42),scoring='roc_auc',n_jobs=-1)
print(f'  TON_IoT vs UNSW-NB15, 7 features, n/side={n}:  AUC = {auc.mean():.4f} +/- {auc.std():.4f}')
print(f'  (TON vs Bot-IoT was 0.9999 | TON vs IoT-23 was 0.9993)')

print('\n'+'='*80); print('TRANSFER — both directions, natural targets, 3 seeds'); print('='*80)
out={'screen':rows,'domain_auc':round(float(auc.mean()),4)}
def dd(d,cols): return d.drop_duplicates(subset=cols+['y']).reset_index(drop=True)
for setname,cols in [('7 features (incl. service)',F7),('6 features (Bot-IoT-comparable)',F6)]:
    prep=mkprep(cols)
    T_tr=dd(ton,cols).sample(min(250000,len(dd(ton,cols))),random_state=7).reset_index(drop=True)
    U_tr=dd(un,cols)
    T_te=ton.sample(300000,random_state=11).reset_index(drop=True)
    U_te=un.sample(min(300000,len(un)),random_state=11).reset_index(drop=True)
    XT,yT,XU,yU=prep(T_tr),T_tr.y.values,prep(U_tr),U_tr.y.values
    Xt,yt,Xu,yu=prep(T_te),T_te.y.values,prep(U_te),U_te.y.values
    print(f'\n--- {setname} ---')
    print(f'    train: TON {len(T_tr):,} (dup {100*(1-len(dd(ton,cols))/len(ton)):.0f}%) | UNSW {len(U_tr):,} (dup {100*(1-len(U_tr)/len(un)):.0f}%)')
    print(f'    test : TON {len(T_te):,} benign {int((T_te.y==0).sum()):,} | UNSW {len(U_te):,} benign {int((U_te.y==0).sum()):,}')
    print(f'    baselines: TON {base(yt):.4f}   UNSW {base(yu):.4f}')
    for nm,mkf in [('RandomForest(120)',lambda s:RandomForestClassifier(n_estimators=120,random_state=s,n_jobs=-1,min_samples_leaf=5,class_weight='balanced')),
                   ('DecisionTree(d=8)',lambda s:DecisionTreeClassifier(max_depth=8,random_state=s,class_weight='balanced'))]:
        r={'same_TON':[],'same_UNSW':[],'T2U':[],'U2T':[]}; au={'T2U':[],'U2T':[]}
        for s in (0,1,2):
            a,b,c,d=train_test_split(XT,yT,test_size=.3,random_state=s,stratify=yT)
            r['same_TON'].append(f1_score(d,mkf(s).fit(a,c).predict(b),average='macro',zero_division=0))
            a2,b2,c2,d2=train_test_split(XU,yU,test_size=.3,random_state=s,stratify=yU)
            r['same_UNSW'].append(f1_score(d2,mkf(s).fit(a2,c2).predict(b2),average='macro',zero_division=0))
            mT=mkf(s).fit(XT,yT); mU=mkf(s).fit(XU,yU)
            r['T2U'].append(f1_score(yu,mT.predict(Xu),average='macro',zero_division=0)); au['T2U'].append(roc_auc_score(yu,mT.predict_proba(Xu)[:,1]))
            r['U2T'].append(f1_score(yt,mU.predict(Xt),average='macro',zero_division=0)); au['U2T'].append(roc_auc_score(yt,mU.predict_proba(Xt)[:,1]))
        print(f'  {nm}')
        print(f'     same-network TON_IoT       {np.mean(r["same_TON"]):.4f} +/- {np.std(r["same_TON"]):.4f}')
        print(f'     same-network UNSW-NB15     {np.mean(r["same_UNSW"]):.4f} +/- {np.std(r["same_UNSW"]):.4f}')
        print(f'     TON -> UNSW                {np.mean(r["T2U"]):.4f} +/- {np.std(r["T2U"]):.4f}   ROC-AUC {np.mean(au["T2U"]):.4f}   baseline {base(yu):.4f}   {"PASS" if np.mean(r["T2U"])>base(yu) else "FAIL"}')
        print(f'     UNSW -> TON                {np.mean(r["U2T"]):.4f} +/- {np.std(r["U2T"]):.4f}   ROC-AUC {np.mean(au["U2T"]):.4f}   baseline {base(yt):.4f}   {"PASS" if np.mean(r["U2T"])>base(yt) else "FAIL"}')
        out[f'{setname}|{nm}']={k:[round(float(np.mean(v)),4),round(float(np.std(v)),4)] for k,v in r.items()}
        out[f'{setname}|{nm}']['auc']={k:round(float(np.mean(v)),4) for k,v in au.items()}
json.dump(out,open('/tmp/gate1/results_unsw.json','w'),indent=1); print('\nsaved')
