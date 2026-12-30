"""Run from EDI with python -B /external/path/pools.py. Outputs beside the script. Use a fresh directory for new inputs."""
import os
for var in 'OMP_NUM_THREADS OPENBLAS_NUM_THREADS MKL_NUM_THREADS NUMEXPR_NUM_THREADS BLIS_NUM_THREADS'.split(): os.environ[var]='1'
os.environ['CUDA_VISIBLE_DEVICES']='-1'
from pathlib import Path
import sys, json, hashlib
import numpy as np, pandas as pd, pyarrow as pa, pyarrow.parquet as pq, sklearn
from sklearn.model_selection import StratifiedShuffleSplit
pa.set_cpu_count(1)
pa.set_io_thread_count(1)
out=Path(__file__).resolve().parent
root=Path.cwd()
assert not out.is_relative_to(root)
docs=root/'DOCUMENTATION'
f=docs/'Phase 0'/'frozen'
def read(p):return json.loads(p.read_text('utf-8-sig'))
man=read(f/'MANIFEST.json')
hashes=read(f.parent/'FROZEN_HASHES_PRE_PURGE.json')['files']
cols=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts']
assert cols==man['features']
def save(p,x):
    q=p.with_suffix('.tmp')
    q.write_text(json.dumps(x,default=lambda a:a.item(),allow_nan=False),'utf8')
    q.replace(p)
def load(k,name):
    p=f/f'{k}_{name}.parquet'
    assert hashlib.sha256(p.read_bytes()).hexdigest()==hashes[p.name]['sha256']
    d=pq.ParquetFile(p).read(use_threads=False).to_pandas(use_threads=False)
    assert list(d)==cols+['y'] and set(d.y)=={0,1} and not d.isna().any().any()
    assert np.isfinite(d[cols[1:]].to_numpy()).all()
    return d
def encoded(d):
    return d.assign(proto=d.proto.where(d.proto.isin(['tcp','udp','icmp']),'other'))
