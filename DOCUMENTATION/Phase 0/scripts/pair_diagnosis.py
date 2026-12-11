import pandas as pd, numpy as np, json, itertools, warnings
from sklearn.metrics import roc_auc_score, f1_score
warnings.filterwarnings('ignore')
U='/mnt/user-data/uploads/EDI/Datasets'
F6=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']; NUM=F6[1:]
def clean(d):
    d=d.copy()
    for c in NUM: d[c]=pd.to_numeric(d[c].replace('-',np.nan),errors='coerce').replace([np.inf,-np.inf],np.nan).fillna(0.0)
    d['proto']=d['proto'].astype(str).str.strip().str.lower()
    d['y']=pd.to_numeric(d['y'],errors='coerce'); return d.dropna(subset=['y']).reset_index(drop=True)
ton=clean(pd.concat([pd.read_parquet('/tmp/gate1/ton.parquet'),pd.read_parquet('/tmp/gate1/kag.parquet')],ignore_index=True)[F6+['y']])
bot=clean(pd.read_parquet('/tmp/gate1/bot_real.parquet')[F6+['y']])
iot=clean(pd.read_parquet('/tmp/gate1/iot23.parquet')[F6+['y']])
un=pd.concat([pd.read_csv(f'{U}/UNSW_NB15/UNSW_NB15_{s}-set.csv',low_memory=False) for s in ('training','testing')],ignore_index=True)
un=clean(un.rename(columns={'dur':'duration','sbytes':'src_bytes','dbytes':'dst_bytes','spkts':'src_pkts','dpkts':'dst_pkts','label':'y'})[F6+['y']])
NFMAP={6:'tcp',17:'udp',1:'icmp'}; G={}
for nm,f in [('NF-ToN-IoT','NF-ToN-IoT-v2.csv'),('NF-CIC2018','NF-CSE-CIC-IDS2018-v2.csv'),('NF-BoT-IoT','NF-BoT-IoT-v2.csv'),('NF-UNSW','NF-UNSW-NB15-v2.csv')]:
    d=pd.read_csv(f'{U}/NF_sampled/{f}',low_memory=False)
    G[nm]=clean(pd.DataFrame({'proto':d['PROTOCOL'].map(NFMAP).fillna('other'),'duration':d['FLOW_DURATION_MILLISECONDS']/1000.0,
        'src_bytes':d['IN_BYTES'],'dst_bytes':d['OUT_BYTES'],'src_pkts':d['IN_PKTS'],'dst_pkts':d['OUT_PKTS'],'y':d['Label']}))
D={'TON_IoT':ton,'Bot-IoT':bot,'IoT-23':iot,'UNSW-NB15':un,'NF-ToN-IoT':G['NF-ToN-IoT'],'NF-BoT-IoT':G['NF-BoT-IoT'],'NF-UNSW':G['NF-UNSW'],'NF-CIC2018':G['NF-CIC2018']}
def auc1(d,c):
    v=d[c]
    if c=='proto': v=d[c].map(d.groupby(c)['y'].mean())
    return roc_auc_score(d.y.values, v.astype(float).values)
A={k:{c:auc1(v,c) for c in F6} for k,v in D.items()}
BEN={k:float((v.y==0).mean()) for k,v in D.items()}
SIG={k:max(abs(A[k][c]-.5) for c in NUM) for k in D}     # strongest numeric signal in-dataset
rows=json.load(open('/tmp/nf/full8.json')); M={(r['source'],r['target']):r for r in rows}
SAME={('TON_IoT','NF-ToN-IoT'),('Bot-IoT','NF-BoT-IoT'),('UNSW-NB15','NF-UNSW')}
def opp(a,b):
    o=[c for c in F6 if (A[a][c]-.5)*(A[b][c]-.5)<0 and min(abs(A[a][c]-.5),abs(A[b][c]-.5))>.05]
    dead=[c for c in NUM if abs(A[a][c]-.5)>.15 and abs(A[b][c]-.5)<.05]
    return o,dead
