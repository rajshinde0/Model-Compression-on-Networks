"""Verdict table with the project's own rule (tradeoff.py, RULE and verdict() unchanged), fed with the 20-split results.
Pi latency is the recorded measurement. File sizes are the average over the new files. Two columns are added that the project's
rule does not look at (verdict_with_own_accuracy counts an established own-network F1 drop as an accuracy penalty): own-network F1 change, and the number of splits on which own-network F1 fell below 0.55."""
import sys,json,os,csv,statistics as st
from collections import defaultdict,Counter
sys.argv=[sys.argv[0]]+(sys.argv[1:] or ['/tmp/ed/res'])
import analyse as an,extra
sys.path.insert(0,'/tmp/r2/clean/DOCUMENTATION/Phase 5/scripts');import tradeoff as T
K=lambda r:(r['family'],r['architecture'],r['technique'],r['level'])
def build():
    F=extra.run();out={}
    for m,z in an.S.items():
        by=defaultdict(list);[by[K(r)].append(r['file_bytes']) for x in an.RUN[m] for r in x['accounting']]
        by={k:st.fmean(v) for k,v in by.items()};cost=T.collect_cost();acc,rob,rows={},{},[]
        for r in z['acc']:acc.setdefault(K(r),[]).append(r)
        ev=defaultdict(list);[ev[K(r)].append(r) for r in z['ev'] if r['threshold']=='fixed_0.5'];un=defaultdict(list);[un[K(r)].append(r) for r in z['un']]
        for k in sorted(set(cost)|set(acc),key=lambda x:(x[0],x[1],x[2],-1 if x[3] is None else x[3])):
            if k[2] in an.FP:continue
            c=dict(cost[k]) if k in cost else None;par=(k[0],k[1],'fp32_tflite' if k[0]=='keras_mlp' else 'fp32',None)
            if c and k in by:c['bytes_saved_recorded']=c['bytes_saved'];c['bytes_saved']=by[par]-by[k];c['file_bytes']=by[k]
            a=acc.get(k);A=None if a is None else dict(is_worse=any(r['established'] and r['mean']>0 for r in a),n_established_worse=sum(r['established'] and r['mean']>0 for r in a),n_direction_cells=len(a))
            e=ev.get(k);R=None if e is None else dict(evade_worse=sum(r['established'] and r['mean']>0 for r in e),unreach_worse=sum(r['established'] and r['mean']<0 for r in un.get(k,[])));
            if R:R['n_established_worse']=R['evade_worse']+R['unreach_worse'];R['is_worse']=R['n_established_worse']>0
            v,why=T.verdict(c,A,R);own=[r for r in F[m] if K(r)==k and r['kind']=='same']
            drop=any(r['established'] and r['mean']<0 for r in own);v2,why2=T.verdict(c,None if A is None else dict(A,is_worse=A['is_worse'] or drop),R)
            rows.append(dict(family=k[0],architecture=k[1],technique=k[2],level=k[3],accuracy=A,cost=c,robustness=R,axes_measured=sum(x is not None for x in(A,c,R)),verdict=v,reason=why,verdict_with_own_accuracy=v2,reason_with_own_accuracy=why2,
                own_f1={r['source']:dict(before=round(r['f1_uncompressed'],4),after=round(r['f1'],4),established_drop=bool(r['established'] and r['mean']<0),splits_below_055=r['splits_f1_below_055']) for r in own}))
        out[m]=rows
    return out
if __name__=='__main__':
    pub={K(r):r['verdict'] for r in json.load(open('/tmp/r2/clean/DOCUMENTATION/Phase 5/scripts/results_tradeoff.json'))['rows']}
    for m,rows in build().items():
        json.dump(dict(rule=T.RULE,rows=rows),open(f'{an.OUT}/{m}_verdicts.json','w'),indent=1,default=lambda o:o.item())
        print('##',m,Counter(r['verdict'] for r in rows),'| own accuracy counted',Counter(r['verdict_with_own_accuracy'] for r in rows))
        for r in rows:print('  %-20s %-10s %-16s %-4s paper %-13s now %-13s own-counted %-13s'%(*[str(x) if x is not None else '' for x in K(r)],pub.get(K(r)),r['verdict'],r['verdict_with_own_accuracy']),r['reason'],'| size',round(r['cost']['bytes_saved']) if r['cost'] else None,'rec',r['cost'].get('bytes_saved_recorded') if r['cost'] else None,'|',{s:(o['before'],o['after'],'DROP' if o['established_drop'] else '',o['splits_below_055']) for s,o in r['own_f1'].items()})
