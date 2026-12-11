"""
Phase 0 close + Gate 2 PROBE.
  PART 1 - freeze: emit versioned aligned datasets (source pools + target pools) + manifest.
  PART 2 - probe : re-run the FULL 8x8 transfer matrix with a small neural network (MLP),
                   using the IDENTICAL splits/seeds as scripts/full8.py so results are comparable.
Contract: 06 Rules 1,2,3a,3b,4,5,6,10.
"""
import pandas as pd, numpy as np, json, itertools, hashlib, time, warnings
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import f1_score, roc_auc_score
warnings.filterwarnings('ignore')

U='/mnt/user-data/uploads/EDI/Datasets'; OUT='/tmp/p1/frozen'
F6=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']; NUM=F6[1:]
SEEDS={'sample':7,'split':11,'model':(0,1,2)}
VERSION='v1.0-2026-08-23'

def clean(d):
    d=d.copy()
    for c in NUM:
        d[c]=pd.to_numeric(d[c].replace('-',np.nan),errors='coerce').replace([np.inf,-np.inf],np.nan).fillna(0.0)
    d['proto']=d['proto'].astype(str).str.strip().str.lower()
    d['y']=pd.to_numeric(d['y'],errors='coerce')
    return d.dropna(subset=['y']).reset_index(drop=True)

def base(y):   # Rule 6: max(always-attack, always-benign)
    return max(f1_score(y,np.ones_like(y),average='macro',zero_division=0),
               f1_score(y,np.zeros_like(y),average='macro',zero_division=0))

# ---------- load (identical to full8.py) ----------
t0=time.time()
ton=clean(pd.concat([pd.read_parquet('/tmp/gate1/ton.parquet'),
                     pd.read_parquet('/tmp/gate1/kag.parquet')],ignore_index=True)[F6+['y']])
bot=clean(pd.read_parquet('/tmp/gate1/bot_real.parquet')[F6+['y']])
iot=clean(pd.read_parquet('/tmp/gate1/iot23.parquet')[F6+['y']])
un=pd.concat([pd.read_csv(f'{U}/UNSW_NB15/UNSW_NB15_{s}-set.csv',low_memory=False) for s in ('training','testing')],ignore_index=True)
un=clean(un.rename(columns={'dur':'duration','sbytes':'src_bytes','dbytes':'dst_bytes',
                            'spkts':'src_pkts','dpkts':'dst_pkts','label':'y'})[F6+['y']])
NFMAP={6:'tcp',17:'udp',1:'icmp'}; G={}
for nm,f in [('NF-ToN-IoT','NF-ToN-IoT-v2.csv'),('NF-CIC2018','NF-CSE-CIC-IDS2018-v2.csv'),
             ('NF-BoT-IoT','NF-BoT-IoT-v2.csv'),('NF-UNSW','NF-UNSW-NB15-v2.csv')]:
    d=pd.read_csv(f'{U}/NF_sampled/{f}',low_memory=False)
    G[nm]=clean(pd.DataFrame({'proto':d['PROTOCOL'].map(NFMAP).fillna('other'),
        'duration':d['FLOW_DURATION_MILLISECONDS']/1000.0,'src_bytes':d['IN_BYTES'],
        'dst_bytes':d['OUT_BYTES'],'src_pkts':d['IN_PKTS'],'dst_pkts':d['OUT_PKTS'],'y':d['Label']}))
D={'TON_IoT':ton,'Bot-IoT':bot,'IoT-23':iot,'UNSW-NB15':un,'NF-ToN-IoT':G['NF-ToN-IoT'],
   'NF-BoT-IoT':G['NF-BoT-IoT'],'NF-UNSW':G['NF-UNSW'],'NF-CIC2018':G['NF-CIC2018']}
print(f'loaded 8 datasets in {time.time()-t0:.0f}s')

def dd(d): return d.drop_duplicates(subset=F6+['y']).reset_index(drop=True)
TR={k:dd(v).sample(min(150000,len(dd(v))),random_state=SEEDS['sample']).reset_index(drop=True) for k,v in D.items()}
TE={k:v.sample(min(250000,len(v)),random_state=SEEDS['split']).reset_index(drop=True) for k,v in D.items()}

# ================= PART 1 — FREEZE =================
print('\n'+'='*100); print('PART 1 — FREEZING VERSIONED ALIGNED DATASETS'); print('='*100)
man={'version':VERSION,'features':F6,'label':'y (0=benign, 1=attack)','seeds':{k:v for k,v in SEEDS.items()},
     'rules':'06 Rules 1,2,3a,3b,4,5,6,10','datasets':{}}
