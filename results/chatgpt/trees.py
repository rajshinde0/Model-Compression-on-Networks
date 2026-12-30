"""Read local project tree artifacts only. No fitting. Only run with trusted joblib files."""
from pools import *
import joblib
from scipy.stats import chi2
from statistics import stdev,mean
from math import sqrt
def score(y,p):
    yp=p>=.5
    a,b,c,e=np.bincount(2*y+yp,minlength=4).tolist()
    f1=a/(2*a+b+c)+e/(2*e+b+c)
    neg=a+b; pos=c+e
    _,g=np.unique(p,return_inverse=True)
    n0=np.bincount(g[y==0],minlength=g.max()+1)
    n1=np.bincount(g[y==1],minlength=g.max()+1)
    roc=(n1*(np.cumsum(n0)-n0*.5)).sum()/(neg*pos)
    return dict(n=len(y),benign=neg,tn=a,fp=b,fn=c,tp=e,F1=f1,baseline=max(neg,pos)/(len(y)+max(neg,pos)),auc=roc)
def main():
    a=read(docs/'Phase 2/scripts/results_compression_accounting.json')['variants']
    rec=read(docs/'Phase 3/scripts/results_phase3_records.json')
    cache={(r['variant_id'],r['target']):r for r in rec['records']}
    rows=[]
    for src,targets in rec['directions'].items():
        tr,test=splits(src)
        for target in [src]+targets:
            checkpoint=out/f'tree_{src}_{target}.json'
            if not checkpoint.exists():
                stats=[]
                d=test if target==src else load('target',target)
                y=d.y.to_numpy(dtype=int)
                X=encoded(d).replace({'proto':{'tcp':'0','udp':'1','icmp':'2','other':'3'}})[cols].to_numpy(dtype=np.float32)
                match=pd.MultiIndex.from_frame(d[cols]).isin(pd.MultiIndex.from_frame(tr[cols]))
                masks={'full':np.ones(len(y),bool),'time_zero':X[:,1]==0,'time_positive':X[:,1]>0,
                       'feature_match':match,'no_match':~match}
                for r in a:
                    if r['family']!='decision_tree' or r['source']!=src:continue
                    level=r['level'] or 0
                    path=docs/('Phase 2' if level else 'Phase 1')/'models'/r['artifact'].split(' ')[0]
                    assert path.stat().st_size==r['file_bytes']
                    model=joblib.load(path)['model']
                    t=model.tree_
                    pred=model.predict_proba(X)[:,1]
                    ref=cache[r['variant_id'],target]
                    touched=np.asarray(model.decision_path(X)[:,t.feature==1].sum(axis=1)).ravel()>0
                    for name,mask in masks.items():
                        if len(set(y[mask]))!=2:continue
                        result=score(y[mask],pred[mask])
                        if name=='full':
                            assert round(result['F1'],4)==ref['macro_f1_at_0.5'] and round(result['auc'],4)==ref['roc_auc'] and round(result['baseline'],4)==ref['trivial_baseline']
                        stats.append(dict(source=src,target=target,seed=r['seeds']['model'],level=level,alpha=r['ccp_alpha'],
                            nodes=t.node_count,time_nodes=(t.feature==1).sum(),controlled_nodes=np.isin(t.feature,[1,2,4]).sum(),
                            time_path=touched[mask].sum(),subset=name,**result))
                save(checkpoint,stats)
            rows+=read(checkpoint)
            print(src,target,flush=True)
    frame=pd.DataFrame(rows)
    frame.to_csv(out/'tree_metrics.csv',index=False)
    idx=frame.set_index(['source','target','level','subset','seed']).sort_index()
    gaps=[]
    for s,targets in rec['directions'].items():
        for t in targets:
            for l in (.2,.4,.6,.8):
                for subset in ('full','time_zero','time_positive','feature_match','no_match'):
                    def delta(target,part):
                        return (idx.xs((s,target,l,part))['F1'].to_numpy()-idx.xs((s,target,0,part))['F1'].to_numpy()).tolist()
                    try:ds=delta(s,'full');dc=delta(t,subset)
                    except KeyError:continue
                    diff=[x-y for x,y in zip(ds,dc)]
                    floor=2.8*stdev(diff)*sqrt(2/chi2.ppf(.025,2))/sqrt(3)
                    gaps.append(dict(source=s,target=t,level=l,cross_subset=subset,ds=mean(ds),dc=mean(dc),
                        gap=mean(diff),sd=stdev(diff),floor=floor,positive=mean(diff)>floor>0))
    g=pd.DataFrame(gaps)
    g.to_csv(out/'tree_gaps.csv',index=False)
    print(g[g.cross_subset=='full'].to_string(index=False))
if __name__=='__main__':main()

