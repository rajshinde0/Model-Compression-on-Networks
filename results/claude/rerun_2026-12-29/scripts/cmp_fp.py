import json,glob,statistics as st,collections
rec=json.load(open('clean/DOCUMENTATION/Phase 1/scripts/results_phase1_matrix.json'))
rec=rec if isinstance(rec,list) else next(v for v in rec.values() if isinstance(v,list))
K=lambda r:(r['family'],r['architecture'],r['source'],r['target'],r['seeds']['split'],r['seeds']['model'],r['seeds']['sample'])
R={K(r):r for r in rec};print(len(rec),len(R))
for pat in('asis','drop','mag'):
    N=[r for f in glob.glob(f'out3/{pat}_*.json') for r in json.load(open(f))['phase1']]
    print(pat,len(N))
    g=collections.defaultdict(list)
    miss=0;ex=0
    for r in N:
        o=R.get(K(r))
        if not o:miss+=1;continue
        d=r['macro_f1_at_0.5']-o['macro_f1_at_0.5'];ex+=d==0
        g[K(r)[1:4]].append((r['macro_f1_at_0.5'],o['macro_f1_at_0.5'],r['trivial_baseline']))
    print('missing',miss,'exact',ex)
    for k,v in sorted(g.items()):
        a=[x[0] for x in v];b=[x[1] for x in v]
        print(k,len(v),'new %.3f sd %.3f  published %.3f sd %.3f  maxdiff %.3f triv %.3f'%(st.fmean(a),st.stdev(a),st.fmean(b),st.stdev(b),max(abs(x-y) for x,y in zip(a,b)),st.fmean(x[2] for x in v)))
