"""Summary of the independent code: many different train/test splits instead of the project's single split."""
import json,glob,csv,statistics as st
from collections import defaultdict
R=defaultdict(dict)
for f in glob.glob('/tmp/r2/indep/*_*.json'):
    n=f.split('/')[-1][:-5].split('_');src=n[1];mode='_'.join(n[2:-1])
    for r in json.load(open(f)):R[n[0],src,mode,r['variant']][r['seed']]=r
w=csv.writer(open('/tmp/r2/indep_summary.csv','w'));w.writerow('model_type source data variant target splits d_gap_mean d_gap_min d_gap_max d_gap_share_positive clear_95pct_corrected same_f1 cross_f1 same_f1_full cross_f1_full evadable_same evadable_cross evadable_same_full evadable_cross_full d_evade_gap_mean d_evade_gap_share_own_worse'.split())
rows=[];TC={20:2.093,5:2.776}
for (t,s,m,v),D in sorted(R.items()):
    full=R[t,s,m,'full' if t=='trees' else '128-64-32 full'];Ts=[k for k in next(iter(D.values())) if k not in('seed','variant','nodes','same')and isinstance(next(iter(D.values()))[k],dict)]
    for T in Ts:
        S=sorted(D);g=[(D[i]['same']['f1']-D[i][T]['f1'])-(full[i]['same']['f1']-full[i][T]['f1']) for i in S]
        e=[(D[i][T]['ev']-full[i][T]['ev'])-(D[i]['same']['ev']-full[i]['same']['ev']) for i in S if None not in(D[i][T]['ev'],full[i][T]['ev'],D[i]['same']['ev'],full[i]['same']['ev'])]
        M=lambda A,k,q:(lambda z:st.fmean(z) if z else float("nan"))([A[i][k][q] for i in S if A[i][k][q] is not None])
        base=v in('full','128-64-32 full');sd=st.stdev(g) if len(g)>1 else 0
        # repeated random splits overlap, so the variance uses the Nadeau-Bengio correction (1/n + test/train = 1/9)
        clear=(not base) and sd>0 and abs(st.fmean(g))>TC[len(g)]*sd*(1/len(g)+1/9)**.5
        row=[t,s,m,v,T,len(S),round(st.fmean(g),4),round(min(g),4),round(max(g),4),round(sum(x>0 for x in g)/len(g),2),clear,*(round(x,4) for x in(M(D,'same','f1'),M(D,T,'f1'),M(full,'same','f1'),M(full,T,'f1'),M(D,'same','ev'),M(D,T,'ev'),M(full,'same','ev'),M(full,T,'ev'),st.fmean(e) if e else 0)),round(sum(x<0 for x in e)/len(e),2) if e else '']
        w.writerow(row);rows.append(row)
        print(t[:4],s,'|',m,'|',v,'->',T,'n',len(S),f"gap {row[6]:+.4f} [{row[7]:+.3f},{row[8]:+.3f}] pos {row[9]} {'CLEAR' if clear else '-'} | F1 same {row[11]:.3f} cross {row[12]:.3f} | evadable own {100*row[15]:.1f} unseen {100*row[16]:.1f} | evgap {row[19]:+.3f} ownworse {row[20]}")
print(len(rows))
