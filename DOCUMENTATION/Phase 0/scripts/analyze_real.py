import pandas as pd, numpy as np, json, warnings
from scipy.stats import ks_2samp
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import cross_val_score, StratifiedKFold, train_test_split
from sklearn.metrics import f1_score, classification_report, confusion_matrix, balanced_accuracy_score
warnings.filterwarnings('ignore')
RS=42; COLS6=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']; NUM=COLS6[1:]
def prep(d):
    X=d[COLS6].copy(); X['proto']=X['proto'].map({'tcp':0,'udp':1,'icmp':2}).fillna(3).astype(int)
    return X.values.astype(float)
def dedup(d): return d.drop_duplicates(subset=COLS6+['y']).reset_index(drop=True)

ton=pd.read_parquet('/tmp/gate1/ton.parquet'); kag=pd.read_parquet('/tmp/gate1/kag.parquet')
TONall=dedup(pd.concat([ton,kag],ignore_index=True))
TON=TONall.sample(250000,random_state=7).reset_index(drop=True)
BOT=dedup(pd.read_parquet('/tmp/gate1/bot_real.parquet'))
print(f'TON (dedup, sampled): {len(TON):,}  benign {int((TON.y==0).sum()):,} / attack {int((TON.y==1).sum()):,}')
print(f'BOT (dedup, real 5%): {len(BOT):,}  benign {int((BOT.y==0).sum()):,} / attack {int((BOT.y==1).sum()):,}')
out={'n':{'TON':len(TON),'BOT':len(BOT),'TON_benign':int((TON.y==0).sum()),'BOT_benign':int((BOT.y==0).sum())}}

print('\n'+'='*72); print('1. PER-FEATURE DISTRIBUTIONS'); print('='*72)
a_=TON.sample(50000,random_state=RS); b_=BOT.sample(50000,random_state=RS); rows=[]
for c in NUM:
    A,Bv=a_[c].values.astype(float), b_[c].values.astype(float); k=ks_2samp(A,Bv)
    rows.append({'feature':c,'KS':round(k.statistic,4),'TON_med':round(float(np.median(A)),3),
                 'BOT_med':round(float(np.median(Bv)),3),'TON_p90':round(float(np.percentile(A,90)),1),
                 'BOT_p90':round(float(np.percentile(Bv,90)),1)})
print(pd.DataFrame(rows).to_string(index=False)); out['ks']=rows
print('\nproto %:'); print(pd.DataFrame({'TON':100*TON.proto.value_counts(normalize=True),
                                         'BOT':100*BOT.proto.value_counts(normalize=True)}).fillna(0).round(2).to_string())

print('\n'+'='*72); print('2. DOMAIN CLASSIFIER'); print('='*72)
def dom(da,db,lab):
    n=min(len(da),len(db),20000)
    X=np.vstack([prep(da.sample(n,random_state=RS)),prep(db.sample(n,random_state=RS))]); y=np.r_[np.zeros(n),np.ones(n)]
    clf=RandomForestClassifier(n_estimators=200,random_state=RS,n_jobs=-1,min_samples_leaf=5)
    auc=cross_val_score(clf,X,y,cv=StratifiedKFold(5,shuffle=True,random_state=RS),scoring='roc_auc',n_jobs=-1)
    print(f'\n{lab}\n  n/side={n}  AUC = {auc.mean():.4f} +/- {auc.std():.4f}')
    return {'label':lab,'n':int(n),'auc':round(float(auc.mean()),4),'std':round(float(auc.std()),4)}
out['domain']=[]
out['domain'].append(dom(TON,BOT,'A) all TON_IoT vs all Bot-IoT (real 5%)'))
out['domain'].append(dom(pd.concat([TON[TON.type=='ddos'] if 'type' in TON else TON]),BOT[BOT.category=='DDoS'],
                         'B) CONTROL: TON ddos vs Bot-IoT DDoS'))
out['domain'].append(dom(TON[TON.type.isin(['scanning'])],BOT[BOT.category=='Reconnaissance'],
                         'C) CONTROL: TON scanning vs Bot-IoT Reconnaissance'))
out['domain'].append(dom(TON[TON.y==0],BOT[BOT.y==0],'D) CONTROL: benign only vs benign only'))
print('\nsingle-feature domain AUC:')
n=min(len(TON),len(BOT),20000); X=np.vstack([prep(TON.sample(n,random_state=1)),prep(BOT.sample(n,random_state=1))]); yd=np.r_[np.zeros(n),np.ones(n)]
out['single']={}
for i,c in enumerate(COLS6):
    auc=cross_val_score(RandomForestClassifier(n_estimators=100,random_state=1,n_jobs=-1,min_samples_leaf=5),
        X[:,[i]],yd,cv=StratifiedKFold(3,shuffle=True,random_state=1),scoring='roc_auc',n_jobs=-1).mean()
    out['single'][c]=round(float(auc),4); print(f'  {c:12s} -> {auc:.4f}')

