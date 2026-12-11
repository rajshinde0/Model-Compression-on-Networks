import pandas as pd, numpy as np, json, warnings
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score, roc_auc_score, classification_report, confusion_matrix
warnings.filterwarnings('ignore')
U='/mnt/user-data/uploads/EDI/Datasets'
F11=['proto','service','duration','src_bytes','dst_bytes','conn_state','missed_bytes',
     'src_pkts','src_ip_bytes','dst_pkts','dst_ip_bytes']
NUM=['duration','src_bytes','dst_bytes','missed_bytes','src_pkts','src_ip_bytes','dst_pkts','dst_ip_bytes']
CAT=['proto','service','conn_state']

tons=[pd.read_csv(f'{U}/TON_IOT[USNW]/Processed_datasets/Processed_Network_dataset/{f}',
      usecols=F11+['label'],low_memory=False) for f in ['Network_dataset_1.csv','Network_dataset_12.csv']]
tons.append(pd.read_csv(f'{U}/TON_IOT[Kaggle]/train_test_network.csv',usecols=F11+['label'],low_memory=False))
def clean(d):
    d=d.copy()
    for c in NUM: d[c]=pd.to_numeric(d[c].replace('-',np.nan),errors='coerce').fillna(0.0)
    for c in CAT: d[c]=d[c].astype(str).str.strip().str.lower()
    d['y']=pd.to_numeric(d['y'],errors='coerce'); return d.dropna(subset=['y']).reset_index(drop=True)
ton_full=clean(pd.concat(tons,ignore_index=True).rename(columns={'label':'y'}))
iot_full=clean(pd.read_parquet('/tmp/gate1/iot23.parquet'))
maps={c:{v:i for i,v in enumerate(sorted(set(ton_full[c])|set(iot_full[c])))} for c in CAT}
def prep(d):
    X=d[F11].copy()
    for c in CAT: X[c]=X[c].map(maps[c]).fillna(-1).astype(int)
    return X.values.astype(float)
def dd(d): return d.drop_duplicates(subset=F11+['y']).reset_index(drop=True)

TON_tr=dd(ton_full).sample(250000,random_state=7).reset_index(drop=True)
IOT_tr=dd(iot_full)
TON_te_full=ton_full.sample(300000,random_state=11).reset_index(drop=True)
IOT_te_full=iot_full.sample(min(300000,len(iot_full)),random_state=11).reset_index(drop=True)
TON_te_dd=dd(ton_full).sample(150000,random_state=11).reset_index(drop=True)
IOT_te_dd=IOT_tr

print('TRAIN sets (deduplicated - prevents same-network leakage)')
print(f'  TON_IoT {len(TON_tr):>7,} rows | benign {int((TON_tr.y==0).sum()):>7,} ({100*(TON_tr.y==0).mean():.1f}%)')
print(f'  IoT-23  {len(IOT_tr):>7,} rows | benign {int((IOT_tr.y==0).sum()):>7,} ({100*(IOT_tr.y==0).mean():.1f}%)')
print('\nCROSS-NETWORK TEST sets (NATURAL distribution - no dedup; the fix)')
print(f'  TON_IoT {len(TON_te_full):>7,} rows | benign {int((TON_te_full.y==0).sum()):>7,} ({100*(TON_te_full.y==0).mean():.1f}%)')
print(f'  IoT-23  {len(IOT_te_full):>7,} rows | benign {int((IOT_te_full.y==0).sum()):>7,} ({100*(IOT_te_full.y==0).mean():.1f}%)')

def base(y): return f1_score(y,np.ones_like(y),average='macro',zero_division=0)
print(f'\nTrivial always-attack baselines: TON_IoT {base(TON_te_full.y.values):.4f} | IoT-23 (natural) {base(IOT_te_full.y.values):.4f} | IoT-23 (dedup) {base(IOT_te_dd.y.values):.4f}')

mk=lambda s: RandomForestClassifier(n_estimators=120,random_state=s,n_jobs=-1,min_samples_leaf=5,class_weight='balanced')
mkd=lambda s: DecisionTreeClassifier(max_depth=8,random_state=s,class_weight='balanced')
XT,yT=prep(TON_tr),TON_tr.y.values; XI,yI=prep(IOT_tr),IOT_tr.y.values
out={}
for name,mkf in [('RandomForest(120)',mk),('DecisionTree(d=8)',mkd)]:
    print('\n'+'='*74); print(f'MODEL: {name}'); print('='*74)
    r={}
    # same-network (dedup, split)
    a,b,c,d=train_test_split(XT,yT,test_size=.3,random_state=0,stratify=yT)
    r['same_TON']=f1_score(d,mkf(0).fit(a,c).predict(b),average='macro',zero_division=0)
    a2,b2,c2,d2=train_test_split(XI,yI,test_size=.3,random_state=0,stratify=yI)
    r['same_IOT']=f1_score(d2,mkf(0).fit(a2,c2).predict(b2),average='macro',zero_division=0)
    mT=mkf(0).fit(XT,yT); mI=mkf(0).fit(XI,yI)
    for tag,mdl,te in [('TON2IOT_natural',mT,IOT_te_full),('TON2IOT_dedup',mT,IOT_te_dd),
                       ('IOT2TON_natural',mI,TON_te_full),('IOT2TON_dedup',mI,TON_te_dd)]:
        X,y=prep(te),te.y.values; p=mdl.predict(X); s=mdl.predict_proba(X)[:,1]
        r[tag]=f1_score(y,p,average='macro',zero_division=0); r[tag+'_auc']=roc_auc_score(y,s)
    print(f"  same-network TON_IoT        macro-F1 = {r['same_TON']:.4f}")
    print(f"  same-network IoT-23         macro-F1 = {r['same_IOT']:.4f}")
    print(f"  TON->IoT23  NATURAL target  macro-F1 = {r['TON2IOT_natural']:.4f}  ROC-AUC = {r['TON2IOT_natural_auc']:.4f}   (baseline {base(IOT_te_full.y.values):.4f})")
    print(f"  TON->IoT23  dedup target    macro-F1 = {r['TON2IOT_dedup']:.4f}  ROC-AUC = {r['TON2IOT_dedup_auc']:.4f}   (baseline {base(IOT_te_dd.y.values):.4f})")
    print(f"  IoT23->TON  NATURAL target  macro-F1 = {r['IOT2TON_natural']:.4f}  ROC-AUC = {r['IOT2TON_natural_auc']:.4f}   (baseline {base(TON_te_full.y.values):.4f})")
    print(f"  IoT23->TON  dedup target    macro-F1 = {r['IOT2TON_dedup']:.4f}  ROC-AUC = {r['IOT2TON_dedup_auc']:.4f}   (baseline {base(TON_te_dd.y.values):.4f})")
    out[name]={k:round(float(v),4) for k,v in r.items()}

print('\n'+'='*74); print('WHY THE RANKING INVERTS - conn_state x label, both datasets'); print('='*74)
for nm,d in [('TON_IoT',ton_full),('IoT-23',iot_full)]:
    t=pd.crosstab(d['conn_state'],d['y'],normalize='index')*100
    cnt=d['conn_state'].value_counts()
    t['n']=cnt; t=t.sort_values('n',ascending=False).head(6)
    t.columns=['%benign','%attack','n'] if t.shape[1]==3 else t.columns
    print(f'\n{nm}:'); print(t.round(1).to_string())
json.dump(out,open('/tmp/gate1/results_fixed.json','w'),indent=1); print('\nsaved')
