import json,glob,os,statistics as st;IN=os.environ.get('ED_IN','/tmp/ed/out')
from collections import defaultdict
def go(rows,name):
    G=defaultdict(dict);U={}
    for r in rows:
        if r['evasion_rate'] is None or r['threshold']!='fixed_0.5':continue
        k=(r['variant_id'],r['pool'],r.get('split'))
        if r['direction']=='all':G[k][r['eps']]=r['evasion_rate']
        elif r['direction']=='all_union':U[k]=r['evasion_rate']
    K=[k for k in U if len(G[k])==6];u=st.fmean(U[k] for k in K);m=st.fmean(max(G[k].values()) for k in K);l=st.fmean(G[k][max(G[k])] for k in K);print(name,len(K),'union %.3f best single budget %.3f ratio %.2f | largest budget %.3f ratio %.2f'%(u,m,u/m,l,u/l))
    c=defaultdict(list)
    for k in K:c[k[0].split('_s7')[0]+'|'+k[0].split('__')[-1]+'|'+k[1]].append((U[k],max(G[k].values()),G[k][max(G[k])]))
    w=[(st.fmean(a for a,_,_ in v)/st.fmean(b for _,b,_ in v),n) for n,v in c.items() if st.fmean(b for _,b,_ in v)>.02];print('   largest per-cell ratio',max(w),'median',round(st.median(x for x,_ in w),2))
go(json.load(open('/tmp/r2/fx/orig/DOCUMENTATION/Security/scripts/results_evasion_records.json'))['records'],'paper data')
for m in('removed','repaired'):
    R=[r for f in glob.glob(f'{IN}/{m}_*.json')+(glob.glob(f'{IN}/removed_Bot*.json') if m=='repaired' else []) for r in json.load(open(f))['evasion']];go(R,m)
