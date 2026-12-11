import pandas as pd, numpy as np, json, itertools, warnings
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import f1_score, roc_auc_score
warnings.filterwarnings('ignore')
U='/mnt/user-data/uploads/EDI/Datasets'
F6=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']; NUM=F6[1:]
def clean(d):
    d=d.copy()
    for c in NUM: d[c]=pd.to_numeric(d[c].replace('-',np.nan),errors='coerce').fillna(0.0)
    d['proto']=d['proto'].astype(str).str.strip().str.lower()
    d['y']=pd.to_numeric(d['y'],errors='coerce'); return d.dropna(subset=['y']).reset_index(drop=True)
def base(y):
    a=f1_score(y,np.ones_like(y),average='macro',zero_division=0); b=f1_score(y,np.zeros_like(y),average='macro',zero_division=0)
    return max(a,b)
ton=clean(pd.concat([pd.read_parquet('/tmp/gate1/ton.parquet'),pd.read_parquet('/tmp/gate1/kag.parquet')],ignore_index=True)[F6+['y']])
bot=clean(pd.read_parquet('/tmp/gate1/bot_real.parquet')[F6+['y']])
iot=clean(pd.read_parquet('/tmp/gate1/iot23.parquet')[F6+['y']])
un=pd.concat([pd.read_csv(f'{U}/UNSW_NB15/UNSW_NB15_{s}-set.csv',low_memory=False) for s in ('training','testing')],ignore_index=True)
un=clean(un.rename(columns={'dur':'duration','sbytes':'src_bytes','dbytes':'dst_bytes','spkts':'src_pkts','dpkts':'dst_pkts','label':'y'})[F6+['y']])
NFMAP={6:'tcp',17:'udp',1:'icmp'}
G={}
for name,f in [('NF-ToN-IoT','NF-ToN-IoT-v2.csv'),('NF-CIC2018','NF-CSE-CIC-IDS2018-v2.csv')]:
    d=pd.read_csv(f'{U}/NF_sampled/{f}',low_memory=False)
    G[name]=clean(pd.DataFrame({'proto':d['PROTOCOL'].map(NFMAP).fillna('other'),'duration':d['FLOW_DURATION_MILLISECONDS']/1000.0,
        'src_bytes':d['IN_BYTES'],'dst_bytes':d['OUT_BYTES'],'src_pkts':d['IN_PKTS'],'dst_pkts':d['OUT_PKTS'],'y':d['Label']}))
D={'TON_IoT':ton,'Bot-IoT':bot,'IoT-23':iot,'UNSW-NB15':un,'NF-ToN-IoT':G['NF-ToN-IoT'],'NF-CIC2018':G['NF-CIC2018']}
PM={'tcp':0,'udp':1,'icmp':2}
def prep(d):
    X=d[F6].copy(); X['proto']=X['proto'].map(PM).fillna(3).astype(int); return X.values.astype(float)
def dd(d): return d.drop_duplicates(subset=F6+['y']).reset_index(drop=True)
TR={k:dd(v).sample(min(250000,len(dd(v))),random_state=7).reset_index(drop=True) for k,v in D.items()}
TE={k:v.sample(min(300000,len(v)),random_state=11).reset_index(drop=True) for k,v in D.items()}
INVALID={('TON_IoT','NF-ToN-IoT'),('NF-ToN-IoT','TON_IoT')}

print('='*112); print('DECISION TREE (d=8) — all 30 directions, 3 seeds  [second model family]'); print('='*112)
print(f'{"source":<12}{"target":<12}{"DT_F1":>9}{"±":>8}{"base":>8}{"margin":>9}{"DT_ROC":>9}   verdict')
out=[]
for a,b in itertools.permutations(D,2):
    XA,yA=prep(TR[a]),TR[a].y.values; XB,yB=prep(TE[b]),TE[b].y.values
    f1s,aucs=[],[]
    for s in (0,1,2):
        m=DecisionTreeClassifier(max_depth=8,random_state=s,class_weight='balanced').fit(XA,yA)
        f1s.append(f1_score(yB,m.predict(XB),average='macro',zero_division=0)); aucs.append(roc_auc_score(yB,m.predict_proba(XB)[:,1]))
    bl=base(yB); mu=float(np.mean(f1s)); au=float(np.mean(aucs))
    v='n/a' if (a,b) in INVALID else ('PASS' if (mu>bl+0.02 and au>0.55) else ('INVERTED' if au<0.5 else 'FAIL'))
    print(f'{a:<12}{b:<12}{mu:>9.4f}{np.std(f1s):>8.4f}{bl:>8.4f}{mu-bl:>+9.4f}{au:>9.4f}   {v}')
    out.append({'source':a,'target':b,'dt_f1':round(mu,4),'dt_std':round(float(np.std(f1s)),4),
                'baseline':round(bl,4),'dt_margin':round(mu-bl,4),'dt_roc':round(au,4),'dt_verdict':v})
json.dump(out,open('/tmp/nf/dt30.json','w'),indent=1)

print('\n'+'='*112); print('BOOTSTRAP CIs + ORACLE-INVERSION CHECK on the RF passes'); print('='*112)
PASSES=[('UNSW-NB15','NF-CIC2018'),('Bot-IoT','IoT-23'),('Bot-IoT','TON_IoT'),('NF-ToN-IoT','NF-CIC2018'),('TON_IoT','NF-CIC2018')]
rng=np.random.default_rng(0); det=[]
for a,b in PASSES:
    m=RandomForestClassifier(n_estimators=120,random_state=0,n_jobs=-1,min_samples_leaf=5,class_weight='balanced').fit(prep(TR[a]),TR[a].y.values)
    X,y=prep(TE[b]),TE[b].y.values; p=m.predict(X); s=m.predict_proba(X)[:,1]
    hon=f1_score(y,p,average='macro',zero_division=0); bl=base(y)
    bs=[f1_score(y[i],p[i],average='macro',zero_division=0) for i in (rng.integers(0,len(y),len(y)) for _ in range(1000))]
    lo,hi=np.percentile(bs,[2.5,97.5])
    bt=max(((f1_score(y,(s>=t).astype(int),average='macro',zero_division=0),t) for t in np.arange(.02,1,.02)))
    bi=max(((f1_score(y,(s< t).astype(int),average='macro',zero_division=0),t) for t in np.arange(.02,1,.02)))
    gen='GENUINE' if bi[0]<hon else 'ARTIFACT'
    print(f'{a:>11s} -> {b:<12s} F1 {hon:.4f}  CI [{lo:.4f},{hi:.4f}] w={hi-lo:.4f}  base {bl:.4f}  ROC {roc_auc_score(y,s):.4f}  oracle {bt[0]:.4f}  inv {bi[0]:.4f}  -> {gen}')
    det.append({'source':a,'target':b,'f1':round(float(hon),4),'ci':[round(float(lo),4),round(float(hi),4)],
                'ci_width':round(float(hi-lo),4),'baseline':round(float(bl),4),'roc':round(float(roc_auc_score(y,s)),4),
                'oracle':round(float(bt[0]),4),'oracle_inv':round(float(bi[0]),4),'genuine':gen=='GENUINE'})
json.dump(det,open('/tmp/nf/passes_ci.json','w'),indent=1)
print('\ndone')
