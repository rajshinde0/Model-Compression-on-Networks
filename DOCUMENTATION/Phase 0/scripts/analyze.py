import pandas as pd, numpy as np, json, warnings
from scipy.stats import ks_2samp
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import cross_val_score, StratifiedKFold, train_test_split
from sklearn.metrics import f1_score, roc_auc_score, classification_report, balanced_accuracy_score, confusion_matrix
warnings.filterwarnings('ignore')
RS = 42
COLS6 = ['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']
NUM = COLS6[1:]

ton = pd.read_parquet('/tmp/gate1/ton.parquet')
kag = pd.read_parquet('/tmp/gate1/kag.parquet')
bot = pd.read_parquet('/tmp/gate1/bot.parquet')
out = {}

# ============ 1. per-feature distribution comparison ============
print('='*70); print('1. PER-FEATURE DISTRIBUTION COMPARISON (TON_IoT vs Bot-IoT)'); print('='*70)
rng = np.random.default_rng(RS)
ton_s = ton.sample(min(50000, len(ton)), random_state=RS)
bot_s = bot.sample(min(50000, len(bot)), random_state=RS)
rows = []
for c in NUM:
    a, b = ton_s[c].values.astype(float), bot_s[c].values.astype(float)
    ks = ks_2samp(a, b)
    rows.append({'feature': c, 'KS_stat': round(ks.statistic,4), 'p': f'{ks.pvalue:.2e}',
                 'TON_med': round(float(np.median(a)),3), 'BOT_med': round(float(np.median(b)),3),
                 'TON_p90': round(float(np.percentile(a,90)),1), 'BOT_p90': round(float(np.percentile(b,90)),1),
                 'TON_max': round(float(a.max()),1), 'BOT_max': round(float(b.max()),1)})
ksdf = pd.DataFrame(rows)
print(ksdf.to_string(index=False))
out['ks'] = rows

print('\nproto shares:')
pp = pd.DataFrame({'TON_%': 100*ton['proto'].value_counts(normalize=True),
                   'BOT_%': 100*bot['proto'].value_counts(normalize=True)}).fillna(0).round(3)
print(pp.to_string())

# ============ 2. DOMAIN CLASSIFIER ============
print('\n'+'='*70); print('2. DOMAIN CLASSIFIER  (can a model tell WHICH DATASET a row came from,'); print('   using ONLY the 6 shared features? AUC ~1.0 => testbed fingerprint dominates)'); print('='*70)

def prep(df):
    X = df[COLS6].copy()
    X['proto'] = X['proto'].map({'tcp':0,'udp':1,'icmp':2}).fillna(3).astype(int)
    return X.values.astype(float)

def domain_test(dfa, dfb, na, nb, label):
    n = min(len(dfa), len(dfb), 20000)
    A = dfa.sample(n, random_state=RS); B = dfb.sample(n, random_state=RS)
    X = np.vstack([prep(A), prep(B)]); y = np.r_[np.zeros(n), np.ones(n)]
    clf = RandomForestClassifier(n_estimators=200, random_state=RS, n_jobs=-1, min_samples_leaf=5)
    auc = cross_val_score(clf, X, y, cv=StratifiedKFold(5, shuffle=True, random_state=RS),
                          scoring='roc_auc', n_jobs=-1)
    clf.fit(X, y)
    imp = dict(zip(COLS6, np.round(clf.feature_importances_,3)))
    print(f'\n{label}\n  n per side = {n}\n  domain AUC = {auc.mean():.4f} +/- {auc.std():.4f}')
    print(f'  feature importance: {imp}')
    return {'label': label, 'n': int(n), 'auc': round(float(auc.mean()),4), 'std': round(float(auc.std()),4), 'imp': {k:float(v) for k,v in imp.items()}}

out['domain'] = []
out['domain'].append(domain_test(ton, bot, 'TON','BOT', 'A) ALL TON_IoT(shards) vs ALL Bot-IoT(GT)'))
out['domain'].append(domain_test(kag, bot, 'KAG','BOT', 'B) ALL TON_IoT(kaggle) vs ALL Bot-IoT(GT)'))
# matched-attack control: same attack concept both sides
ton_ddos = pd.concat([ton[ton['type']=='ddos'], kag[kag['type']=='ddos']])
bot_ddos = bot[bot['category']=='DDoS']
out['domain'].append(domain_test(ton_ddos, bot_ddos, 'TONddos','BOTddos',
    'C) CONTROL: TON_IoT ddos ONLY vs Bot-IoT DDoS ONLY (attack type matched)'))
