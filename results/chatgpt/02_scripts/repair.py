from core import *
assert case!='ORIGINAL' and (root/'ORIGINAL/rerun/matched.ok').exists()
rows=[]
for kind,names in [('source',[B,T,U]),('target',[T,C,W])]:
    for name in names:
        path=F/f'{kind}_{name}.parquet'
        orig=root/'ORIGINAL'/path.relative_to(home)
        d=pd.read_parquet(orig,use_threads=False)
        count=len(d);mask=d.duration>4000
        if case=='REMOVED':d.duration=0.
        else:d.loc[mask,'duration']=np.maximum(0.,4294.967296-d.loc[mask,'duration'])
        if kind=='source':d=d.drop_duplicates(cols+['y']).reset_index(drop=True)
        assert kind=='source' or count==len(d)
        tmp=path.with_suffix('.new')
        d.to_parquet(tmp,index=False);tmp.replace(path)
        assert d.equals(load(kind,name))
        rows.append(dict(kind=kind,name=name,before=count,above4000=int(mask.sum()),after=len(d),benign=int((d.y==0).sum()),zeros=int((d.duration==0).sum()),max=d.duration.max()))
        print(rows[-1])
save(out/'changes.json',rows)
simple()
