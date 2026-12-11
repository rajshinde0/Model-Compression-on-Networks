"""Rebuild TON_IoT per 06 Rule 2: read by header NAME across ALL 23 shards, then verify
attack-type coverage per Rule 8. The previous freeze used shards 1 and 12 only."""
import pandas as pd, numpy as np, os, re, warnings, collections, time
warnings.filterwarnings('ignore')
D='/mnt/user-data/uploads/EDI/Datasets/TON_IOT[USNW]/Processed_datasets/Processed_Network_dataset'
USE=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts','label','type']
files=sorted([os.path.join(D,f) for f in os.listdir(D) if re.fullmatch(r'Network_dataset_\d+\.csv',f)], key=lambda p:int(re.search(r'_(\d+)\.csv',p).group(1)))
assert len(files)==23, len(files)
EVERY=12                       # systematic 1-in-12 across every shard
parts=[]; t0=time.time()
print(f'{"shard":>6}{"rows":>10}{"kept":>9}{"cols":>6}  types present')
for f in files:
    n=int(re.search(r'_(\d+)\.csv',f).group(1))
    hdr=pd.read_csv(f,nrows=0)
    d=pd.read_csv(f,usecols=USE,low_memory=False)      # by NAME — shard 6's extra `uid` is ignored
    d=d.iloc[::EVERY].copy(); d['shard']=n
    parts.append(d)
    ty=sorted(d['type'].astype(str).str.strip().unique())
    print(f'{n:>6}{len(hdr.columns):>10}{len(d):>9,}{len(hdr.columns):>6}  {",".join(ty)}')
ton=pd.concat(parts,ignore_index=True)
print(f'\nconcat: {len(ton):,} rows from 23 shards in {time.time()-t0:.0f}s')

ton=ton.rename(columns={'label':'y'})
for c in ['duration','src_bytes','dst_bytes','src_pkts','dst_pkts']:
    ton[c]=pd.to_numeric(ton[c].replace('-',np.nan),errors='coerce').replace([np.inf,-np.inf],np.nan).fillna(0.0)
ton['proto']=ton['proto'].astype(str).str.strip().str.lower()
ton['y']=pd.to_numeric(ton['y'],errors='coerce')
ton=ton.dropna(subset=['y']).reset_index(drop=True)
ton['type']=ton['type'].astype(str).str.strip()

print(f'\nRULE 8 — attack-type coverage across all 23 shards:')
vc=ton['type'].value_counts()
for k,v in vc.items(): print(f'  {k:<14}{v:>9,}  {100*v/len(ton):5.2f}%')
print(f'\ndistinct types: {len(vc)}   benign: {int((ton.y==0).sum()):,} ({100*(ton.y==0).mean():.2f}%)')
print(f'proto: {ton["proto"].value_counts().head(6).to_dict()}')
print(f'dup% on 6feat+y: {100*ton.duplicated(subset=["proto","duration","src_bytes","dst_bytes","src_pkts","dst_pkts","y"]).mean():.2f}')
ton.to_parquet('/tmp/p1/ton23.parquet',index=False)
print(f'\nsaved /tmp/p1/ton23.parquet  ({len(ton):,} rows)')

# what the OLD freeze had, for the comparison
old=pd.concat([pd.read_parquet('/tmp/gate1/ton.parquet'),pd.read_parquet('/tmp/gate1/kag.parquet')],ignore_index=True)
ovc=old['type'].astype(str).str.strip().value_counts()
print(f'\nOLD freeze (shards 1+12 + Kaggle derivative): {len(old):,} rows, {len(ovc)} distinct types')
print(f'  types: {sorted(ovc.index.tolist())}')
print(f'  MISSING from old, present in new: {sorted(set(vc.index)-set(ovc.index))}')
