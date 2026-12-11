import pandas as pd, numpy as np, warnings
warnings.filterwarnings('ignore')
U = '/mnt/user-data/uploads/EDI/Datasets'
COLS6 = ['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']
ton_use = ['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts','label','type']

tons = []
for f in ['Network_dataset_1.csv','Network_dataset_12.csv']:
    d = pd.read_csv(f'{U}/TON_IOT[USNW]/Processed_datasets/Processed_Network_dataset/{f}',
                    usecols=ton_use, low_memory=False); d['src'] = f; tons.append(d)
kag = pd.read_csv(f'{U}/TON_IOT[Kaggle]/train_test_network.csv', usecols=ton_use, low_memory=False)
kag['src'] = 'kaggle'
print('kaggle types:', kag['type'].value_counts().to_dict())

ton = pd.concat(tons, ignore_index=True).rename(columns={'label':'y'})
kag = kag.rename(columns={'label':'y'})

bots = []
for f in ['Data_exfiltration.csv','DDoS_HTTP.csv','Keylogging.csv']:
    d = pd.read_csv(f'{U}/BOT_IOT/Ground Truth/{f}', sep=';', encoding='latin-1', low_memory=False,
                    usecols=['proto','dur','sbytes','dbytes','spkts','dpkts','attack','category','subcategory'])
    d['src'] = f; bots.append(d)
bot = pd.concat(bots, ignore_index=True).rename(columns={
    'dur':'duration','sbytes':'src_bytes','dbytes':'dst_bytes','spkts':'src_pkts','dpkts':'dst_pkts','attack':'y'})

def clean(df, extra):
    df = df[COLS6+['y','src']+extra].copy()
    for c in COLS6[1:]:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    df['proto'] = df['proto'].astype(str).str.strip().str.lower()
    df['y'] = pd.to_numeric(df['y'], errors='coerce')
    return df.dropna(subset=COLS6[1:]+['y']).reset_index(drop=True)

ton = clean(ton, ['type']); kag = clean(kag, ['type']); bot = clean(bot, ['category','subcategory'])
for n,d in [('TON-shards',ton),('TON-kaggle',kag),('BOT-gt',bot)]:
    print(f'{n}: {len(d)} rows, dup% on 6feat+y = {round(100*d.duplicated(subset=COLS6+["y"]).mean(),2)}')

ton.to_parquet('/tmp/gate1/ton.parquet'); kag.to_parquet('/tmp/gate1/kag.parquet'); bot.to_parquet('/tmp/gate1/bot.parquet')
print('saved')
