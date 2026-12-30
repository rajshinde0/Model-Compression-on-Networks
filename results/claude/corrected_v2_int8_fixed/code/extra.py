"""Extra tables, added after the main results were seen (marked as such in the report):
own-network and unseen-network F1 changes tested separately, and the split-by-split record of the int8 failure on Bot-IoT."""
import sys,json,os
sys.argv=[sys.argv[0]]+(sys.argv[1:] or ['/tmp/ed/res'])
import analyse as an,statistics as st
from collections import defaultdict
def run():
    R={}
    for m,z in an.S.items():
        A=[r for x in an.RUN[m] for r in x['accuracy']];F=an.per_split(A,lambda r:an.VK(r)+(r['kind'],r['target']),lambda r:r['macro_f1_at_0.5']);rows=[]
        for k,v in sorted(F.items(),key=str):
            if k[2] in an.FP:continue
            p=F[an.par(k)[:5]+k[5:]];sp=sorted(v);q=an.pub_acc
            rows.append(dict(zip(an.names,k[:5]),network=k[6],kind=k[5],f1=st.fmean(v.values()),f1_uncompressed=st.fmean(p.values()),**an.test([v[s]-p[s] for s in sp]),splits_f1_below_055=sum(v[s]<.55 and p[s]>=.55 for s in sp)))
        for kd in('same','cross'):an.bh([r for r in rows if r['kind']==kd])
        an.write(f'{m}_f1_change_own_and_unseen',rows);R[m]=rows
    return R
if __name__=='__main__':
    for m,R in run().items():
        print('##',m)
        for kd in('same','cross'):
            e=[r for r in R if r['kind']==kd and r['established']];print(kd,'cells',sum(r['kind']==kd for r in R),'established lower',sum(r['mean']<0 for r in e),'higher',sum(r['mean']>0 for r in e))
            for r in sorted(e,key=lambda r:r['mean']):print('   ',r['family'][:8],r['architecture'],r['technique'],r['level'] or '',r['source'],'on',r['network'],'%.3f -> %.3f (%+.3f [%+.3f,%+.3f]) down %d up %d q %.3g collapse %d'%(r['f1_uncompressed'],r['f1'],r['mean'],r['lowest'],r['highest'],r['splits_down'],r['splits_up'],r['q'],r['splits_f1_below_055']))
