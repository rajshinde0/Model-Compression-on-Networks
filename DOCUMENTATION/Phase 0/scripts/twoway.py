import pandas as pd, numpy as np, json, warnings
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import f1_score, roc_auc_score, balanced_accuracy_score, confusion_matrix
warnings.filterwarnings('ignore')
C6=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']
def prep(d):
    X=d[C6].copy(); X['proto']=X['proto'].map({'tcp':0,'udp':1,'icmp':2}).fillna(3).astype(int)
    return X.values.astype(float)
def dd(d): return d.drop_duplicates(subset=C6+['y']).reset_index(drop=True)
def base(y): return f1_score(y,np.ones_like(y),average='macro',zero_division=0)

ton=pd.concat([pd.read_parquet('/tmp/gate1/ton.parquet'),pd.read_parquet('/tmp/gate1/kag.parquet')],ignore_index=True)
bot=pd.read_parquet('/tmp/gate1/bot_real.parquet')
TON_tr=dd(ton).sample(250000,random_state=7).reset_index(drop=True)
XT,yT=prep(TON_tr),TON_tr.y.values
mk=lambda s: RandomForestClassifier(n_estimators=120,random_state=s,n_jobs=-1,min_samples_leaf=5,class_weight='balanced')
mkd=lambda s: DecisionTreeClassifier(max_depth=8,random_state=s,class_weight='balanced')

print('='*78); print('TEST 1 — TON_IoT -> Bot-IoT on a CLASS-BALANCED Bot-IoT test set'); print('='*78)
print('Rationale: 477 benign rows are enough for a balanced test set. macro-F1 on a')
print('99.99%-attack set is capped by construction; on a balanced set it is not.\n')
ben=bot[bot.y==0]
print(f'Bot-IoT benign available: {len(ben)} rows (natural, no dedup)')
out={}
for ratio in [1,2,5]:
    rows=[]
    for s in (0,1,2):
        att=bot[bot.y==1].sample(len(ben)*ratio,random_state=s)
        te=pd.concat([ben,att],ignore_index=True)
        X,y=prep(te),te.y.values
        m=mk(s).fit(XT,yT); p=m.predict(X); sc=m.predict_proba(X)[:,1]
        rows.append((f1_score(y,p,average='macro',zero_division=0),balanced_accuracy_score(y,p),roc_auc_score(y,sc),base(y)))
    a=np.array(rows)
    print(f'  benign:attack = 1:{ratio}  (n={len(ben)*(1+ratio)})   macro-F1 {a[:,0].mean():.4f} +/- {a[:,0].std():.4f}   bal-acc {a[:,1].mean():.4f}   ROC-AUC {a[:,2].mean():.4f}   baseline {a[0,3]:.4f}   {"PASS" if a[:,0].mean()>a[0,3] else "FAIL"}')
    out[f'balanced_1to{ratio}']={'f1':round(float(a[:,0].mean()),4),'bal_acc':round(float(a[:,1].mean()),4),'auc':round(float(a[:,2].mean()),4),'base':round(float(a[0,3]),4)}
te=pd.concat([ben,bot[bot.y==1].sample(len(ben),random_state=0)],ignore_index=True)
m=mk(0).fit(XT,yT)
print('\n  confusion at 1:1 (rows true 0/1, cols pred 0/1):',confusion_matrix(te.y.values,m.predict(prep(te)),labels=[0,1]).tolist())

print('\n'+'='*78); print('TEST 2 — TON_IoT -> Bot-IoT, MATCHED attack concepts only'); print('='*78)
print('TON_IoT {normal,ddos,dos,scanning}  vs  Bot-IoT {Normal,DDoS,DoS,Reconnaissance}\n')
TM=ton[ton['type'].isin(['normal','ddos','dos','scanning'])]
BM=bot[bot['category'].isin(['Normal','DDoS','DoS','Reconnaissance'])]
TM_tr=dd(TM).sample(min(250000,len(dd(TM))),random_state=7).reset_index(drop=True)
print(f'  TON_IoT train {len(TM_tr):,} (benign {int((TM_tr.y==0).sum()):,})   Bot-IoT pool {len(BM):,} (benign {int((BM.y==0).sum()):,})')
XTM,yTM=prep(TM_tr),TM_tr.y.values
benM=BM[BM.y==0]
for label,te in [('natural  ',BM.sample(300000,random_state=11)),
                 ('balanced ',pd.concat([benM,BM[BM.y==1].sample(len(benM),random_state=0)],ignore_index=True))]:
    X,y=prep(te),te.y.values
    r=[(f1_score(y,mk(s).fit(XTM,yTM).predict(X),average='macro',zero_division=0)) for s in (0,1,2)]
    auc=roc_auc_score(y,mk(0).fit(XTM,yTM).predict_proba(X)[:,1])
    print(f'  {label} n={len(te):>7,}  macro-F1 {np.mean(r):.4f} +/- {np.std(r):.4f}   ROC-AUC {auc:.4f}   baseline {base(y):.4f}   {"PASS" if np.mean(r)>base(y) else "FAIL"}')
    out['matched_'+label.strip()]={'f1':round(float(np.mean(r)),4),'auc':round(float(auc),4),'base':round(float(base(y)),4)}

print('\n'+'='*78); print('TEST 3 — is there ANY ranking signal? per-feature AUC, TON-model on Bot-IoT'); print('='*78)
te=pd.concat([ben,bot[bot.y==1].sample(len(ben)*5,random_state=0)],ignore_index=True)
X,y=prep(te),te.y.values
for i,c in enumerate(C6):
    v=X[:,i]
    try: a=roc_auc_score(y,v)
    except Exception: continue
    print(f'  {c:12s} raw-feature AUC on Bot-IoT balanced = {a:.4f}  ({"informative" if abs(a-.5)>.1 else "no signal"})')
json.dump(out,open('/tmp/gate1/results_twoway.json','w'),indent=1); print('\nsaved')
