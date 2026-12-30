import pandas as pd,sys,shutil,os
B='/tmp/lt/ws/DOCUMENTATION/Phase 0/frozen/';W=2**32/1e6;F=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts','y']
for m in ['asis','drop','mag']:
    o=f'/tmp/lt/{m}'
    if not os.path.exists(o): shutil.copytree('/tmp/lt/ws',o,ignore=shutil.ignore_patterns('.git','SUBMISSION','Security'))
    if m=='asis':continue
    for k,n in [('source','NF-BoT-IoT'),('source','NF-ToN-IoT'),('source','UNSW-NB15'),('target','NF-ToN-IoT'),('target','NF-CIC2018'),('target','NF-UNSW')]:
        f=f'{k}_{n}.parquet';d=pd.read_parquet(B+f);a=len(d);w=(d.duration>4000)&(d.duration<=W+.01)
        if m=='drop':d['duration']=0.
        else:d.loc[w,'duration']=(W-d.duration[w]).clip(lower=0)
        if k=='source':
            u=d[F[:-1]].drop_duplicates();d=d.drop_duplicates(F).reset_index(drop=True)
            print(m,n,a,'->',len(d),'attack',round(d.y.mean(),4),'benign',(d.y==0).sum(),'rows whose features carry both labels',2*(len(d)-len(u)))
        d.to_parquet(f'{o}/DOCUMENTATION/Phase 0/frozen/{f}',index=False)
