import json,glob,csv,statistics as st,math,collections
R=[r for f in glob.glob('splits/*.json') for r in json.load(open(f))]
print(len(R))
from scipy.stats import t as T
idx={(r['family'],r['source'],r['mode'],r['variant'],r['split']):r for r in R}
print(collections.Counter((k[0],k[1],k[2],k[3]) for k in idx).most_common()[-1])
TG={'Bot-IoT':['IoT-23','TON_IoT'],'NF-BoT-IoT':['NF-ToN-IoT','NF-CIC2018','NF-UNSW'],'NF-ToN-IoT':['NF-CIC2018']}
def ci(v):
    n=len(v);m=st.fmean(v);s=st.stdev(v)
    h=T.ppf(.975,n-1)*s*math.sqrt(1/n+1/9);return m,s,h
rows=[]
keys=sorted({k[:4] for k in idx})
for fam,src,mode,var in keys:
    S=sorted(k[4] for k in idx if k[:4]==(fam,src,mode,var))
    tgts=[t for t in idx[(fam,src,mode,var,S[0])] if t in('IoT-23','TON_IoT','NF-ToN-IoT','NF-CIC2018','NF-UNSW','NF-UNSW-NB15','UNSW-NB15')]
    for t in tgts:
        q=[idx[(fam,src,mode,var,s)] for s in S];p=[idx[(fam,src,mode,'full',s)] for s in S]
        g=lambda r:r['same']['f1']-r[t]['f1']
        eo=[r['same']['ev'] for r in q];ec=[r[t]['ev'] for r in q]
        eop=[r['same']['ev'] for r in p];ecp=[r[t]['ev'] for r in p]
        row=dict(family=fam,source=src,data=mode,variant=var,target=t,splits=len(S),same_f1=st.fmean(r['same']['f1'] for r in q),cross_f1=st.fmean(r[t]['f1'] for r in q),
          evadable_own_mean=st.fmean(eo),evadable_own_min=min(eo),evadable_own_max=max(eo),
          evadable_unseen_mean=st.fmean(x for x in ec if x is not None),evadable_unseen_min=min(x for x in ec if x is not None),evadable_unseen_max=max(x for x in ec if x is not None))
        if var!='full':
            d=[g(a)-g(b) for a,b in zip(q,p)];m,s,h=ci(d)
            de=[(a-b)-(c-e) for a,b,c,e in zip(ec,ecp,eo,eop)]
            m2,s2,h2=ci(de)
            row.update(d_gap_mean=m,d_gap_min=min(d),d_gap_max=max(d),splits_widened=sum(x>0 for x in d),clear_gap=abs(m)>h,
              d_evade_own=st.fmean(a-b for a,b in zip(eo,eop)),d_evade_unseen=st.fmean(a-b for a,b in zip(ec,ecp)),d_evade_gap_mean=m2,splits_own_hurt_more=sum(x<0 for x in de),clear_evade_gap=abs(m2)>h2)
        rows.append(row)
F=[]
for r in rows:
    for k in r:
        if k not in F:F.append(k)
w=csv.DictWriter(open('splits_summary.csv','w',newline=''),F);w.writeheader()
for r in rows:w.writerow({k:(round(v,4) if isinstance(v,float) else v) for k,v in r.items()})
w=csv.writer(open('splits_per_split.csv','w',newline=''));w.writerow('family source data variant split network macro_f1 evadable detected benign_rows'.split())
for k in sorted(idx):
    r=idx[k]
    for n in r:
        if isinstance(r[n],dict):w.writerow([k[0],k[1],k[2],k[3],k[4],k[1]+' (own)' if n=='same' else n,round(r[n]['f1'],4),None if r[n]['ev'] is None else round(r[n]['ev'],4),r[n]['detected'],r[n]['benign']])
for r in rows:
    print(r['family'][:9],r['source'],r['data'],r['variant'],r['target'],r['splits'],'F1 %.3f/%.3f'%(r['same_f1'],r['cross_f1']),'ev own %.3f [%.2f,%.2f] uns %.3f [%.2f,%.2f]'%tuple(r[k] for k in('evadable_own_mean','evadable_own_min','evadable_own_max','evadable_unseen_mean','evadable_unseen_min','evadable_unseen_max')),end='')
    if 'd_gap_mean' in r:print(' | dgap %+.3f w%d %s | dev own %+.3f uns %+.3f gap %+.3f own>%d %s'%(r['d_gap_mean'],r['splits_widened'],'CLEAR' if r['clear_gap'] else '',r['d_evade_own'],r['d_evade_unseen'],r['d_evade_gap_mean'],r['splits_own_hurt_more'],'CLEAR' if r['clear_evade_gap'] else ''))
    else:print()
print('--- bot tree per split')
for s in range(20):
    print(s,[(v,round(idx[('tree','Bot-IoT','asis',v,s)]['same']['ev'],3),round(idx[('tree','Bot-IoT','asis',v,s)]['IoT-23']['ev'],3),round(idx[('tree','Bot-IoT','asis',v,s)]['TON_IoT']['ev'],3)) for v in('full','ccp40','ccp60','ccp80')])
