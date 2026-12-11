import pandas as pd, numpy as np, json, itertools, warnings
from sklearn.ensemble import RandomForestClassifier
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
    """CORRECT trivial baseline = better of always-attack and always-benign."""
    a=f1_score(y,np.ones_like(y),average='macro',zero_division=0)
    b=f1_score(y,np.zeros_like(y),average='macro',zero_division=0)
    return max(a,b),('all-attack' if a>=b else 'all-benign')

rows=json.load(open('/tmp/nf/all30.json'))
ton=clean(pd.concat([pd.read_parquet('/tmp/gate1/ton.parquet'),pd.read_parquet('/tmp/gate1/kag.parquet')],ignore_index=True)[F6+['y']])
bot=clean(pd.read_parquet('/tmp/gate1/bot_real.parquet')[F6+['y']])
iot=clean(pd.read_parquet('/tmp/gate1/iot23.parquet')[F6+['y']])
un=pd.concat([pd.read_csv(f'{U}/UNSW_NB15/UNSW_NB15_{s}-set.csv',low_memory=False) for s in ('training','testing')],ignore_index=True)
un=clean(un.rename(columns={'dur':'duration','sbytes':'src_bytes','dbytes':'dst_bytes','spkts':'src_pkts','dpkts':'dst_pkts','label':'y'})[F6+['y']])
NFMAP={6:'tcp',17:'udp',1:'icmp'}
raw={}
for name,f in [('NF-ToN-IoT','NF-ToN-IoT-v2.csv'),('NF-CIC2018','NF-CSE-CIC-IDS2018-v2.csv')]:
    d=pd.read_csv(f'{U}/NF_sampled/{f}',low_memory=False); raw[name]=d
    globals()['g_'+name]=clean(pd.DataFrame({'proto':d['PROTOCOL'].map(NFMAP).fillna('other'),
        'duration':d['FLOW_DURATION_MILLISECONDS']/1000.0,'src_bytes':d['IN_BYTES'],'dst_bytes':d['OUT_BYTES'],
        'src_pkts':d['IN_PKTS'],'dst_pkts':d['OUT_PKTS'],'y':d['Label']}))
D={'TON_IoT':ton,'Bot-IoT':bot,'IoT-23':iot,'UNSW-NB15':un,'NF-ToN-IoT':globals()['g_NF-ToN-IoT'],'NF-CIC2018':globals()['g_NF-CIC2018']}
TE={k:v.sample(min(300000,len(v)),random_state=11).reset_index(drop=True) for k,v in D.items()}
B={k:base(TE[k].y.values) for k in D}
print('CORRECTED TRIVIAL BASELINES (better of always-attack / always-benign)')
for k,(v,w) in B.items(): print(f'  {k:12s} benign {100*(TE[k].y==0).mean():5.2f}%   baseline {v:.4f}  ({w})')

print('\n'+'='*100); print('ALL 30 DIRECTIONS — RE-VERDICTED against the corrected baseline'); print('='*100)
print(f'{"source":<12}{"target":<12}{"macroF1":>9}{"oldBase":>9}{"newBase":>9}{"margin":>9}{"ROC":>8}   old -> new')
out=[]
for r in rows:
    nb,_=B[r['target']]; mu=r['macro_f1']
    nv='PASS' if mu>nb else ('INVERTED' if r['roc_auc']<0.5 else 'FAIL')
    ch='' if nv==r['verdict'] else '  <-- CHANGED'
    print(f"{r['source']:<12}{r['target']:<12}{mu:>9.4f}{r['baseline']:>9.4f}{nb:>9.4f}{mu-nb:>+9.4f}{r['roc_auc']:>8.4f}   {r['verdict']:<9}->{nv}{ch}")
    r2=dict(r); r2['baseline_corrected']=round(nb,4); r2['margin_corrected']=round(mu-nb,4); r2['verdict_corrected']=nv
    out.append(r2)
json.dump(out,open('/tmp/nf/all30_corrected.json','w'),indent=1)
ok={(r['source'],r['target']) for r in out if r['verdict_corrected']=='PASS'}
print('\nTWO-WAY pairs after correction:')
tw=[(a,b) for a,b in itertools.combinations(D,2) if (a,b) in ok and (b,a) in ok]
print('  '+(', '.join(f'{a} <-> {b}' for a,b in tw) if tw else 'none'))
print('\nworking single directions after correction:')
for a,b in sorted(ok): print(f'  {a} -> {b}')
