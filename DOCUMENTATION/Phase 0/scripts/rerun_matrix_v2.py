"""FULL RE-RUN with corrected TON_IoT (23 shards, Rule 2 compliant, Kaggle derivative excluded).
Re-freezes datasets, re-runs the tree matrix AND the NN matrix, then diagnoses every failure."""
import pandas as pd, numpy as np, json, itertools, hashlib, time, warnings
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import f1_score, roc_auc_score
warnings.filterwarnings('ignore')
U='/mnt/user-data/uploads/EDI/Datasets'; OUT='/tmp/p2/frozen'
F6=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']; NUM=F6[1:]
SEEDS={'sample':7,'split':11,'model':(0,1,2)}; VERSION='v2.0-2026-08-23'
def clean(d):
    d=d.copy()
    for c in NUM: d[c]=pd.to_numeric(d[c].replace('-',np.nan),errors='coerce').replace([np.inf,-np.inf],np.nan).fillna(0.0)
    d['proto']=d['proto'].astype(str).str.strip().str.lower()
    d['y']=pd.to_numeric(d['y'],errors='coerce'); return d.dropna(subset=['y']).reset_index(drop=True)
def base(y): return max(f1_score(y,np.ones_like(y),average='macro',zero_division=0),
                        f1_score(y,np.zeros_like(y),average='macro',zero_division=0))
t0=time.time()
ton=clean(pd.read_parquet('/tmp/p1/ton23.parquet')[F6+['y']])          # <-- CORRECTED
bot=clean(pd.read_parquet('/tmp/gate1/bot_real.parquet')[F6+['y']])
iot=clean(pd.read_parquet('/tmp/gate1/iot23.parquet')[F6+['y']])
un=pd.concat([pd.read_csv(f'{U}/UNSW_NB15/UNSW_NB15_{s}-set.csv',low_memory=False) for s in ('training','testing')],ignore_index=True)
un=clean(un.rename(columns={'dur':'duration','sbytes':'src_bytes','dbytes':'dst_bytes','spkts':'src_pkts','dpkts':'dst_pkts','label':'y'})[F6+['y']])
NFMAP={6:'tcp',17:'udp',1:'icmp'}; G={}
for nm,f in [('NF-ToN-IoT','NF-ToN-IoT-v2.csv'),('NF-CIC2018','NF-CSE-CIC-IDS2018-v2.csv'),
             ('NF-BoT-IoT','NF-BoT-IoT-v2.csv'),('NF-UNSW','NF-UNSW-NB15-v2.csv')]:
    d=pd.read_csv(f'{U}/NF_sampled/{f}',low_memory=False)
    G[nm]=clean(pd.DataFrame({'proto':d['PROTOCOL'].map(NFMAP).fillna('other'),'duration':d['FLOW_DURATION_MILLISECONDS']/1000.0,
        'src_bytes':d['IN_BYTES'],'dst_bytes':d['OUT_BYTES'],'src_pkts':d['IN_PKTS'],'dst_pkts':d['OUT_PKTS'],'y':d['Label']}))
D={'TON_IoT':ton,'Bot-IoT':bot,'IoT-23':iot,'UNSW-NB15':un,'NF-ToN-IoT':G['NF-ToN-IoT'],
   'NF-BoT-IoT':G['NF-BoT-IoT'],'NF-UNSW':G['NF-UNSW'],'NF-CIC2018':G['NF-CIC2018']}
def dd(d): return d.drop_duplicates(subset=F6+['y']).reset_index(drop=True)
TR={k:dd(v).sample(min(150000,len(dd(v))),random_state=SEEDS['sample']).reset_index(drop=True) for k,v in D.items()}
TE={k:v.sample(min(250000,len(v)),random_state=SEEDS['split']).reset_index(drop=True) for k,v in D.items()}
print('='*104); print('RE-FROZEN DATASETS (TON_IoT corrected: 23 shards, no Kaggle derivative)'); print('='*104)
man={'version':VERSION,'features':F6,'seeds':{k:list(v) if isinstance(v,tuple) else v for k,v in SEEDS.items()},
     'ton_iot_note':'built from all 23 USNW shards, 1-in-12 systematic sample, read by header name; Kaggle derivative EXCLUDED per Rule 2','datasets':{}}
print(f'{"dataset":<13}{"full":>11}{"benign%":>9}{"srcPool":>10}{"srcBenign":>11}{"tgtPool":>10}{"baseline":>10}')
for k in D:
    TR[k].to_parquet(f'{OUT}/source_{k}.parquet',index=False); TE[k].to_parquet(f'{OUT}/target_{k}.parquet',index=False)
    man['datasets'][k]={'full_rows':int(len(D[k])),'full_benign_pct':round(100*float((D[k].y==0).mean()),4),
        'source_pool_rows':int(len(TR[k])),'source_pool_benign':int((TR[k].y==0).sum()),
        'target_pool_rows':int(len(TE[k])),'target_pool_benign':int((TE[k].y==0).sum()),
        'target_baseline':round(float(base(TE[k].y.values)),4),
        'source_sha256_16':hashlib.sha256(pd.util.hash_pandas_object(TR[k],index=False).values.tobytes()).hexdigest()[:16]}
    print(f'{k:<13}{len(D[k]):>11,}{100*(D[k].y==0).mean():>8.2f}%{len(TR[k]):>10,}{int((TR[k].y==0).sum()):>11,}{len(TE[k]):>10,}{base(TE[k].y.values):>10.4f}')
json.dump(man,open(f'{OUT}/MANIFEST.json','w'),indent=1)

