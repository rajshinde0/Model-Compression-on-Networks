import pandas as pd, numpy as np, warnings, collections
warnings.filterwarnings('ignore')
B = '/mnt/user-data/uploads/EDI/Datasets/BOT_IOT/__Dataset/5%/All features'
COLS6 = ['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']
use = ['pkSeqID','proto','dur','sbytes','dbytes','spkts','dpkts','attack','category','subcategory']

parts = []
for i in (1,2,3,4):
    f = f'{B}/UNSW_2018_IoT_Botnet_Full5pc_{i}.csv'
    d = pd.read_csv(f, usecols=use, low_memory=False)
    d['file'] = i
    parts.append(d)
    print(f'file {i}: {len(d):>9,} rows | benign {int((d.attack==0).sum()):>5} | pkSeqID {d.pkSeqID.min()}-{d.pkSeqID.max()}')
bot = pd.concat(parts, ignore_index=True)
print(f'\nTOTAL: {len(bot):,} rows')
print('attack:', bot['attack'].value_counts().to_dict())
print('category:', bot['category'].value_counts().to_dict())
print('\nsubcategory:'); print(bot['subcategory'].value_counts().to_string())

bot = bot.rename(columns={'dur':'duration','sbytes':'src_bytes','dbytes':'dst_bytes',
                          'spkts':'src_pkts','dpkts':'dst_pkts','attack':'y'})
for c in COLS6[1:]:
    bot[c] = pd.to_numeric(bot[c], errors='coerce')
bot['proto'] = bot['proto'].astype(str).str.strip().str.lower()
bot['y'] = pd.to_numeric(bot['y'], errors='coerce')
print('\nNaN per col:', bot[COLS6].isna().sum().to_dict())
bot = bot.dropna(subset=COLS6[1:]+['y']).reset_index(drop=True)
print('after dropna:', len(bot))
print('proto:', bot['proto'].value_counts().to_dict())
print(f'dup% on 6feat+y: {100*bot.duplicated(subset=COLS6+["y"]).mean():.2f}')
d = bot.drop_duplicates(subset=COLS6+['y'])
print(f'after dedup: {len(d):,} rows | benign {int((d.y==0).sum())} | attack {int((d.y==1).sum())}')

bot[COLS6+['y','category','subcategory','file']].to_parquet('/tmp/gate1/bot_real.parquet')
print('saved bot_real.parquet')
