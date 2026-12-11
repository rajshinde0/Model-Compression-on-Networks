import pandas as pd, numpy as np, json, warnings
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score, roc_auc_score, classification_report, confusion_matrix
warnings.filterwarnings('ignore')
C6=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']
def prep(d):
    X=d[C6].copy(); X['proto']=X['proto'].map({'tcp':0,'udp':1,'icmp':2}).fillna(3).astype(int)
    return X.values.astype(float)
def dd(d): return d.drop_duplicates(subset=C6+['y']).reset_index(drop=True)
def base(y): return f1_score(y,np.ones_like(y),average='macro',zero_division=0)

ton=pd.read_parquet('/tmp/gate1/ton.parquet'); kag=pd.read_parquet('/tmp/gate1/kag.parquet')
TON_full=pd.concat([ton,kag],ignore_index=True)
BOT_full=pd.read_parquet('/tmp/gate1/bot_real.parquet')

TON_tr=dd(TON_full).sample(250000,random_state=7).reset_index(drop=True)
BOT_tr=dd(BOT_full)
TON_te=TON_full.sample(300000,random_state=11).reset_index(drop=True)          # NATURAL
BOT_te=BOT_full.sample(300000,random_state=11).reset_index(drop=True)          # NATURAL
TON_te_dd=dd(TON_full).sample(150000,random_state=11).reset_index(drop=True)   # old protocol
BOT_te_dd=BOT_tr                                                               # old protocol

print('TRAIN (deduplicated)')
print(f'  TON_IoT {len(TON_tr):>8,} | benign {int((TON_tr.y==0).sum()):>7,} ({100*(TON_tr.y==0).mean():.2f}%)')
print(f'  Bot-IoT {len(BOT_tr):>8,} | benign {int((BOT_tr.y==0).sum()):>7,} ({100*(BOT_tr.y==0).mean():.3f}%)')
print('\nCROSS-NETWORK TEST — NATURAL distribution (the fix)')
print(f'  TON_IoT {len(TON_te):>8,} | benign {int((TON_te.y==0).sum()):>7,} ({100*(TON_te.y==0).mean():.2f}%)')
print(f'  Bot-IoT {len(BOT_te):>8,} | benign {int((BOT_te.y==0).sum()):>7,} ({100*(BOT_te.y==0).mean():.3f}%)')
print(f'\nTrivial always-attack baselines: TON natural {base(TON_te.y.values):.4f} | TON dedup {base(TON_te_dd.y.values):.4f} | BOT natural {base(BOT_te.y.values):.4f} | BOT dedup {base(BOT_te_dd.y.values):.4f}')