PM={'tcp':0,'udp':1,'icmp':2}; PROTOS=['tcp','udp','icmp']
def treeprep(d):
    X=d[F6].copy(); X['proto']=X['proto'].map(PM).fillna(3).astype(int); return X.values.astype(float)
def nnfeat(d):
    P=np.stack([(d['proto'].values==p).astype(float) for p in PROTOS]+[(~d['proto'].isin(PROTOS)).values.astype(float)],axis=1)
    return np.hstack([P,np.log1p(np.clip(d[NUM].values.astype(float),0,None))])
def balance(X,y,s):
    rng=np.random.default_rng(s); i0,i1=np.where(y==0)[0],np.where(y==1)[0]
    if len(i0)==0 or len(i1)==0: return X,y
    lo,hi=(i0,i1) if len(i0)<len(i1) else (i1,i0)
    idx=np.concatenate([i0,i1,rng.choice(lo,size=len(hi)-len(lo),replace=True)]); rng.shuffle(idx); return X[idx],y[idx]
INVALID={('TON_IoT','NF-ToN-IoT'),('NF-ToN-IoT','TON_IoT'),('Bot-IoT','NF-BoT-IoT'),('NF-BoT-IoT','Bot-IoT'),
         ('UNSW-NB15','NF-UNSW'),('NF-UNSW','UNSW-NB15')}
# train once per source
print('\ntraining per source ...')
TM={}
for k in D:
    Xt,yt=treeprep(TR[k]),TR[k].y.values.astype(int)
    rf=[RandomForestClassifier(n_estimators=60,random_state=s,n_jobs=-1,min_samples_leaf=5,class_weight='balanced').fit(Xt,yt) for s in SEEDS['model']]
    dt=[DecisionTreeClassifier(max_depth=8,random_state=s,class_weight='balanced').fit(Xt,yt) for s in SEEDS['model']]
    Xn=nnfeat(TR[k]); sc=StandardScaler().fit(Xn)
    nn=[MLPClassifier(hidden_layer_sizes=(32,16),max_iter=120,early_stopping=True,n_iter_no_change=8,random_state=s).fit(*balance(sc.transform(Xn),yt,s)) for s in SEEDS['model']]
    TM[k]=(rf,dt,sc,nn); print(f'  {k}')
TEt={k:treeprep(TE[k]) for k in D}; TEn={k:nnfeat(TE[k]) for k in D}
print('\n'+'='*122); print('FULL MATRIX — corrected TON_IoT — RF / DT / NN, 3 seeds, natural targets'); print('='*122)
print(f'{"source":<12}{"target":<12}{"RF_F1":>8}{"RF_ROC":>8}{"DT_F1":>8}{"DT_ROC":>8}{"NN_F1":>8}{"NN_ROC":>8}{"base":>8}  tree  NN')
rows=[]
for a,b in itertools.permutations(D,2):
    if (a,b) in INVALID: rows.append({'source':a,'target':b,'verdict':'n/a'}); continue
    rf,dt,sc,nn=TM[a]; yb=TE[b].y.values.astype(int); bl=base(yb); Xt=TEt[b]; Xn=sc.transform(TEn[b])
    def ev(ms,X):
        f=[f1_score(yb,m.predict(X),average='macro',zero_division=0) for m in ms]
        r=[roc_auc_score(yb,m.predict_proba(X)[:,1]) for m in ms]
        pr=float(np.mean([m.predict(X).mean() for m in ms]))
        return float(np.mean(f)),float(np.std(f)),float(np.mean(r)),pr
    rF,rS,rR,rP=ev(rf,Xt); dF,dS,dR,dP=ev(dt,Xt); nF,nS,nR,nP=ev(nn,Xn)
    ok=lambda f,r: f>bl+0.02 and r>0.55
    tv='PASS' if (ok(rF,rR) or ok(dF,dR)) else 'fail'; nv='PASS' if ok(nF,nR) else 'fail'
    print(f'{a:<12}{b:<12}{rF:>8.4f}{rR:>8.4f}{dF:>8.4f}{dR:>8.4f}{nF:>8.4f}{nR:>8.4f}{bl:>8.4f}  {tv:<5} {nv}')
    rows.append({'source':a,'target':b,'rf_f1':round(rF,4),'rf_roc':round(rR,4),'rf_pred_pos':round(rP,4),
                 'dt_f1':round(dF,4),'dt_roc':round(dR,4),'nn_f1':round(nF,4),'nn_std':round(nS,4),'nn_roc':round(nR,4),
                 'nn_pred_pos':round(nP,4),'baseline':round(bl,4),'target_attack_rate':round(float(yb.mean()),4),
                 'tree':tv,'nn':nv,'verdict':('BOTH' if tv=='PASS' and nv=='PASS' else ('TREE-ONLY' if tv=='PASS' else ('NN-ONLY' if nv=='PASS' else 'neither')))})
json.dump(rows,open('/tmp/p2/matrix_v2.json','w'),indent=1)
V=[r for r in rows if r['verdict']!='n/a']
from collections import Counter
print('\n'+Counter(r['verdict'] for r in V).__repr__())
for tag in ('BOTH','TREE-ONLY','NN-ONLY'):
    sel=[r for r in V if r['verdict']==tag]
    print(f'\n{tag} ({len(sel)}):')
    for r in sorted(sel,key=lambda z:-max(z['rf_f1'],z['dt_f1'],z['nn_f1'])):
        print(f"  {r['source']:>11} -> {r['target']:<12} tree {max(r['rf_f1'],r['dt_f1']):.4f}/{max(r['rf_roc'],r['dt_roc']):.3f}  NN {r['nn_f1']:.4f}/{r['nn_roc']:.3f}  base {r['baseline']:.4f}")
print(f'\ntotal {time.time()-t0:.0f}s')
