"""Offline invocation of the existing benchmark on the copy. No network I/O."""
from core import *
from types import SimpleNamespace
import statistics as st,functools
sys.path.insert(0,str(doc/'Security/scripts'))
import margin_driver as md,evasion_driver as ed,perturb as P
assert md.h.FROZEN.resolve()==F.resolve() and md.ZOO.resolve().is_relative_to(home)
assert ed.frozen_grid()[0]==[.12,.45,1.6,5.6,20.,69.]
if case=='REMOVED':
    orig=P.perturb
    def restricted(df,direction,eps):
        values=P.DIRECTIONS[direction] if isinstance(direction,str) else direction
        result=orig(df,(0.,*values[1:]),eps)
        assert np.array_equal(result.duration,df.duration)
        return result
    P.perturb=restricted
def score(y,p,t):
    f=f1(y,p,t);n=max(np.bincount(y));b=float(n/(len(y)+n))
    # pair ranking with ties
    _,g=np.unique(p,return_inverse=True)
    zero=np.bincount(g[y==0],minlength=g.max()+1)
    one=np.bincount(g[y==1],minlength=g.max()+1)
    auc=float((one*(zero.cumsum()-.5*zero)).sum()/(one.sum()*zero.sum()))
    return dict(macro_f1=round(f,6),roc_auc=round(auc,6),trivial_baseline=round(b,6),pass_rule6=bool(f>b+.02 and auc>.55))
ed.rule6=score
# Store decision outcomes only for an independent statistical cross-check.
sample=[]
old_call=ed.Cell.score_perturbed
def logged(self,direction,eps):
    result=old_call(self,direction,eps)
    if direction=='all' and len(sample)<6:
        sample.append(result>=.5)
    return result
ed.Cell.score_perturbed=logged
def main():
    rows=read(out/'simple.json')
    for p in sorted(out.glob('mlp_*.json')):rows.extend(read(p))
    seedseq=np.random.default_rng(7)
    searchseq=np.random.default_rng(7)
    selected=[r for r in rows if r['source'] in [B,T] and r['source']==r['target']]
    keys=lambda r:(r['family'],r['arch'],r['method'],r['level'] or -1,r['source'],r['seed'])
    def primary(r):return (r['method'],r['level']) in md.WANT[r['family'],r['arch']]
    # Keep supplementary variants outside the planned sample sequence.
    order=sorted(selected,key=lambda r:(not primary(r),keys(r)))
    for i,r in enumerate(order):
        vid=r['vid'];s=r['source'];k=r['seed'];f=r['family']
        path=out/('rob_'+vid+'.json')
        if path.exists():
            prev=read(path)
            seedseq.bit_generator.state=prev['margin_state'];searchseq.bit_generator.state=prev['extra_state']
            continue
        if f==nn:
            m=md.CachedTFLiteAdapter((out/(vid+'.tflite')).read_bytes())
            sc=joblib.load(out/(vid.split('__')[0]+'.scaler'))
            t=r['tau']
        else:m,sc,t=joblib.load(out/(vid+'.joblib'))
        seeds=dict(sample=7,split=11,model=k)
        tm=SimpleNamespace(model=m,scaler=sc,calib_threshold=t,prep_fn=md.h.treeprep if f==dt else md.h.smoothfeat,family=f,seeds=seeds)
        v=dict(variant_id=vid,family=f,architecture=r['arch'],technique=r['method'],level=r['level'],source=s,seeds=seeds,data_version=case)
        marge=[];ev=[]
        for target in [s,gate[s][0]]:
            same=target==s
            thresholds=[('fixed_0.5',.5)]+([] if same else [('source_calibrated',t)])
            mr=md.run_cell(tm,v,target,same,seedseq,thresholds)
            for z in mr:
                if 'eps_star' in z:
                    reachable=[u for u in z.pop('eps_star') if u is not None]
                    z['median']=st.median(reachable) if reachable else None
            sample.clear()
            er=ed.run_cell(tm,v,target,same,ed.frozen_grid()[0],searchseq,primary(r))
            if s==B and f==dt and r["method"]=="ccp" and r["level"]==.6:
                np.save(out/(vid+"_"+target+"_outcomes.npy"),np.stack(sample))
            ref=next(a for a in rows if a['vid']==vid and a['target']==target)
            assert abs(er[0]['macro_f1']-ref['f'])<=.000051 and abs(er[0]['roc_auc']-ref['auc'])<=.000051,(vid,er[0],ref)
            marge+=mr;ev+=er
        save(path,dict(margin=marge,evasion=ev,planned=primary(r),margin_state=seedseq.bit_generator.state,extra_state=searchseq.bit_generator.state))
        print(time.strftime('%H:%M:%S'),i+1,len(order),vid,flush=True)
        del tm,m
if __name__=='__main__':main()

