"""final_numbers.py RESDIR: every headline number used in the report and the claims record, taken from the final results."""
import sys,json,os,csv,statistics as st
from collections import Counter,defaultdict
R=sys.argv[1];sys.argv=['x',R];import analyse as an,extra,verdicts
P=lambda x,d=0:f'{100*x:.{d}f}%'
def rng(v,d=0):return f'{P(st.fmean(v),d)} [{100*min(v):.{d}f}, {100*max(v):.{d}f}]'
F=extra.run();V=verdicts.build();O={}
for m,z in an.S.items():
    a=z['acc'];e=[r for r in a if r['established']];o={};O[m]=o;NF=lambda r:r['source']!='Bot-IoT'
    o['acc']=dict(cells=len(a),established=len(e),narrowed=sum(r['mean']<0 for r in e),widened=sum(r['mean']>0 for r in e),not_established=len(a)-len(e),nf=sum(map(NF,e)),bot=len(e)-sum(map(NF,e)),bot_narrowed=sum(not NF(r) and r['mean']<0 for r in e),
        bot_narrowed_mainly_own_loss=sum(not NF(r) and r['mean']<0 and -r['own_change']>r['unseen_change'] for r in e),narrowed_mainly_own_loss=sum(r['mean']<0 and -r['own_change']>r['unseen_change'] for r in e),by_method=dict(Counter((r['technique'],'bot' if not NF(r) else 'nf','+' if r['mean']>0 else '-').__str__() for r in e)))
    o['widened']=[(r['architecture'],r['technique'],r['level'],r['source'],r['unseen'],round(r['mean'],4)) for r in e if r['mean']>0]
    o['cells']={'|'.join(map(str,(r['architecture'],r['technique'],r['level'],r['source'],r['unseen']))):[round(r[k],4) for k in('mean','lowest','highest','own_change','unseen_change')]+[bool(r['established'])] for r in a}
    o['own_f1']={'|'.join(map(str,(r['architecture'],r['technique'],r['level'],r['source']))):[round(r['f1_uncompressed'],3),round(r['f1'],3),round(r['mean'],4),round(r['lowest'],3),round(r['highest'],3),bool(r['established']),r['splits_f1_below_055']] for r in F[m] if r['kind']=='same'}
    s=[r for r in F[m] if r['kind']=='same'];c=[r for r in F[m] if r['kind']=='cross'];o['f1_counts']=dict(own_lower=sum(r['established'] and r['mean']<0 for r in s),own_higher=sum(r['established'] and r['mean']>0 for r in s),own_n=len(s),unseen_lower=sum(r['established'] and r['mean']<0 for r in c),unseen_higher=sum(r['established'] and r['mean']>0 for r in c),unseen_n=len(c))
    for t in('prune','prune_then_int8','ptq_int8','qat_int8','ccp'):
        x=[r for r in s if r['technique']==t];o['f1_counts']['own_lower_'+t]=f"{sum(r['established'] and r['mean']<0 for r in x)} of {len(x)}"
    for th in('fixed_0.5','source_calibrated'):
        x=[r for r in z['ev'] if r['threshold']==th];g=[r for r in z['gap'] if r['threshold']==th];o['evasion_'+th]=dict(cells=len(x),easier=sum(r['established'] and r['mean']>0 for r in x),harder=sum(r['established'] and r['mean']<0 for r in x),gaps=len(g),own_worse=sum(r['established'] and r['mean']<0 for r in g),unseen_worse=sum(r['established'] and r['mean']>0 for r in g),
            list=[(r['architecture'],r['technique'],r['level'],r['source'],r['pool'],round(r['evadable_uncompressed'],3),round(r['evadable'],3)) for r in x if r['established']],gaplist=[(r['architecture'],r['technique'],r['level'],r['source'],r['unseen'],round(r['own_change'],3),round(r['unseen_change'],3)) for r in g if r['established']])
    u=z['ungap'];o['unreach_gap']=dict(cells=len(u),own_worse=sum(r['established'] and r['mean']>0 for r in u),unseen_worse=sum(r['established'] and r['mean']<0 for r in u))
    o['net_evadable']={'|'.join(map(str,(r['architecture'],r['technique'],r['level'],r['source'],r['pool']))):[round(r['evadable'],3),round(r['evadable_lowest'],3),round(r['evadable_highest'],3)] for r in z['evlev'] if r['family']=='keras_mlp' and r['threshold']=='fixed_0.5'}
    o['base']={f:rng(list(d.values()),1) for f,d in z['base'].items()};o['fall']=rng(list(z['fall'].values()),1);q=z['query'];o['query']=dict(without=st.fmean(r['without'] for r in q),with_=st.fmean(r['with_queries'] for r in q),gain=st.fmean(r['gain'] for r in q),low=min(z['query_split'].values()),high=max(z['query_split'].values()))
    nf=[r for r in q if NF(r)];o['query_nf']=dict(without=st.fmean(r['without'] for r in nf),with_=st.fmean(r['with_queries'] for r in nf))
    o['verdicts']=[dict(family=r['family'],architecture=r['architecture'],technique=r['technique'],level=r['level'],verdict=r['verdict'],own=r['verdict_with_own_accuracy'],reason=r['reason'],reason_own=r['reason_with_own_accuracy'],bytes=r['cost'] and round(r['cost']['bytes_saved'])) for r in V[m]]
json.dump(O,open(f'{R}/final_numbers.json','w'),indent=1,default=lambda x:x.item());print(json.dumps({m:{k:v for k,v in o.items() if k not in('cells','own_f1','net_evadable','verdicts')} for m,o in O.items()},default=lambda x:x.item(),indent=None))
for m,o in O.items():
    print(m);[print('  ',r['family'][:9],r['architecture'],r['technique'],r['level'],'|',r['verdict'],'|',r['own'],'|',r['reason_own'],'|',r['bytes']) for r in o['verdicts']]
