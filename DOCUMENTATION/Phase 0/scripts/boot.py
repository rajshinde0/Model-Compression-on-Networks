import pandas as pd, numpy as np, json, warnings
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score
warnings.filterwarnings('ignore')
COLS6=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']
ton=pd.read_parquet('/tmp/gate1/ton.parquet');kag=pd.read_parquet('/tmp/gate1/kag.parquet');bot=pd.read_parquet('/tmp/gate1/bot.parquet')
def prep(d):
    X=d[COLS6].copy();X['proto']=X['proto'].map({'tcp':0,'udp':1,'icmp':2}).fillna(3).astype(int);return X.values.astype(float)
def dd(d): return d.drop_duplicates(subset=COLS6+['y']).reset_index(drop=True)
TON=dd(pd.concat([ton,kag],ignore_index=True)).sample(250000,random_state=7).reset_index(drop=True);BOT=dd(bot)
m=RandomForestClassifier(n_estimators=120,random_state=0,n_jobs=-1,min_samples_leaf=5,class_weight='balanced').fit(prep(TON),TON['y'].values)
yp=m.predict(prep(BOT)); yt=BOT['y'].values
rng=np.random.default_rng(0); bs=[]
for _ in range(2000):
    i=rng.integers(0,len(yt),len(yt)); bs.append(f1_score(yt[i],yp[i],average='macro',zero_division=0))
bs=np.array(bs); lo,hi=np.percentile(bs,[2.5,97.5])
print('='*70);print('7. BOOTSTRAP CI on CROSS-NETWORK macro-F1 (TON_IoT -> Bot-IoT)');print('='*70)
print(f'  point estimate      = {f1_score(yt,yp,average="macro",zero_division=0):.4f}')
print(f'  95% bootstrap CI    = [{lo:.4f}, {hi:.4f}]   width = {hi-lo:.4f}')
print(f'  benign rows driving the benign half of macro-F1: {int((yt==0).sum())}')
print(f'\n  => any compression-induced change SMALLER than {hi-lo:.3f} macro-F1 is')
print(f'     indistinguishable from test-set sampling noise in this direction.')
json.dump({'point':float(f1_score(yt,yp,average='macro',zero_division=0)),'lo':float(lo),'hi':float(hi),
           'width':float(hi-lo),'n_benign':int((yt==0).sum())},open('/tmp/gate1/boot.json','w'),indent=1)
