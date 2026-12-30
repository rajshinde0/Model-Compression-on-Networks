"""Like-for-like gain of the 16-query attacker: same model, same test pool, both at their best budget (or same budget)."""
import json,sys,glob,statistics as st
from collections import defaultdict
S='/tmp/r2/clean/DOCUMENTATION/Security/scripts/';sys.path.insert(0,S);import evasion_analyse as ea
def paired(R,srcs=None):
    if srcs:R=[r for r in R if r['source'] in srcs]
    nb={(r['family'],r['technique'],r['level'],r['kind'],r['pool'],r['seed'],r['architecture'],r['source']):r['evasion_best'] for r in ea.build_seed_rows(R) if r['threshold']=='fixed_0.5'}
    sb=defaultdict(list);same=defaultdict(dict)
    for r in R:
        k=(r['family'],r['technique'],r['level'],r['kind'],r['pool'],r['seed'],r['architecture'],r['source'])
        if r['evasion_rate'] is None:continue
        if r['direction']=='search':sb[k].append(r['evasion_rate'])
        if r['threshold']=='fixed_0.5' and r['direction'] in('search','all'):same[(k,r['eps'])][r['direction']]=r['evasion_rate']
    p=[(k,max(v),nb[k]) for k,v in sb.items() if nb.get(k) is not None]
    return p,same
def rep(R,lab,srcs=None):
    p,same=paired(R,srcs);g=[a-b for _,a,b in p];G=defaultdict(list)
    for (k,a,b) in p:G[k[:4]].append(a-b)
    m=[st.fmean(v) for v in G.values()]
    e=[v['search']-v['all'] for v in same.values() if len(v)==2]
    print(f"{lab}: model-pool pairs {len(g)}, no-feedback best mean {st.fmean(b for *_,b in p):.4f}, 16-query best mean {st.fmean(a for _,a,_ in p):.4f}, paired gain mean {st.fmean(g):+.4f} median {st.median(g):+.4f} min {min(g):+.4f} max {max(g):+.4f}, gain<0 in {sum(x<0 for x in g)}")
    print(f"   {len(m)} groups as in the paper: mean of group means {st.fmean(m):+.4f}, max {max(m):+.4f}, min {min(m):+.4f}; at equal budget vs 'all' {st.fmean(e):+.4f}")
    F=defaultdict(list)
    for k,a,b in p:F[k[0]].append((a,b))
    print('   by family',{f:(round(st.fmean(a for a,_ in v),3),round(st.fmean(b for _,b in v),3),len(v)) for f,v in F.items()})
    s=ea.build_seed_rows(R if not srcs else [r for r in R if r['source'] in srcs]);x=ea.search_rows(R if not srcs else [r for r in R if r['source'] in srcs],s);q=[r['search']-r['nofeedback'] for r in x if r['search'] is not None and r['nofeedback'] is not None]
    print(f"   project's own formula: mean {st.fmean(q):+.4f} max {max(q):+.4f} ({len(q)} groups)")
if __name__=='__main__':
    rec=json.load(open(S+'results_evasion_records.json'))['records'];new=json.load(open('/tmp/r2/sec/ws_evasion_0.json'))['records']
    NF=('NF-BoT-IoT','NF-ToN-IoT')
    rep(rec,'published');rep(new,'rerun, original data');rep(rec,'published, NF only',NF);rep(new,'rerun original, NF only',NF)
    for m in('drop','mag'):
        fs=sorted(glob.glob(f'/tmp/r2/sec/{m}_evasion_*.json'))
        if fs:rep([r for f in fs for r in json.load(open(f))['records']],f'{m} ({len(fs)} shards)')