def diag(src,tgt,r):
    """Why this direction fails."""
    if r['verdict'].startswith('PASS'): return 'works'
    if BEN[tgt]<0.01: return f'target has no benign class ({100*BEN[tgt]:.2f}%)'
    if max(r['rf_roc'],r['dt_roc'])<0.5: 
        o,_=opp(src,tgt); return f'concept inversion ({len(o)} features opposite)' if o else 'concept inversion (ranking flipped)'
    if SIG[src]<0.06: return f'source has no learnable signal (max feature AUC {0.5+SIG[src]:.2f})'
    o,dead=opp(src,tgt)
    if dead: return f'{len(dead)} features informative in source, dead in target'
    if o: return f'partial concept mismatch ({len(o)} features opposite)'
    return 'below baseline, ranking weak'
out=[]
print('='*150)
print('PAIR-BY-PAIR TWO-WAY ANALYSIS — 28 pairs (3 same-capture excluded => 25 valid)')
print('='*150)
print(f'{"pair":<28}{"A->B":>8}{"B->A":>8}{"two-way":>10}   {"why not":<70}')
for a,b in itertools.combinations(D,2):
    if (a,b) in SAME or (b,a) in SAME:
        print(f'{a+" <-> "+b:<28}{"":>8}{"":>8}{"n/a":>10}   same underlying capture — not a cross-network pair')
        out.append({'a':a,'b':b,'twoway':'n/a','reason':'same underlying capture'}); continue
    ra,rb=M[(a,b)],M[(b,a)]
    pa,pb=ra['verdict'].startswith('PASS'),rb['verdict'].startswith('PASS')
    fa,fb=max(ra['rf_f1'],ra['dt_f1']),max(rb['rf_f1'],rb['dt_f1'])
    tw='BOTH' if (pa and pb) else ('one-way' if (pa or pb) else 'neither')
    if pa and pb: why='—'
    elif pa: why=f'reverse fails: {diag(b,a,rb)}'
    elif pb: why=f'forward fails: {diag(a,b,ra)}'
    else: why=f'A→B: {diag(a,b,ra)}  |  B→A: {diag(b,a,rb)}'
    print(f'{a+" <-> "+b:<28}{fa:>8.3f}{fb:>8.3f}{tw:>10}   {why:<70}')
    out.append({'a':a,'b':b,'a2b':round(fa,4),'b2a':round(fb,4),'a2b_pass':pa,'b2a_pass':pb,'twoway':tw,'reason':why,
                'benign_a':round(BEN[a],5),'benign_b':round(BEN[b],5),'opposite':len(opp(a,b)[0]),'dead':len(opp(a,b)[1])})
json.dump(out,open('/tmp/nf/pairs.json','w'),indent=1)
print('\n'+'='*150); print('PER-DATASET ROLE SUITABILITY'); print('='*150)
print(f'{"dataset":<13}{"benign%":>9}{"max feat AUC":>14}{"as SOURCE":>26}{"as TARGET":>26}   role')
for k in D:
    srcw=[b for b in D if (k,b) in M and M[(k,b)]['verdict'].startswith('PASS')]
    tgtw=[a for a in D if (a,k) in M and M[(a,k)]['verdict'].startswith('PASS')]
    nsrc=len([b for b in D if (k,b) in M and M[(k,b)]['verdict']!='n/a'])
    ntgt=len([a for a in D if (a,k) in M and M[(a,k)]['verdict']!='n/a'])
    role='SOURCE only' if srcw and not tgtw else ('TARGET only' if tgtw and not srcw else ('both' if srcw and tgtw else 'neither'))
    print(f'{k:<13}{100*BEN[k]:>8.2f}%{0.5+SIG[k]:>14.3f}{f"{len(srcw)}/{nsrc} targets":>26}{f"{len(tgtw)}/{ntgt} sources":>26}   {role}')
