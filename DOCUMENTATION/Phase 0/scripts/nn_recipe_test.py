"""LR beats the MLP on 2 of the 3 'lost' directions (0.918 / 0.911 vs 0.531 / 0.450).
That means the signal transfers fine and the MLP itself is the failure — not the dataset pair.
Prime suspect: early_stopping=True with n_iter_no_change=8 halts after ~7 epochs on the
oversampled source. Test: relax the training recipe and widen the net. Nothing else changes."""
import pandas as pd, numpy as np, json, warnings, time
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score, f1_score
warnings.filterwarnings('ignore')
F=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']; NUM=F[1:]; PROTOS=['tcp','udp','icmp']
L=lambda n,s: pd.read_parquet(f'/tmp/p2/frozen/{s}_{n}.parquet')
def nnfeat(d):
    P=np.stack([(d['proto'].values==p).astype(float) for p in PROTOS]+[(~d['proto'].isin(PROTOS)).values.astype(float)],axis=1)
    return np.hstack([P,np.log1p(np.clip(d[NUM].values.astype(float),0,None))])
def balance(X,y,s):
    rng=np.random.default_rng(s); i0,i1=np.where(y==0)[0],np.where(y==1)[0]
    if len(i0)==0 or len(i1)==0: return X,y
    lo,hi=(i0,i1) if len(i0)<len(i1) else (i1,i0)
    idx=np.concatenate([i0,i1,rng.choice(lo,size=len(hi)-len(lo),replace=True)]); rng.shuffle(idx); return X[idx],y[idx]
def bl(y): return max(f1_score(y,np.ones_like(y),average='macro',zero_division=0),
                      f1_score(y,np.zeros_like(y),average='macro',zero_division=0))
RECIPES=[('probe  (32,16) early-stop', dict(hidden_layer_sizes=(32,16),max_iter=120,early_stopping=True,n_iter_no_change=8)),
         ('relaxed(32,16) patient-stop', dict(hidden_layer_sizes=(32,16),max_iter=80,early_stopping=True,n_iter_no_change=20)),
         ('wider (128,64,32) patient-stop',dict(hidden_layer_sizes=(128,64,32),max_iter=80,early_stopping=True,n_iter_no_change=20))]
SUB=30000
PAIRS=[('UNSW-NB15','NF-CIC2018'),('TON_IoT','NF-CIC2018'),('IoT-23','NF-CIC2018'),
       ('Bot-IoT','TON_IoT'),('Bot-IoT','IoT-23')]
print('='*108)
print('Does the MLP recover if the training recipe is not the bottleneck? (3 seeds, same data/splits)')
print('='*108)
out=[]
for a,b in PAIRS:
    A,B=L(a,'source'),L(b,'target')
    Xa,ya=nnfeat(A),A.y.values.astype(int); Xb,yb=nnfeat(B),B.y.values.astype(int)
    rs=np.random.default_rng(7); 
    if len(Xa)>SUB:
        ii=rs.choice(len(Xa),SUB,replace=False); Xa,ya=Xa[ii],ya[ii]
    sc=StandardScaler().fit(Xa); Xat,Xbt=sc.transform(Xa),sc.transform(Xb); base=bl(yb)
    print(f'\n{a} -> {b}   (baseline {base:.4f})')
    for nm,kw in RECIPES:
        t=time.time(); f1s,rocs,its=[],[],[]
        for s in (0,1):
            Xb_,yb_=balance(Xat,ya,s)
            m=MLPClassifier(activation='relu',solver='adam',random_state=s,**kw).fit(Xb_,yb_)
            f1s.append(f1_score(yb,m.predict(Xbt),average='macro',zero_division=0))
            rocs.append(roc_auc_score(yb,m.predict_proba(Xbt)[:,1])); its.append(m.n_iter_)
        f1,ro=float(np.mean(f1s)),float(np.mean(rocs))
        ok='PASS' if (f1>base+0.02 and ro>0.55) else 'fail'
        print(f'   {nm:<32} F1 {f1:.4f} (±{np.std(f1s):.4f})  ROC {ro:.4f}  epochs {int(np.mean(its)):>3}  {ok}   [{time.time()-t:.0f}s]')
        out.append({'source':a,'target':b,'recipe':nm,'f1':round(f1,4),'std':round(float(np.std(f1s)),4),
                    'roc':round(ro,4),'epochs':int(np.mean(its)),'baseline':round(base,4),'verdict':ok})
json.dump(out,open('/tmp/p2/nnfix.json','w'),indent=1)
