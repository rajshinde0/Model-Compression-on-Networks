"""Disambiguator: is the NN's weaker transfer a TRANSFER property, or is the NN just a weaker model?
Compare same-network held-out performance, NN vs RF, on identical splits."""
import pandas as pd,numpy as np,json,warnings,time
from sklearn.neural_network import MLPClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score,roc_auc_score
warnings.filterwarnings('ignore')
F6=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']; NUM=F6[1:]
PROTOS=['tcp','udp','icmp']; PM={'tcp':0,'udp':1,'icmp':2}
def featurize(d):
    P=np.stack([(d['proto'].values==p).astype(float) for p in PROTOS]+
               [(~d['proto'].isin(PROTOS)).values.astype(float)],axis=1)
    return np.hstack([P,np.log1p(np.clip(d[NUM].values.astype(float),0,None))])
def treeprep(d):
    X=d[F6].copy(); X['proto']=X['proto'].map(PM).fillna(3).astype(int); return X.values.astype(float)
def balance(X,y,seed):
    rng=np.random.default_rng(seed); i0,i1=np.where(y==0)[0],np.where(y==1)[0]
    if len(i0)==0 or len(i1)==0: return X,y
    lo,hi=(i0,i1) if len(i0)<len(i1) else (i1,i0)
    idx=np.concatenate([i0,i1,rng.choice(lo,size=len(hi)-len(lo),replace=True)]); rng.shuffle(idx)
    return X[idx],y[idx]
def base(y): return max(f1_score(y,np.ones_like(y),average='macro',zero_division=0),
                        f1_score(y,np.zeros_like(y),average='macro',zero_division=0))
NAMES=['TON_IoT','Bot-IoT','IoT-23','UNSW-NB15','NF-ToN-IoT','NF-BoT-IoT','NF-UNSW','NF-CIC2018']
print('SAME-NETWORK held-out (Rule 3a: dedup then split, 80/20, seed 11), 3 seeds')
print(f'{"dataset":<13}{"RF_F1":>9}{"RF_ROC":>9}{"NN_F1":>9}{"NN_std":>9}{"NN_ROC":>9}{"base":>9}   read')
out=[]
for k in NAMES:
    d=pd.read_parquet(f'/tmp/p2/frozen/source_{k}.parquet')   # already deduped (Rule 3a)
    y=d.y.values.astype(int)
    if len(np.unique(y))<2: print(f'{k:<13} single-class source pool — skipped'); continue
    itr,ite=train_test_split(np.arange(len(d)),test_size=0.2,random_state=11,stratify=y)
    Xt,Xe=featurize(d.iloc[itr]),featurize(d.iloc[ite]); Tt,Te=treeprep(d.iloc[itr]),treeprep(d.iloc[ite])
    yt,ye=y[itr],y[ite]; bl=base(ye)
    r=RandomForestClassifier(n_estimators=60,random_state=0,n_jobs=-1,min_samples_leaf=5,
                             class_weight='balanced').fit(Tt,yt)
    rf=f1_score(ye,r.predict(Te),average='macro',zero_division=0); rr=roc_auc_score(ye,r.predict_proba(Te)[:,1])
    sc=StandardScaler().fit(Xt); f1s,au=[],[]
    for s in (0,1,2):
        Xb,yb=balance(sc.transform(Xt),yt,s)
        m=MLPClassifier(hidden_layer_sizes=(32,16),max_iter=120,early_stopping=True,
                        n_iter_no_change=8,random_state=s).fit(Xb,yb)
        f1s.append(f1_score(ye,m.predict(sc.transform(Xe)),average='macro',zero_division=0))
        au.append(roc_auc_score(ye,m.predict_proba(sc.transform(Xe))[:,1]))
    nf,ns,na=float(np.mean(f1s)),float(np.std(f1s)),float(np.mean(au))
    gap=rf-nf
    read='NN competitive' if gap<0.05 else ('NN weaker' if gap<0.15 else 'NN MUCH weaker')
    print(f'{k:<13}{rf:>9.4f}{rr:>9.4f}{nf:>9.4f}{ns:>9.4f}{na:>9.4f}{bl:>9.4f}   {read} (Δ{gap:+.4f})')
    out.append({'dataset':k,'rf_f1':round(rf,4),'rf_roc':round(rr,4),'nn_f1':round(nf,4),
                'nn_std':round(ns,4),'nn_roc':round(na,4),'baseline':round(bl,4),'rf_minus_nn':round(gap,4)})
json.dump(out,open('/tmp/p2/samenet_v2.json','w'),indent=1)
g=[o['rf_minus_nn'] for o in out]
print(f'\nmean RF-NN same-network gap: {np.mean(g):+.4f}   (max {max(g):+.4f}, min {min(g):+.4f})')
