import pandas as pd, numpy as np, json, warnings
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score, roc_auc_score, confusion_matrix
warnings.filterwarnings('ignore')
U='/mnt/user-data/uploads/EDI/Datasets'
F11=['proto','service','duration','src_bytes','dst_bytes','conn_state','missed_bytes',
     'src_pkts','src_ip_bytes','dst_pkts','dst_ip_bytes']
NUM=['duration','src_bytes','dst_bytes','missed_bytes','src_pkts','src_ip_bytes','dst_pkts','dst_ip_bytes']
CAT=['proto','service','conn_state']

tons=[pd.read_csv(f'{U}/TON_IOT[USNW]/Processed_datasets/Processed_Network_dataset/{f}',
      usecols=F11+['label','type'],low_memory=False) for f in ['Network_dataset_1.csv','Network_dataset_12.csv']]
tons.append(pd.read_csv(f'{U}/TON_IOT[Kaggle]/train_test_network.csv',usecols=F11+['label','type'],low_memory=False))
def clean(d):
    d=d.copy()
    for c in NUM: d[c]=pd.to_numeric(d[c].replace('-',np.nan),errors='coerce').fillna(0.0)
    for c in CAT: d[c]=d[c].astype(str).str.strip().str.lower()
    d['y']=pd.to_numeric(d['y'],errors='coerce'); return d.dropna(subset=['y']).reset_index(drop=True)
ton=clean(pd.concat(tons,ignore_index=True).rename(columns={'label':'y'}))
iot=clean(pd.read_parquet('/tmp/gate1/iot23.parquet'))
iot['dl']=iot['detailed-label'].astype(str)

# ---- matched concept subsets ----
TON_M=ton[ton['type'].isin(['normal','ddos','scanning'])].reset_index(drop=True)
IOT_M=iot[(iot.y==0)|(iot.dl.isin(['DDoS','PartOfAHorizontalPortScan']))].reset_index(drop=True)
print('MATCHED SUBSETS  {normal/benign, DDoS, scanning}')
print(f'  TON_IoT {len(TON_M):>9,} | benign {int((TON_M.y==0).sum()):>8,} ({100*(TON_M.y==0).mean():.1f}%)  types={TON_M["type"].value_counts().to_dict()}')
print(f'  IoT-23  {len(IOT_M):>9,} | benign {int((IOT_M.y==0).sum()):>8,} ({100*(IOT_M.y==0).mean():.1f}%)  labels={IOT_M["dl"].value_counts().head(3).to_dict()}')

print('\n'+'='*76); print('DIAGNOSTIC — conn_state x label, MATCHED subsets only'); print('='*76)
tab=[]
for cs in ['s0','sf','rej','oth','s1','s3','rstos0']:
    a=TON_M[TON_M.conn_state==cs]; b=IOT_M[IOT_M.conn_state==cs]
    if len(a)<200 or len(b)<200: continue
    pa,pb=100*a.y.mean(),100*b.y.mean()
    tab.append({'conn_state':cs.upper(),'TON_%attack':round(pa,1),'IoT23_%attack':round(pb,1),
                'TON_n':len(a),'IoT23_n':len(b),'verdict':'agrees' if abs(pa-pb)<25 else 'INVERTED'})
print(pd.DataFrame(tab).to_string(index=False))

maps={c:{v:i for i,v in enumerate(sorted(set(ton[c])|set(iot[c])))} for c in CAT}
def prep(d):
    X=d[F11].copy()
    for c in CAT: X[c]=X[c].map(maps[c]).fillna(-1).astype(int)
    return X.values.astype(float)
def dd(d): return d.drop_duplicates(subset=F11+['y']).reset_index(drop=True)
def base(y): return f1_score(y,np.ones_like(y),average='macro',zero_division=0)

