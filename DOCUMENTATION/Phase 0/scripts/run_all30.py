import pandas as pd, numpy as np, json, itertools, warnings
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score, roc_auc_score
warnings.filterwarnings('ignore')
U='/mnt/user-data/uploads/EDI/Datasets'
F6=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']; NUM=F6[1:]
def clean(d):
    d=d.copy()
    for c in NUM: d[c]=pd.to_numeric(d[c].replace('-',np.nan),errors='coerce').fillna(0.0)
    d['proto']=d['proto'].astype(str).str.strip().str.lower()
    d['y']=pd.to_numeric(d['y'],errors='coerce'); return d.dropna(subset=['y']).reset_index(drop=True)

# ---- the four raw datasets ----
ton=clean(pd.concat([pd.read_parquet('/tmp/gate1/ton.parquet'),pd.read_parquet('/tmp/gate1/kag.parquet')],ignore_index=True)[F6+['y']])
bot=clean(pd.read_parquet('/tmp/gate1/bot_real.parquet')[F6+['y']])
iot=clean(pd.read_parquet('/tmp/gate1/iot23.parquet')[F6+['y']])
un=pd.concat([pd.read_csv(f'{U}/UNSW_NB15/UNSW_NB15_{s}-set.csv',low_memory=False) for s in ('training','testing')],ignore_index=True)
un=clean(un.rename(columns={'dur':'duration','sbytes':'src_bytes','dbytes':'dst_bytes','spkts':'src_pkts','dpkts':'dst_pkts','label':'y'})[F6+['y']])

# ---- the two NetFlow datasets ----
NFMAP={6:'tcp',17:'udp',1:'icmp'}
NF={}
for name,f in [('NF-ToN-IoT','NF-ToN-IoT-v2.csv'),('NF-CIC2018','NF-CSE-CIC-IDS2018-v2.csv')]:
    d=pd.read_csv(f'{U}/NF_sampled/{f}',low_memory=False)
    NF[name]=d
    m=pd.DataFrame({'proto':d['PROTOCOL'].map(NFMAP).fillna('other'),
                    'duration':d['FLOW_DURATION_MILLISECONDS']/1000.0,
                    'src_bytes':d['IN_BYTES'],'dst_bytes':d['OUT_BYTES'],
                    'src_pkts':d['IN_PKTS'],'dst_pkts':d['OUT_PKTS'],'y':d['Label']})
    globals()['nf_'+name.replace('-','_')]=clean(m)

D={'TON_IoT':ton,'Bot-IoT':bot,'IoT-23':iot,'UNSW-NB15':un,
   'NF-ToN-IoT':globals()['nf_NF_ToN_IoT'],'NF-CIC2018':globals()['nf_NF_CIC2018']}
print('DATASETS (6 common features)')
for k,v in D.items(): print(f'  {k:12s} {len(v):>9,} rows | benign {int((v.y==0).sum()):>8,} ({100*(v.y==0).mean():5.2f}%)')
print('\nNF attack categories:')
for k,d in NF.items(): print(f'  {k}: {d["Attack"].value_counts().head(8).to_dict()}')

PM={'tcp':0,'udp':1,'icmp':2}
def prep(d):
    X=d[F6].copy(); X['proto']=X['proto'].map(PM).fillna(3).astype(int); return X.values.astype(float)
def dd(d): return d.drop_duplicates(subset=F6+['y']).reset_index(drop=True)
def base(y): return f1_score(y,np.ones_like(y),average='macro',zero_division=0)

# ---- FIXED Rule 9 screen ----
def auc1(d,c):
    v=d[c]
    if c=='proto': v=d[c].map(d.groupby(c)['y'].mean())
    return roc_auc_score(d.y.values, v.astype(float).values)
A={k:{c:auc1(v,c) for c in F6} for k,v in D.items()}
print('\nPER-FEATURE AUC WITHIN EACH DATASET')
print(pd.DataFrame(A).round(3).to_string())

def screen(a,b):
    opp=sig=0
    for c in F6:
        x,y=A[a][c],A[b][c]
        if (x-.5)*(y-.5)<0 and min(abs(x-.5),abs(y-.5))>.05: opp+=1
        elif abs(x-.5)>.15 and abs(y-.5)<.05: sig+=1      # informative in a, useless in b
    return opp,sig

TR={k:dd(v).sample(min(250000,len(dd(v))),random_state=7).reset_index(drop=True) for k,v in D.items()}
TE={k:v.sample(min(300000,len(v)),random_state=11).reset_index(drop=True) for k,v in D.items()}

print('\n'+'='*104)
print('ALL 30 DIRECTIONS — 6 common features, RandomForest, natural targets, 3 seeds')
print('='*104)
print(f'{"source":<12}{"target":<12}{"macroF1":>9}{"±":>8}{"base":>8}{"margin":>9}{"ROC":>8}{"opp":>5}{"dead":>6}   verdict')
rows=[]
for a,b in itertools.permutations(D,2):
    XA,yA=prep(TR[a]),TR[a].y.values; XB,yB=prep(TE[b]),TE[b].y.values
    f1s,aucs=[],[]
    for s in (0,1,2):
        m=RandomForestClassifier(n_estimators=80,random_state=s,n_jobs=-1,min_samples_leaf=5,class_weight='balanced').fit(XA,yA)
        f1s.append(f1_score(yB,m.predict(XB),average='macro',zero_division=0)); aucs.append(roc_auc_score(yB,m.predict_proba(XB)[:,1]))
    bl=base(yB); mu=float(np.mean(f1s)); au=float(np.mean(aucs)); o,s_=screen(a,b)
    v='PASS' if mu>bl else ('INVERTED' if au<0.5 else 'FAIL')
    print(f'{a:<12}{b:<12}{mu:>9.4f}{np.std(f1s):>8.4f}{bl:>8.4f}{mu-bl:>+9.4f}{au:>8.4f}{o:>5}{s_:>6}   {v}')
    rows.append({'source':a,'target':b,'macro_f1':round(mu,4),'std':round(float(np.std(f1s)),4),'baseline':round(bl,4),
                 'margin':round(mu-bl,4),'roc_auc':round(au,4),'opposite':o,'dead':s_,'verdict':v})
json.dump(rows,open('/tmp/nf/all30.json','w'),indent=1)

print('\n'+'='*104); print('TWO-WAY PAIRS — both directions clear their baseline'); print('='*104)
ok={(r['source'],r['target']) for r in rows if r['verdict']=='PASS'}
tw=[(a,b) for a,b in itertools.combinations(D,2) if (a,b) in ok and (b,a) in ok]
if tw:
    for a,b in tw: print(f'  *** {a} <-> {b}  BOTH DIRECTIONS PASS ***')
else: print('  none')
print('\nworking single directions:')
for a,b in sorted(ok): print(f'  {a} -> {b}')
