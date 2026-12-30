"""Does pruning remove attacker-controlled splits more than the others? Trees of the main study, 20 splits, 3 model seeds."""
import json,glob,joblib,re,statistics as st,sys
from collections import defaultdict
D='/tmp/ed/removed/DOCUMENTATION/';G=defaultdict(list)
def tree(p):
    b=joblib.load(p);m=b
    if isinstance(b,dict):m=b.get('model') or b.get('clf') or next(v for v in b.values() if hasattr(v,'tree_'))
    if hasattr(m,'steps'):m=m.steps[-1][1]
    return b,m.tree_
fs=sorted(glob.glob(D+'**/decision_tree_*',recursive=True));print(len(fs),fs[:3])
b,t=tree(fs[0]);print({k:(v if not hasattr(v,'tree_') else 'model') for k,v in b.items()} if isinstance(b,dict) else type(b),t.n_features,t.node_count)
CTRL={1,2,4} # duration, src_bytes, src_pkts (order proto, duration, src_bytes, dst_bytes, src_pkts, dst_pkts)
R=defaultdict(lambda:defaultdict(list))
for f in fs:
    m=re.search(r'default_(.+?)_s7-(\d+)-(\d+)(?:__ccp-(\d+))?\.joblib',f)
    if not m or '__' in f and not m[4]:continue
    s,sp,md,l=m[1],int(m[2]),int(m[3]),m[4] or '0';t=tree(f)[1];F=[x for x in t.feature if x>=0];R[s,l][sp].append((t.node_count,len(F),sum(x in CTRL for x in F)))
rows=[]
for k in sorted(R):
    v={sp:[st.fmean(x[i] for x in a) for i in range(3)] for sp,a in R[k].items()};n=[a[0] for a in v.values()];sh=[a[2]/a[1] for a in v.values()]
    rows.append(dict(source=k[0],pruned=int(k[1])/100,splits=len(v),nodes=round(st.fmean(n),1),tests=round(st.fmean(a[1] for a in v.values()),1),attacker_controlled_tests=round(st.fmean(a[2] for a in v.values()),1),share=round(st.fmean(sh),3),share_low=round(min(sh),3),share_high=round(max(sh),3)))
    print(rows[-1])
print('split 11 seed 0 unpruned',[(k,R[k][11][0]) for k in sorted(R) if k[0]=='Bot-IoT'])
json.dump(rows,open('/tmp/ed/tree_splits.json','w'))
