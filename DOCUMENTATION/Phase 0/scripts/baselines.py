import pandas as pd, numpy as np, json, warnings
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import cross_val_score, StratifiedKFold, train_test_split
from sklearn.metrics import f1_score
warnings.filterwarnings('ignore')
COLS6 = ['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']; NUM = COLS6[1:]
ton = pd.read_parquet('/tmp/gate1/ton.parquet'); kag = pd.read_parquet('/tmp/gate1/kag.parquet'); bot = pd.read_parquet('/tmp/gate1/bot.parquet')
def prep(df):
    X = df[COLS6].copy(); X['proto'] = X['proto'].map({'tcp':0,'udp':1,'icmp':2}).fillna(3).astype(int)
    return X.values.astype(float)
def dedup(d): return d.drop_duplicates(subset=COLS6+['y']).reset_index(drop=True)
TON = dedup(pd.concat([ton,kag],ignore_index=True)).sample(250000, random_state=7).reset_index(drop=True); BOT = dedup(bot)
out={}

print('='*70); print('4. TRIVIAL BASELINES — what does "better than random" actually mean here?'); print('='*70)
for nm, y in [('Bot-IoT test set (n=%d)'%len(BOT), BOT['y'].values),
              ('TON_IoT test set (n=200k sample)', TON.sample(200000,random_state=42)['y'].values)]:
    maj = np.full_like(y, 1)
    rs = np.random.default_rng(0); coin = rs.integers(0,2,len(y))
    strat = rs.choice([0,1], size=len(y), p=[1-y.mean(), y.mean()])
    print(f'\n{nm}   (benign {int((y==0).sum())} / attack {int((y==1).sum())})')
    print(f'  always-predict-ATTACK  macro-F1 = {f1_score(y,maj,average="macro",zero_division=0):.4f}')
    print(f'  coin-flip 50/50        macro-F1 = {f1_score(y,coin,average="macro",zero_division=0):.4f}')
    print(f'  stratified-random      macro-F1 = {f1_score(y,strat,average="macro",zero_division=0):.4f}')
    out[nm]={'majority':round(float(f1_score(y,maj,average="macro",zero_division=0)),4),
             'coin':round(float(f1_score(y,coin,average="macro",zero_division=0)),4),
             'strat':round(float(f1_score(y,strat,average="macro",zero_division=0)),4)}

print('\n'+'='*70); print('5. MULTI-SEED TRANSFER (5 seeds, mean +/- std macro-F1)'); print('='*70)
def run(mk, seeds=(0,1,2)):
    r={'same_TON':[],'cross_TON2BOT':[],'same_BOT':[],'cross_BOT2TON':[]}
    tsamp = TON.sample(150000, random_state=7)
    for s in seeds:
        Xtr,Xte,ytr,yte = train_test_split(prep(TON),TON['y'].values,test_size=.3,random_state=s,stratify=TON['y'])
        m=mk(s).fit(Xtr,ytr); r['same_TON'].append(f1_score(yte,m.predict(Xte),average='macro',zero_division=0))
        mf=mk(s).fit(prep(TON),TON['y'].values); r['cross_TON2BOT'].append(f1_score(BOT['y'].values,mf.predict(prep(BOT)),average='macro',zero_division=0))
        X2,Xe2,y2,ye2 = train_test_split(prep(BOT),BOT['y'].values,test_size=.3,random_state=s,stratify=BOT['y'])
        m2=mk(s).fit(X2,y2); r['same_BOT'].append(f1_score(ye2,m2.predict(Xe2),average='macro',zero_division=0))
        m2f=mk(s).fit(prep(BOT),BOT['y'].values); r['cross_BOT2TON'].append(f1_score(tsamp['y'].values,m2f.predict(prep(tsamp)),average='macro',zero_division=0))
    return {k:(float(np.mean(v)),float(np.std(v))) for k,v in r.items()}
models={'DecisionTree(d=8)':lambda s: DecisionTreeClassifier(max_depth=8,random_state=s,class_weight='balanced'),
        'RandomForest(200)':lambda s: RandomForestClassifier(n_estimators=120,random_state=s,n_jobs=-1,min_samples_leaf=5,class_weight='balanced')}
out['seeds']={}
for nm,mk in models.items():
    r=run(mk); out['seeds'][nm]={k:[round(a,4),round(b,4)] for k,(a,b) in r.items()}
    print(f'\n{nm}')
    for k,(a,b) in r.items(): print(f'  {k:16s} macro-F1 = {a:.4f} +/- {b:.4f}')
    print(f'  GAP TON->BOT = {r["same_TON"][0]-r["cross_TON2BOT"][0]:.4f}   GAP BOT->TON = {r["same_BOT"][0]-r["cross_BOT2TON"][0]:.4f}')

print('\n'+'='*70); print('6. SINGLE-FEATURE DOMAIN AUC — which feature carries the testbed fingerprint?'); print('='*70)
n=min(len(TON),len(BOT),20000); A=TON.sample(n,random_state=1); B=BOT.sample(n,random_state=1)
XA,XB=prep(A),prep(B); X=np.vstack([XA,XB]); yd=np.r_[np.zeros(n),np.ones(n)]
out['single']={}
for i,c in enumerate(COLS6):
    auc=cross_val_score(RandomForestClassifier(n_estimators=100,random_state=1,n_jobs=-1,min_samples_leaf=5),
        X[:,[i]],yd,cv=StratifiedKFold(3,shuffle=True,random_state=1),scoring='roc_auc',n_jobs=-1).mean()
    out['single'][c]=round(float(auc),4); print(f'  {c:12s} alone -> domain AUC = {auc:.4f}')

json.dump(out,open('/tmp/gate1/baselines.json','w'),indent=1); print('\nsaved')
