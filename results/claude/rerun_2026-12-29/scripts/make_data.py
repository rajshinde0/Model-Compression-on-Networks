import pandas as pd,hashlib
B='/tmp/r2/clean/DOCUMENTATION/Phase 0/frozen/';W=2**32/1e6;F=['proto','duration','src_bytes','dst_bytes','src_pkts','dst_pkts','y']
for m in('drop','mag'):
    for k,n in [('source','NF-BoT-IoT'),('source','NF-ToN-IoT'),('source','UNSW-NB15'),('target','NF-ToN-IoT'),('target','NF-CIC2018'),('target','NF-UNSW')]:
        d=pd.read_parquet(B+f'{k}_{n}.parquet');a=len(d);w=(d.duration>4000)&(d.duration<=W+.01)
        if m=='drop':d['duration']=0.
        else:d.loc[w,'duration']=(W-d.duration[w]).clip(lower=0)
        if k=='source':d=d.drop_duplicates(F).reset_index(drop=True)
        o=f'/tmp/r2/{m}/DOCUMENTATION/Phase 0/frozen/{k}_{n}.parquet';d.to_parquet(o,index=False)
        old=pd.read_parquet(o.replace('/r2/','/lt/'));print(m,k,n,a,'->',len(d),'attack',round(d.y.mean(),4),'same as first run:',old.equals(d))
