"""Why do 3 directions pass under trees and fail under the NN? All three target NF-CIC2018.
Test the hypothesis: an MLP learns a smooth, near-monotone global function; a tree learns
axis-aligned boxes. If the source's monotone trend is REVERSED in the target, the smooth model
inverts while the tree can still isolate the right regions.
Discriminator: logistic regression is purely monotone/linear. If LR inverts where the tree does not,
the mechanism is monotone-trend reversal, not 'the NN is weak'."""
import pandas as pd, numpy as np, json, warnings
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score, f1_score
warnings.filterwarnings('ignore')
F=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']; NUM=F[1:]; PROTOS=['tcp','udp','icmp']
L=lambda n,s: pd.read_parquet(f'/tmp/p2/frozen/{s}_{n}.parquet')
def nnfeat(d):
    P=np.stack([(d['proto'].values==p).astype(float) for p in PROTOS]+[(~d['proto'].isin(PROTOS)).values.astype(float)],axis=1)
    return np.hstack([P,np.log1p(np.clip(d[NUM].values.astype(float),0,None))])
M={(r['source'],r['target']):r for r in json.load(open('/tmp/p2/matrix_v2.json')) if r['verdict']!='n/a'}
LOST=[('UNSW-NB15','NF-CIC2018'),('IoT-23','NF-CIC2018'),('TON_IoT','NF-CIC2018')]
KEPT=[('NF-ToN-IoT','NF-CIC2018'),('NF-BoT-IoT','NF-CIC2018'),('Bot-IoT','IoT-23'),('NF-BoT-IoT','NF-ToN-IoT')]

print('='*112)
print('TEST 1 — Rule 9 concept-shift screen: per-feature AUC computed WITHIN source vs WITHIN target')
print('='*112)
print(f'{"direction":<28}{"opposite":>10}{"which features flip":>52}')
def screen(a,b):
    A,B=L(a,'source'),L(b,'target'); out=[]
    for c in NUM:
        try:
            x,y=roc_auc_score(A.y.astype(int),A[c]),roc_auc_score(B.y.astype(int),B[c])
        except Exception: continue
        if (x-.5)*(y-.5)<0 and min(abs(x-.5),abs(y-.5))>0.05: out.append((c,x,y))
    return out
scr={}
for tag,pairs in (('LOST',LOST),('KEPT',KEPT)):
    for a,b in pairs:
        o=screen(a,b); scr[(a,b)]=o
        names=', '.join(f'{c}({x:.2f}->{y:.2f})' for c,x,y in o) or '—'
        print(f'[{tag[0]}] {a+" -> "+b:<24}{len(o):>8}   {names}')

print('\n'+'='*112)
print('TEST 2 — is the NN COLLAPSING to one class, or confidently BACKWARDS?')
print('='*112)
print(f'{"direction":<28}{"target attack%":>15}{"tree pred+%":>13}{"NN pred+%":>11}{"tree ROC":>10}{"NN ROC":>9}   read')
for tag,pairs in (('LOST',LOST),('KEPT',KEPT)):
    for a,b in pairs:
        r=M[(a,b)]; tr=max(r['rf_roc'],r['dt_roc']); tp=r['rf_pred_pos']
        read=('BACKWARDS' if r['nn_roc']<0.45 else ('near-random' if r['nn_roc']<0.55 else 'ok'))
        print(f'[{tag[0]}] {a+" -> "+b:<24}{100*r["target_attack_rate"]:>14.1f}%{100*tp:>12.1f}%{100*r["nn_pred_pos"]:>10.1f}%{tr:>10.3f}{r["nn_roc"]:>9.3f}   {read}')

print('\n'+'='*112)
print('TEST 3 — the discriminator: logistic regression (purely monotone) vs tree on the SAME pair')
print('If LR inverts where the tree does not, the mechanism is monotone-trend reversal.')
print('='*112)
print(f'{"direction":<28}{"tree ROC":>10}{"NN ROC":>9}{"LR ROC":>9}   verdict')
res=[]
for tag,pairs in (('LOST',LOST),('KEPT',KEPT)):
    for a,b in pairs:
        A,B=L(a,'source'),L(b,'target')
        Xa,ya=nnfeat(A),A.y.values.astype(int); Xb,yb=nnfeat(B),B.y.values.astype(int)
        sc=StandardScaler().fit(Xa)
        lr=LogisticRegression(max_iter=400,class_weight='balanced').fit(sc.transform(Xa),ya)
        lroc=roc_auc_score(yb,lr.predict_proba(sc.transform(Xb))[:,1])
        r=M[(a,b)]; tr=max(r['rf_roc'],r['dt_roc'])
        v=('monotone trend REVERSED (tree survives, smooth models invert)' if (lroc<0.5 and tr>0.6)
           else ('both agree' if abs(lroc-tr)<0.15 else 'partial'))
        print(f'[{tag[0]}] {a+" -> "+b:<24}{tr:>10.3f}{r["nn_roc"]:>9.3f}{lroc:>9.3f}   {v}')
        res.append({'source':a,'target':b,'group':tag,'tree_roc':round(tr,4),'nn_roc':r['nn_roc'],
                    'lr_roc':round(float(lroc),4),'opposite_features':[c for c,_,_ in scr[(a,b)]],'mechanism':v})
json.dump(res,open('/tmp/p2/diagnosis.json','w'),indent=1)

print('\n'+'='*112)
print('TEST 4 — what does NF-CIC2018 look like vs the sources that fail on it?')
print('='*112)
print(f'{"dataset":<13}{"role":<8}{"benign%":>9}' + ''.join(f'{c[:9]:>11}' for c in NUM))
for n,role in [('UNSW-NB15','source'),('IoT-23','source'),('TON_IoT','source'),
               ('NF-ToN-IoT','source'),('NF-BoT-IoT','source'),('NF-CIC2018','target')]:
    d=L(n,role); y=d.y.astype(int)
    aucs=[]
    for c in NUM:
        try: aucs.append(roc_auc_score(y,d[c]))
        except Exception: aucs.append(float('nan'))
    print(f'{n:<13}{role:<8}{100*(y==0).mean():>8.2f}%' + ''.join(f'{a:>11.3f}' for a in aucs))
print('\n(values are per-feature ROC-AUC vs the label WITHIN that dataset.')
print(' >0.5 = larger value means attack;  <0.5 = larger value means benign)')
