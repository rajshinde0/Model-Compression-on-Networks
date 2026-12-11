import pandas as pd, numpy as np, glob, os, collections, warnings
warnings.filterwarnings('ignore')
D = '/mnt/user-data/uploads/EDI/Datasets/IOT_23/sampled'

def read_zeek(path):
    fields = None
    rows = []
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            if line.startswith('#'):
                if line.startswith('#fields'):
                    raw = line.rstrip('\r\n').split('\t')[1:]
                    # last cell may be "tunnel_parents   label   detailed-label" (space-joined)
                    fields = []
                    for c in raw:
                        fields.extend([x for x in c.split('   ') if x != ''])
                continue
            line = line.rstrip('\r\n')
            if not line: continue
            parts = []
            for c in line.split('\t'):
                parts.extend([x for x in c.split('   ') if x != ''])
            if len(parts) != len(fields):
                continue
            rows.append(parts)
    return pd.DataFrame(rows, columns=fields)

frames = []
for p in sorted(glob.glob(f'{D}/*.log')):
    d = read_zeek(p)
    d['capture'] = os.path.basename(p)
    frames.append(d)
    print(f'{os.path.basename(p):30s} rows={len(d):>8,}  labels={dict(collections.Counter(d["label"]))}')
iot = pd.concat(frames, ignore_index=True)
print(f'\nTOTAL rows: {len(iot):,}')
print('label:', iot['label'].value_counts().to_dict())
print('\ndetailed-label:'); print(iot['detailed-label'].value_counts().head(15).to_string())

# ---- align to TON_IoT naming ----
REN = {'id.orig_h':'src_ip','id.orig_p':'src_port','id.resp_h':'dst_ip','id.resp_p':'dst_port',
       'orig_bytes':'src_bytes','resp_bytes':'dst_bytes','orig_pkts':'src_pkts',
       'orig_ip_bytes':'src_ip_bytes','resp_pkts':'dst_pkts','resp_ip_bytes':'dst_ip_bytes'}
iot = iot.rename(columns=REN)
iot['y'] = (iot['label'].str.strip().str.lower() != 'benign').astype(int)
print('\nbinary y:', iot['y'].value_counts().to_dict())

F11 = ['proto','service','duration','src_bytes','dst_bytes','conn_state','missed_bytes',
       'src_pkts','src_ip_bytes','dst_pkts','dst_ip_bytes']
NUM11 = ['duration','src_bytes','dst_bytes','missed_bytes','src_pkts','src_ip_bytes','dst_pkts','dst_ip_bytes']
out = iot[F11+['y','capture','detailed-label']].copy()
for c in NUM11:
    out[c] = pd.to_numeric(out[c].replace('-', np.nan), errors='coerce')
for c in ['proto','service','conn_state']:
    out[c] = out[c].astype(str).str.strip().str.lower()
print('\nNaN per feature:', out[F11].isna().sum().to_dict())
print('conn_state values:', out['conn_state'].value_counts().to_dict())
print('service values:', out['service'].value_counts().head(10).to_dict())
print('proto:', out['proto'].value_counts().to_dict())
out.to_parquet('/tmp/gate1/iot23.parquet')
print('\nsaved iot23.parquet')