TON_tr=dd(TON_M).sample(min(250000,len(dd(TON_M))),random_state=7).reset_index(drop=True)
IOT_tr=dd(IOT_M)
TON_te=TON_M.sample(min(300000,len(TON_M)),random_state=11).reset_index(drop=True)
IOT_te=IOT_M.sample(min(300000,len(IOT_M)),random_state=11).reset_index(drop=True)
print(f'\ntrain: TON {len(TON_tr):,} (benign {int((TON_tr.y==0).sum()):,}) | IoT-23 {len(IOT_tr):,} (benign {int((IOT_tr.y==0).sum()):,})')
print(f'test : TON {len(TON_te):,} (benign {int((TON_te.y==0).sum()):,}) | IoT-23 {len(IOT_te):,} (benign {int((IOT_te.y==0).sum()):,})')

print('\n'+'='*76); print('MATCHED-CONCEPT TRANSFER (natural targets, 3 seeds)'); print('='*76)
XT,yT=prep(TON_tr),TON_tr.y.values; XI,yI=prep(IOT_tr),IOT_tr.y.values
out={}
for nm,mkf in [('RandomForest(120)',lambda s:RandomForestClassifier(n_estimators=120,random_state=s,n_jobs=-1,min_samples_leaf=5,class_weight='balanced')),
               ('DecisionTree(d=8)',lambda s:DecisionTreeClassifier(max_depth=8,random_state=s,class_weight='balanced'))]:
    r={k:[] for k in ['same_TON','same_IOT','T2I','I2T']}; au={'T2I':[],'I2T':[]}
    for s in (0,1,2):
        a,b,c,d=train_test_split(XT,yT,test_size=.3,random_state=s,stratify=yT)
        r['same_TON'].append(f1_score(d,mkf(s).fit(a,c).predict(b),average='macro',zero_division=0))
        a2,b2,c2,d2=train_test_split(XI,yI,test_size=.3,random_state=s,stratify=yI)
        r['same_IOT'].append(f1_score(d2,mkf(s).fit(a2,c2).predict(b2),average='macro',zero_division=0))
        mT=mkf(s).fit(XT,yT); mI=mkf(s).fit(XI,yI)
        Xi,yi=prep(IOT_te),IOT_te.y.values; Xt,yt=prep(TON_te),TON_te.y.values
        r['T2I'].append(f1_score(yi,mT.predict(Xi),average='macro',zero_division=0)); au['T2I'].append(roc_auc_score(yi,mT.predict_proba(Xi)[:,1]))
        r['I2T'].append(f1_score(yt,mI.predict(Xt),average='macro',zero_division=0)); au['I2T'].append(roc_auc_score(yt,mI.predict_proba(Xt)[:,1]))
    print(f'\n{nm}')
    print(f'  same-network TON_IoT        {np.mean(r["same_TON"]):.4f} +/- {np.std(r["same_TON"]):.4f}')
    print(f'  same-network IoT-23         {np.mean(r["same_IOT"]):.4f} +/- {np.std(r["same_IOT"]):.4f}')
    print(f'  TON -> IoT-23   MATCHED     {np.mean(r["T2I"]):.4f} +/- {np.std(r["T2I"]):.4f}   ROC-AUC {np.mean(au["T2I"]):.4f}   baseline {base(IOT_te.y.values):.4f}   {"PASS" if np.mean(r["T2I"])>base(IOT_te.y.values) else "FAIL"}')
    print(f'  IoT-23 -> TON   MATCHED     {np.mean(r["I2T"]):.4f} +/- {np.std(r["I2T"]):.4f}   ROC-AUC {np.mean(au["I2T"]):.4f}   baseline {base(TON_te.y.values):.4f}   {"PASS" if np.mean(r["I2T"])>base(TON_te.y.values) else "FAIL"}')
    out[nm]={k:[round(float(np.mean(v)),4),round(float(np.std(v)),4)] for k,v in r.items()}
    out[nm]['auc']={k:round(float(np.mean(v)),4) for k,v in au.items()}
out['baselines']={'IOT':round(float(base(IOT_te.y.values)),4),'TON':round(float(base(TON_te.y.values)),4)}
json.dump(out,open('/tmp/gate1/results_matched.json','w'),indent=1); print('\nsaved')