print('\n'+'='*72); print('3. TRIVIAL BASELINES'); print('='*72)
out['base']={}
for nm,y in [('Bot-IoT',BOT.y.values),('TON_IoT',TON.y.values)]:
    m=f1_score(y,np.ones_like(y),average='macro',zero_division=0)
    rs=np.random.default_rng(0); st=rs.choice([0,1],size=len(y),p=[1-y.mean(),y.mean()])
    s=f1_score(y,st,average='macro',zero_division=0)
    print(f'  {nm:8s} always-attack macro-F1={m:.4f} | stratified-random={s:.4f} | prevalence attack={y.mean()*100:.3f}%')
    out['base'][nm]={'majority':round(float(m),4),'strat':round(float(s),4)}

print('\n'+'='*72); print('4. MULTI-SEED TRANSFER (3 seeds)'); print('='*72)
tsamp=TON.sample(150000,random_state=7); out['seeds']={}
models={'DecisionTree(d=8)':lambda s:DecisionTreeClassifier(max_depth=8,random_state=s,class_weight='balanced'),
        'RandomForest(120)':lambda s:RandomForestClassifier(n_estimators=120,random_state=s,n_jobs=-1,min_samples_leaf=5,class_weight='balanced')}
XT,yT=prep(TON),TON.y.values; XB,yB=prep(BOT),BOT.y.values
for nm,mk in models.items():
    r={'same_TON':[],'cross_TON2BOT':[],'same_BOT':[],'cross_BOT2TON':[]}
    for s in (0,1,2):
        a,b,c,d=train_test_split(XT,yT,test_size=.3,random_state=s,stratify=yT)
        r['same_TON'].append(f1_score(d,mk(s).fit(a,c).predict(b),average='macro',zero_division=0))
        r['cross_TON2BOT'].append(f1_score(yB,mk(s).fit(XT,yT).predict(XB),average='macro',zero_division=0))
        a2,b2,c2,d2=train_test_split(XB,yB,test_size=.3,random_state=s,stratify=yB)
        r['same_BOT'].append(f1_score(d2,mk(s).fit(a2,c2).predict(b2),average='macro',zero_division=0))
        r['cross_BOT2TON'].append(f1_score(tsamp.y.values,mk(s).fit(XB,yB).predict(prep(tsamp)),average='macro',zero_division=0))
    print(f'\n{nm}')
    for k,v in r.items(): print(f'  {k:16s} {np.mean(v):.4f} +/- {np.std(v):.4f}')
    print(f'  GAP TON->BOT={np.mean(r["same_TON"])-np.mean(r["cross_TON2BOT"]):.4f}  GAP BOT->TON={np.mean(r["same_BOT"])-np.mean(r["cross_BOT2TON"]):.4f}')
    out['seeds'][nm]={k:[round(float(np.mean(v)),4),round(float(np.std(v)),4)] for k,v in r.items()}

print('\n'+'='*72); print('5. DETAIL + BOOTSTRAP CI (RandomForest)'); print('='*72)
mf=RandomForestClassifier(n_estimators=120,random_state=0,n_jobs=-1,min_samples_leaf=5,class_weight='balanced').fit(XT,yT)
yp=mf.predict(XB)
print('\nTON_IoT -> Bot-IoT:')
print(classification_report(yB,yp,labels=[0,1],target_names=['benign','attack'],zero_division=0,digits=3))
print('confusion:',confusion_matrix(yB,yp,labels=[0,1]).tolist())
rng=np.random.default_rng(0); bs=[f1_score(yB[i],yp[i],average='macro',zero_division=0)
    for i in (rng.integers(0,len(yB),len(yB)) for _ in range(1000))]
lo,hi=np.percentile(bs,[2.5,97.5])
print(f'  macro-F1 = {f1_score(yB,yp,average="macro",zero_division=0):.4f}  95% CI [{lo:.4f},{hi:.4f}]  width {hi-lo:.4f}')
out['boot_TON2BOT']={'point':round(float(f1_score(yB,yp,average='macro',zero_division=0)),4),'lo':round(float(lo),4),'hi':round(float(hi),4),'width':round(float(hi-lo),4)}

mb=RandomForestClassifier(n_estimators=120,random_state=0,n_jobs=-1,min_samples_leaf=5,class_weight='balanced').fit(XB,yB)
yt2=tsamp.y.values; yp2=mb.predict(prep(tsamp))
print('\nBot-IoT -> TON_IoT:')
print(classification_report(yt2,yp2,labels=[0,1],target_names=['benign','attack'],zero_division=0,digits=3))
print('confusion:',confusion_matrix(yt2,yp2,labels=[0,1]).tolist())
bs2=[f1_score(yt2[i],yp2[i],average='macro',zero_division=0) for i in (rng.integers(0,len(yt2),len(yt2)) for _ in range(1000))]
lo2,hi2=np.percentile(bs2,[2.5,97.5])
print(f'  macro-F1 = {f1_score(yt2,yp2,average="macro",zero_division=0):.4f}  95% CI [{lo2:.4f},{hi2:.4f}]  width {hi2-lo2:.4f}')
out['boot_BOT2TON']={'point':round(float(f1_score(yt2,yp2,average='macro',zero_division=0)),4),'lo':round(float(lo2),4),'hi':round(float(hi2),4),'width':round(float(hi2-lo2),4)}
json.dump(out,open('/tmp/gate1/results_real.json','w'),indent=1); print('\nsaved results_real.json')