print(f'{"dataset":<13}{"full rows":>11}{"benign%":>9}{"SOURCE pool":>13}{"src benign":>11}{"TARGET pool":>13}{"baseline":>10}')
for k in D:
    full,tr,te=D[k],TR[k],TE[k]
    tr.to_parquet(f'{OUT}/source_{k}.parquet',index=False)
    te.to_parquet(f'{OUT}/target_{k}.parquet',index=False)
    h=hashlib.sha256(pd.util.hash_pandas_object(tr,index=False).values.tobytes()).hexdigest()[:16]
    man['datasets'][k]={'full_rows':int(len(full)),'full_benign_pct':round(100*float((full.y==0).mean()),4),
        'source_pool_rows':int(len(tr)),'source_pool_benign':int((tr.y==0).sum()),
        'source_dedup_applied':True,'target_pool_rows':int(len(te)),
        'target_pool_benign':int((te.y==0).sum()),'target_dedup_applied':False,
        'target_baseline':round(float(base(te.y.values)),4),'source_sha256_16':h}
    print(f'{k:<13}{len(full):>11,}{100*(full.y==0).mean():>8.2f}%{len(tr):>13,}{int((tr.y==0).sum()):>11,}{len(te):>13,}{base(te.y.values):>10.4f}')
json.dump(man,open(f'{OUT}/MANIFEST.json','w'),indent=1)
print(f'\nwrote 16 parquet files + MANIFEST.json to {OUT}')

# ================= PART 2 — NN PROBE =================
INVALID={('TON_IoT','NF-ToN-IoT'),('NF-ToN-IoT','TON_IoT'),('Bot-IoT','NF-BoT-IoT'),
         ('NF-BoT-IoT','Bot-IoT'),('UNSW-NB15','NF-UNSW'),('NF-UNSW','UNSW-NB15')}
PROTOS=['tcp','udp','icmp']
def featurize(d):
    """one-hot proto (trees took ordinal; an NN cannot) + log1p on heavy-tailed numerics."""
    P=np.stack([(d['proto'].values==p).astype(float) for p in PROTOS]+
               [(~d['proto'].isin(PROTOS)).values.astype(float)],axis=1)
    N=np.log1p(np.clip(d[NUM].values.astype(float),0,None))
    return np.hstack([P,N])
def balance(X,y,seed):
    """mirror class_weight='balanced' by oversampling the minority (MLPClassifier has no class_weight)."""
    rng=np.random.default_rng(seed); i0,i1=np.where(y==0)[0],np.where(y==1)[0]
    if len(i0)==0 or len(i1)==0: return X,y
    lo,hi=(i0,i1) if len(i0)<len(i1) else (i1,i0)
    add=rng.choice(lo,size=len(hi)-len(lo),replace=True)
    idx=np.concatenate([i0,i1,add]); rng.shuffle(idx); return X[idx],y[idx]

print('\n'+'='*118)
print('PART 2 — GATE 2 PROBE: full 8x8 matrix with a small NN (MLP 32-16), 3 seeds, same splits as full8.py')
print('='*118)
# train once per source, evaluate on every target (training is the cost; evaluation is free)
MOD={}
for k in D:
    Xr=featurize(TR[k]); yr=TR[k].y.values.astype(int)
    sc=StandardScaler().fit(Xr)             # scaler fit on SOURCE ONLY — never the target
    ms=[]
    for s in SEEDS['model']:
        Xb,yb=balance(sc.transform(Xr),yr,s)
        ms.append(MLPClassifier(hidden_layer_sizes=(32,16),activation='relu',solver='adam',
                                max_iter=120,early_stopping=True,n_iter_no_change=8,
                                random_state=s).fit(Xb,yb))
    MOD[k]=(sc,ms); print(f'  trained {k:<12} ({len(TR[k]):,} rows, {int((TR[k].y==0).sum()):,} benign)')

TEX={k:featurize(TE[k]) for k in D}
print(f'\n{"source":<12}{"target":<12}{"NN_F1":>8}{"NN_std":>8}{"NN_ROC":>8}{"base":>8}{"margin":>9}   NN verdict')
rows=[]
for a,b in itertools.permutations(D,2):
    if (a,b) in INVALID: rows.append({'source':a,'target':b,'verdict':'n/a'}); continue
    sc,ms=MOD[a]; Xb=sc.transform(TEX[b]); yb=TE[b].y.values.astype(int); bl=base(yb)
    f1s=[f1_score(yb,m.predict(Xb),average='macro',zero_division=0) for m in ms]
    au=[roc_auc_score(yb,m.predict_proba(Xb)[:,1]) for m in ms]
    f1,sd,ro=float(np.mean(f1s)),float(np.std(f1s)),float(np.mean(au))
    v='PASS' if (f1>bl+0.02 and ro>0.55) else ('INVERTED' if ro<0.5 else 'FAIL')
    print(f'{a:<12}{b:<12}{f1:>8.4f}{sd:>8.4f}{ro:>8.4f}{bl:>8.4f}{f1-bl:>+9.4f}   {v}')
    rows.append({'source':a,'target':b,'nn_f1':round(f1,4),'nn_std':round(sd,4),'nn_roc':round(ro,4),
                 'baseline':round(bl,4),'margin':round(f1-bl,4),'verdict':v})
json.dump(rows,open('/tmp/p1/nn_probe.json','w'),indent=1)
print(f'\ntotal runtime {time.time()-t0:.0f}s')