XT,yT=prep(TON_tr),TON_tr.y.values; XB,yB=prep(BOT_tr),BOT_tr.y.values
mkrf=lambda s: RandomForestClassifier(n_estimators=120,random_state=s,n_jobs=-1,min_samples_leaf=5,class_weight='balanced')
mkdt=lambda s: DecisionTreeClassifier(max_depth=8,random_state=s,class_weight='balanced')
out={}
for name,mkf in [('RandomForest(120)',mkrf),('DecisionTree(d=8)',mkdt)]:
    print('\n'+'='*78); print(f'MODEL: {name}   (3 seeds, mean +/- std)'); print('='*78)
    r={k:[] for k in ['same_TON','same_BOT','TON2BOT_nat','TON2BOT_dd','BOT2TON_nat','BOT2TON_dd']}
    aucs={'TON2BOT_nat':[],'BOT2TON_nat':[]}
    for s in (0,1,2):
        a,b,c,d=train_test_split(XT,yT,test_size=.3,random_state=s,stratify=yT)
        r['same_TON'].append(f1_score(d,mkf(s).fit(a,c).predict(b),average='macro',zero_division=0))
        a2,b2,c2,d2=train_test_split(XB,yB,test_size=.3,random_state=s,stratify=yB)
        r['same_BOT'].append(f1_score(d2,mkf(s).fit(a2,c2).predict(b2),average='macro',zero_division=0))
        mT=mkf(s).fit(XT,yT); mB=mkf(s).fit(XB,yB)
        for tag,mdl,te in [('TON2BOT_nat',mT,BOT_te),('TON2BOT_dd',mT,BOT_te_dd),
                           ('BOT2TON_nat',mB,TON_te),('BOT2TON_dd',mB,TON_te_dd)]:
            X,y=prep(te),te.y.values
            r[tag].append(f1_score(y,mdl.predict(X),average='macro',zero_division=0))
            if tag in aucs: aucs[tag].append(roc_auc_score(y,mdl.predict_proba(X)[:,1]))
    def ms(k): return f'{np.mean(r[k]):.4f} +/- {np.std(r[k]):.4f}'
    print(f'  same-network TON_IoT              {ms("same_TON")}')
    print(f'  same-network Bot-IoT              {ms("same_BOT")}')
    print(f'  TON->Bot  NATURAL target          {ms("TON2BOT_nat")}   ROC-AUC {np.mean(aucs["TON2BOT_nat"]):.4f}   baseline {base(BOT_te.y.values):.4f}')
    print(f'  TON->Bot  dedup target (OLD)      {ms("TON2BOT_dd")}   baseline {base(BOT_te_dd.y.values):.4f}')
    print(f'  Bot->TON  NATURAL target  <<<<    {ms("BOT2TON_nat")}   ROC-AUC {np.mean(aucs["BOT2TON_nat"]):.4f}   baseline {base(TON_te.y.values):.4f}')
    print(f'  Bot->TON  dedup target (OLD)      {ms("BOT2TON_dd")}   baseline {base(TON_te_dd.y.values):.4f}')
    out[name]={k:[round(float(np.mean(v)),4),round(float(np.std(v)),4)] for k,v in r.items()}
    out[name]['auc']={k:round(float(np.mean(v)),4) for k,v in aucs.items()}

print('\n'+'='*78); print('DETAIL + BOOTSTRAP — Bot-IoT -> TON_IoT, NATURAL target (the load-bearing result)'); print('='*78)
mB=mkrf(0).fit(XB,yB); X,y=prep(TON_te),TON_te.y.values; yp=mB.predict(X); sc=mB.predict_proba(X)[:,1]
print(classification_report(y,yp,labels=[0,1],target_names=['benign','attack'],zero_division=0,digits=3))
print('confusion:',confusion_matrix(y,yp,labels=[0,1]).tolist())
rng=np.random.default_rng(0)
bs=[f1_score(y[i],yp[i],average='macro',zero_division=0) for i in (rng.integers(0,len(y),len(y)) for _ in range(1000))]
lo,hi=np.percentile(bs,[2.5,97.5])
pt=f1_score(y,yp,average='macro',zero_division=0)
bestT=max(((f1_score(y,(sc>=t).astype(int),average='macro',zero_division=0),t) for t in np.arange(.02,1,.02)))
bestI=max(((f1_score(y,(sc< t).astype(int),average='macro',zero_division=0),t) for t in np.arange(.02,1,.02)))
print(f'\n  macro-F1 = {pt:.4f}   95% CI [{lo:.4f}, {hi:.4f}]  width {hi-lo:.4f}')
print(f'  ROC-AUC  = {roc_auc_score(y,sc):.4f}')
print(f'  baseline = {base(y):.4f}   |   oracle-threshold {bestT[0]:.4f} (t={bestT[1]:.2f})   oracle-INVERTED {bestI[0]:.4f}')
out['headline']={'macro_f1':round(float(pt),4),'lo':round(float(lo),4),'hi':round(float(hi),4),
                 'ci_width':round(float(hi-lo),4),'roc_auc':round(float(roc_auc_score(y,sc)),4),
                 'baseline':round(float(base(y)),4),'oracle':round(float(bestT[0]),4),'oracle_inv':round(float(bestI[0]),4)}
json.dump(out,open('/tmp/gate1/results_bot_fixed.json','w'),indent=1); print('\nsaved')
