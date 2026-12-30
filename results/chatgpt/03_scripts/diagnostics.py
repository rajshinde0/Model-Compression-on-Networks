import json,statistics as st,csv
from pathlib import Path
from collections import defaultdict
w=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text('utf8'))
D=read(w/'heads.json')
# test the fallback by substituting fixed rates for cross calibration in non-neural curves
for case in ['REMOVED','REPAIRED']:
    curves=defaultdict(dict)
    for p in (w/case/'rerun').glob('rob_*.json'):
        f=read(p)
        if not f['planned']:continue
        for r in f['evasion']:
            if r['direction']=='all':
                curves[p.name,r['family'],r['pool'],r['threshold']][r['eps']]=r['evasion_rate']
    def dec(c):
        z=[c[i] for i in sorted(c)]
        assert len(z)==6 and None not in z
        return any(b+1e-12<a for a,b in zip(z,z[1:]))
    total=D[case]['curves']['bot'][0]
    assert total+sum(map(dec,curves.values()))==D[case]['curves']['all'][0]
    historical=total+sum(dec(curves[name,f,t,th if f=='keras_mlp' else 'fixed_0.5']) for name,f,t,th in curves)
    print(case,historical,historical/878)
    # check how many simple calibrated rows exactly repeat the fixed measurements
    check=list(csv.DictReader((w/'03_cell_checks.csv').open(encoding='utf-8-sig')))
    a=[r for r in check if r['version']==case and r['family']!='keras_mlp' and r['metric']=='evade' and r['threshold']=='source_calibrated']
    for r in a:
        fixed=next(z for z in check if all(z[k]==r[k] for k in ('version','metric','family','level','source','target','technique')) and z['threshold']=='fixed_0.5')
        assert fixed['Claude']==r['Claude']
    print('fallback repeated',len(a))
    print('security fixed',sum(r['version']==case and r['family']!='keras_mlp' and r['threshold']=='fixed_0.5' and r['value_result']=='match' for r in check))
for name in ['REMOVED','REPAIRED']:
 print(name,'Overall',sum(x['version']==name and x['value_result']=='match' for x in check))
print('combined data',sum(x['explanation']!='' for x in check))
# This is a descriptive band used for a negative control only.
import os
for v in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[v]='1'
import pyarrow.parquet as pq,pyarrow as pa
pa.set_cpu_count(1);pa.set_io_thread_count(1)
for s in ('Bot-IoT','TON_IoT','UNSW-NB15','IoT-23'):
    x=pq.read_table(w/'ORIGINAL/DOCUMENTATION/Phase 0/frozen'/('source_'+s+'.parquet'),columns=['duration','y'],use_threads=False).to_pandas(use_threads=False)
    print(s,len(x),sum(x.duration>4000),x[x.duration.between(4188.285,4294.967)].y.value_counts().to_dict())

def finish_gate():
    seeds=[]
    for k in range(10):
        f=w/'REPAIRED'/('rerun' if k<3 else 'step4')/('gate_keras_mlp_128-64-32_UNSW-NB15_s7-11-'+str(k)+'.json')
        if not f.exists():
            print('Gate incomplete',k)
            return
        r=read(f)[0]
        assert r['seed']==k and r['target']=='NF-ToN-IoT'
        seeds.append(r)
    with (w/'03_gate.csv').open('w',encoding='utf-8-sig',newline='') as f:
        wr=csv.DictWriter(f,list(seeds[0]));wr.writeheader();wr.writerows(seeds)
    print('all seeds',[(r['seed'],r['auc']) for r in seeds])
    print('F1 AUC passing',st.mean(r['f'] for r in seeds),st.mean(r['auc'] for r in seeds),sum(r['passed'] for r in seeds))
finish_gate()