def profile(k,name):
    d=load(k,name)
    m=man['datasets'][name]
    assert len(d)==m[k+'_pool_rows'] and (d.y==0).sum()==m[k+'_pool_benign']
    counts=d.groupby(cols+['y'],sort=False).size().unstack(fill_value=0)
    conflict=counts[(counts>0).all(axis=1)]
    ec=encoded(d).groupby(cols,sort=False).y.nunique()
    base=max(d.y.value_counts())/(len(d)+max(d.y.value_counts()))
    if k=='target':assert round(base,4)==m['target_baseline']
    pool=dict(pool=k,dataset=name,rows=len(d),benign=(d.y==0).sum(),baseline=base,
              distinct6=len(counts),extra7=d.duplicated().sum(),conflicting6=len(conflict),
              conflicting_rows=conflict.sum().sum(),min_errors=conflict.min(axis=1).sum(),
              encoded_extra7=encoded(d).duplicated().sum(),encoded_conflicting6=(ec==2).sum(),
              sha256=hashes[k+'_'+name+'.parquet']['sha256'])
    by=[]; stats=[]; frequent=[]
    for y,g in d.groupby('y'):
        a=dict(pool=k,dataset=name,y=y,n=len(g))
        vc=counts[y]
        top=vc.nlargest(5)
        for x,n in top.items():
            frequent.append({**a,**dict(zip(cols,x)), 'copies':n,'opposite':counts[1-y].at[x]})
        rec=dict(**a,extra=(vc-1).clip(lower=0).sum(),repeated_rows=vc[vc>1].sum(),top6=vc.max(),
                 conflict_rows=conflict[y].sum(),both_pkts_zero=((g.src_pkts==0)&(g.dst_pkts==0)).sum(),
                 ms_grid=(np.abs(g.duration*1000-np.round(g.duration*1000))<1e-7).sum(),
                 duration_gt_day=(g.duration>86400).sum())
        for side in ['src','dst']:
            b=g[side+'_bytes']; p=g[side+'_pkts']
            rec[side+'_bytes_no_packets']=((b>0)&(p==0)).sum()
            rec[side+'_packets_no_bytes']=((p>0)&(b==0)).sum()
            rec[side+'_bytes_lt_packets']=(b<p).sum()
            rec[side+'_over65535_per_pkt']=((p>0)&(b>65535*p)).sum()
        by.append(rec)
        for col in cols:
            v=g[col]; freq=v.value_counts(); t=col=='proto'
            r=dict(**a,feature=col,dtype=str(v.dtype),distinct=len(freq),singleton_values=(freq==1).sum(),
                repeated_rows=freq[freq>1].sum(),top=json.dumps(freq.to_dict() if t else freq.head(5).to_dict()),
                missing=v.isna().sum(),mode=v.mode().iloc[0],mode_count=freq.max())
            if not t:
                z=np.sort(v.to_numpy())
                r.update(min=z[0],p01=z[(len(z)-1)//100],p50=z[(len(z)-1)//2],p99=z[99*(len(z)-1)//100],max=z[-1],
                         min_positive=v[v>0].min() if (v>0).any() else None,zero=(v==0).sum(),negative=(v<0).sum(),
                         fractional=(v%1!=0).sum())
            else:r.update(blank=(v.str.strip()=='').sum(),other=(~v.isin(['tcp','udp','icmp'])).sum())
            stats.append(r)
    return dict(pools=[pool],labels=by,features=stats,frequent=frequent)
def splits(name):
    d=load('source',name)
    i,j=next(StratifiedShuffleSplit(n_splits=1,test_size=.10,random_state=11).split(d,d.y))
    assert not np.intersect1d(i,j).size
    return d.iloc[i],d.iloc[j]
def matches(tr,test,source,target,kind):
    # Compare complete records, then search adjacent durations at fixed values of all five other fields.
    def member(x,y,keys):
        return pd.MultiIndex.from_frame(y[keys]).isin(pd.MultiIndex.from_frame(x[keys]))
    flags=dict(raw6=member(tr,test,cols),raw7=member(tr,test,cols+['y']))
    x=encoded(tr); z=encoded(test)
    flags.update(enc6=member(x,z,cols),enc7=member(x,z,cols+['y']),
                 enc_opposite=member(x,z.assign(y=1-z.y),cols+['y']))
    def tree(d):return d.astype({c:'float32' for c in cols[1:]})
    flags['tree32']=member(tree(x),tree(z),cols)
    other=[c for c in cols if c!='duration']
    def key(d):return d.sort_values('duration',kind='stable').astype({c:'float64' for c in cols[1:]})
    u=key(z.reset_index(drop=True))
    v=key(x)
    matched=pd.merge_asof(u,v[['duration']+other].assign(dt=v.duration),on='duration',by=other,direction='nearest').dt
    delta=np.abs(matched.to_numpy()-u.duration.to_numpy())
    dd=pd.Series(delta,index=u.index).sort_index().to_numpy()
    flags['near_1ms']=(dd>0)&(dd<=.001+1e-12)
    flags['near_10ms']=(dd>0)&(dd<=.01+1e-12)
    flags['any_duration']=np.isfinite(dd)
    return [dict(source=source,target=target,kind=kind,y=y,n=mask.sum(),train=len(tr),train_benign=(tr.y==0).sum(),
                 **{c:val[mask].sum() for c,val in flags.items()})
            for y,mask in [('all',np.ones(len(z),bool)),(0,(z.y==0).to_numpy()),(1,(z.y==1).to_numpy())]]
def main():
    print(sys.version,pd.__version__,np.__version__,sklearn.__version__,pa.__version__,flush=True)
    assert hashlib.sha256((f/'MANIFEST.json').read_bytes()).hexdigest()==hashes['MANIFEST.json']['sha256']
    tasks=[]
    for name in man['datasets']:
        for k in ('source','target'):
            p=out/f'{k}_{name}.json'
            if not p.exists(): save(p,profile(k,name))
            tasks.append(read(p)); print(p.name,flush=True)
    for key in tasks[0]:
        pd.DataFrame([r for a in tasks for r in a[key]]).to_csv(out/(key+'.csv'),index=False)
    gate=read(docs/'Phase 1/scripts/results_gate2_verdict.json')['directions']
    n=read(docs/'Phase 2/scripts/sweep_config.json')['representative_dataset']['n_samples']
    overlap=[]; split=[]
    for name in man['datasets']:
        tr,te=splits(name)
        rep=te.iloc[np.random.default_rng(0).choice(len(te),n,replace=False)]
        split.append(dict(source=name,train=len(tr),train_benign=(tr.y==0).sum(),test=len(te),test_benign=(te.y==0).sum(),
                     PTQ_used=any(r['source']==name and r['gate2_pass'] for r in gate),
                     rep_benign_if_used=(rep.y==0).sum(),rep_in_test=rep.index.isin(te.index).sum()))
        todo=[(name,'same')]+[(r['target'],'final' if r['gate2_pass'] else 'screen') for r in gate if r['source']==name]
        for target,kind in todo:
            p=out/f'overlap_{name}_{target}.json'
            if not p.exists():save(p,matches(tr,te if kind=='same' else load('target',target),name,target,kind))
            overlap+=read(p);print(p.name,flush=True)
    pd.DataFrame(overlap).to_csv(out/'overlap.csv',index=False)
    pd.DataFrame(split).to_csv(out/'splits.csv',index=False)
if __name__=='__main__':main()