# matched benign control
ton_n = pd.concat([ton[ton['y']==0], kag[kag['y']==0]])
bot_n = bot[bot['y']==0]
out['domain'].append(domain_test(ton_n, bot_n, 'TONnorm','BOTnorm',
    'D) CONTROL: TON_IoT benign ONLY vs Bot-IoT benign ONLY (label matched)'))

# ============ 3. CROSS-NETWORK TRANSFER PROBE ============
print('\n'+'='*70); print('3. CROSS-NETWORK TRANSFER PROBE (binary benign vs attack, 6 shared features)'); print('='*70)

def dedup(df): return df.drop_duplicates(subset=COLS6+['y']).reset_index(drop=True)

def evalr(name, ytrue, ypred):
    mf1 = f1_score(ytrue, ypred, average='macro', zero_division=0)
    ba  = balanced_accuracy_score(ytrue, ypred)
    acc = (ytrue==ypred).mean()
    cm  = confusion_matrix(ytrue, ypred, labels=[0,1])
    print(f'\n  {name}')
    print(f'    macro-F1 = {mf1:.4f}   balanced-acc = {ba:.4f}   raw-acc = {acc:.4f}')
    print(f'    confusion [rows=true 0/1, cols=pred 0/1]:\n      {cm.tolist()}')
    print('    ' + classification_report(ytrue, ypred, labels=[0,1], target_names=['benign','attack'],
                                         zero_division=0, digits=3).replace('\n','\n    '))
    return {'eval': name, 'macro_f1': round(float(mf1),4), 'bal_acc': round(float(ba),4),
            'acc': round(float(acc),4), 'cm': cm.tolist()}

TON = dedup(pd.concat([ton, kag], ignore_index=True))
BOT = dedup(bot)
print(f'\nAfter dedup: TON = {len(TON)} rows (benign {int((TON.y==0).sum())} / attack {int((TON.y==1).sum())})')
print(f'             BOT = {len(BOT)} rows (benign {int((BOT.y==0).sum())} / attack {int((BOT.y==1).sum())})')

res = []
for mname, mk in [('DecisionTree(d=8)', lambda: DecisionTreeClassifier(max_depth=8, random_state=RS, class_weight='balanced')),
                  ('RandomForest(200)', lambda: RandomForestClassifier(n_estimators=200, random_state=RS, n_jobs=-1, min_samples_leaf=5, class_weight='balanced'))]:
    print('\n'+'-'*66); print(f'MODEL: {mname}'); print('-'*66)
    # TON -> TON (same network baseline)
    Xtr, Xte, ytr, yte = train_test_split(prep(TON), TON['y'].values, test_size=0.3, random_state=RS, stratify=TON['y'])
    m = mk().fit(Xtr, ytr)
    res.append({'model':mname, **evalr('SAME-network: train TON / test TON (held-out)', yte, m.predict(Xte))})
    # TON -> BOT (cross)
    mfull = mk().fit(prep(TON), TON['y'].values)
    res.append({'model':mname, **evalr('CROSS: train TON_IoT -> test Bot-IoT', BOT['y'].values, mfull.predict(prep(BOT)))})
    # BOT -> BOT
    Xtr2, Xte2, ytr2, yte2 = train_test_split(prep(BOT), BOT['y'].values, test_size=0.3, random_state=RS, stratify=BOT['y'])
    m2 = mk().fit(Xtr2, ytr2)
    res.append({'model':mname, **evalr('SAME-network: train Bot-IoT / test Bot-IoT (held-out)', yte2, m2.predict(Xte2))})
    # BOT -> TON (cross, reverse direction)
    m2f = mk().fit(prep(BOT), BOT['y'].values)
    tsamp = TON.sample(min(200000, len(TON)), random_state=RS)
    res.append({'model':mname, **evalr('CROSS: train Bot-IoT -> test TON_IoT', tsamp['y'].values, m2f.predict(prep(tsamp)))})

out['transfer'] = res
json.dump(out, open('/tmp/gate1/results.json','w'), indent=1)
print('\n\nsaved results.json')
