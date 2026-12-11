import pandas as pd, numpy as np, json, itertools, warnings
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import f1_score, roc_auc_score
warnings.filterwarnings('ignore')
U='/mnt/user-data/uploads/EDI/Datasets'
F6=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']; NUM=F6[1:]
def clean(d):
    d=d.copy()
    for c in NUM: d[c]=pd.to_numeric(d[c].replace('-',np.nan),errors='coerce').replace([np.inf,-np.inf],np.nan).fillna(0.0)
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
NFMAP={6:'tcp',17:'udp',1:'icmp'}; G={}
for nm,f in [('NF-ToN-IoT','NF-ToN-IoT-v2.csv'),('NF-CIC2018','NF-CSE-CIC-IDS2018-v2.csv'),
             ('NF-BoT-IoT','NF-BoT-IoT-v2.csv'),('NF-UNSW','NF-UNSW-NB15-v2.csv')]:
    d=pd.read_csv(f'{U}/NF_sampled/{f}',low_memory=False)
    G[nm]=clean(pd.DataFrame({'proto':d['PROTOCOL'].map(NFMAP).fillna('other'),'duration':d['FLOW_DURATION_MILLISECONDS']/1000.0,
        'src_bytes':d['IN_BYTES'],'dst_bytes':d['OUT_BYTES'],'src_pkts':d['IN_PKTS'],'dst_pkts':d['OUT_PKTS'],'y':d['Label']}))
D={'TON_IoT':ton,'Bot-IoT':bot,'IoT-23':iot,'UNSW-NB15':un,
   'NF-ToN-IoT':G['NF-ToN-IoT'],'NF-BoT-IoT':G['NF-BoT-IoT'],'NF-UNSW':G['NF-UNSW'],'NF-CIC2018':G['NF-CIC2018']}
print('EIGHT DATASETS (6 common features)')
for k,v in D.items(): print(f'  {k:12s} {len(v):>9,} rows | benign {int((v.y==0).sum()):>8,} ({100*(v.y==0).mean():5.2f}%) | baseline {base(v.y.values):.4f}')
PM={'tcp':0,'udp':1,'icmp':2}
def prep(d):
    X=d[F6].copy(); X['proto']=X['proto'].map(PM).fillna(3).astype(int); return X.values.astype(float)
def dd(d): return d.drop_duplicates(subset=F6+['y']).reset_index(drop=True)
TR={k:dd(v).sample(min(150000,len(dd(v))),random_state=7).reset_index(drop=True) for k,v in D.items()}
TE={k:v.sample(min(250000,len(v)),random_state=11).reset_index(drop=True) for k,v in D.items()}
# same underlying capture -> not a cross-network test
INVALID={('TON_IoT','NF-ToN-IoT'),('NF-ToN-IoT','TON_IoT'),('Bot-IoT','NF-BoT-IoT'),('NF-BoT-IoT','Bot-IoT'),
         ('UNSW-NB15','NF-UNSW'),('NF-UNSW','UNSW-NB15')}
print('\n'+'='*118); print('FULL MATRIX — 8 datasets, 56 directions (6 invalid same-capture), RF + DT, 3 seeds each'); print('='*118)
print(f'{"source":<12}{"target":<12}{"RF_F1":>8}{"RF_ROC":>8}{"DT_F1":>8}{"DT_ROC":>8}{"base":>8}{"bestMargin":>11}   verdict')
rows=[]
for a,b in itertools.permutations(D,2):
    if (a,b) in INVALID:
        print(f'{a:<12}{b:<12}{"":>8}{"":>8}{"":>8}{"":>8}{"":>8}{"":>11}   n/a same capture')
        rows.append({'source':a,'target':b,'verdict':'n/a'}); continue
    XA,yA=prep(TR[a]),TR[a].y.values; XB,yB=prep(TE[b]),TE[b].y.values; bl=base(yB)
    res={}
    for tag,mk in [('rf',lambda s:RandomForestClassifier(n_estimators=60,random_state=s,n_jobs=-1,min_samples_leaf=5,class_weight='balanced')),
                   ('dt',lambda s:DecisionTreeClassifier(max_depth=8,random_state=s,class_weight='balanced'))]:
        f1s,au=[],[]
        for s in (0,1,2):
            m=mk(s).fit(XA,yA); f1s.append(f1_score(yB,m.predict(XB),average='macro',zero_division=0)); au.append(roc_auc_score(yB,m.predict_proba(XB)[:,1]))
        res[tag]=(float(np.mean(f1s)),float(np.std(f1s)),float(np.mean(au)))
    ok=[t for t in ('rf','dt') if res[t][0]>bl+0.02 and res[t][2]>0.55]
    bm=max(res['rf'][0],res['dt'][0])-bl
    v='PASS' if ok else ('INVERTED' if max(res['rf'][2],res['dt'][2])<0.5 else 'FAIL')
    if v=='PASS': v='PASS(both)' if len(ok)==2 else f'PASS({ok[0]})'
    print(f'{a:<12}{b:<12}{res["rf"][0]:>8.4f}{res["rf"][2]:>8.4f}{res["dt"][0]:>8.4f}{res["dt"][2]:>8.4f}{bl:>8.4f}{bm:>+11.4f}   {v}')
    rows.append({'source':a,'target':b,'rf_f1':round(res['rf'][0],4),'rf_std':round(res['rf'][1],4),'rf_roc':round(res['rf'][2],4),
                 'dt_f1':round(res['dt'][0],4),'dt_std':round(res['dt'][1],4),'dt_roc':round(res['dt'][2],4),
                 'baseline':round(bl,4),'best_margin':round(bm,4),'verdict':v})
json.dump(rows,open('/tmp/nf/full8.json','w'),indent=1)
ok={(r['source'],r['target']) for r in rows if r['verdict'].startswith('PASS')}
print('\n'+'='*118); print('TWO-WAY PAIRS'); print('='*118)
tw=[(a,b) for a,b in itertools.combinations(D,2) if (a,b) in ok and (b,a) in ok]
if tw:
    for a,b in tw: print(f'  *** {a} <-> {b}  BOTH DIRECTIONS PASS ***')
else: print('  none — no dataset pair transfers in both directions')
print(f'\nworking single directions ({len(ok)}):')
for a,b in sorted(ok): 
    r=[x for x in rows if x['source']==a and x['target']==b][0]
    print(f"  {a:12s} -> {b:12s} best {max(r['rf_f1'],r['dt_f1']):.4f}  base {r['baseline']:.4f}  margin {r['best_margin']:+.4f}  [{r['verdict']}]")
