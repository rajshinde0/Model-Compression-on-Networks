import json,glob,subprocess
O=json.load(open('/tmp/r2/clean/DOCUMENTATION/Phase 3/scripts/results_phase3_records.json'))
R=[r for f in sorted(glob.glob('/tmp/r2/out/asis_*.json')) for r in json.load(open(f))['records']]
d=dict(O);d['records']=R;d['n_records']=len(R);p='/tmp/r2/asis/DOCUMENTATION/Phase 3/scripts/'
json.dump(d,open(p+'results_phase3_records.json','w'))
q=subprocess.run(['/tmp/lt/t/bin/python','phase3_analyse.py'],cwd=p,capture_output=True,text=True)
if q.returncode:print(q.stderr[-1500:])
a=json.load(open(p+'results_phase3_summary.json'))['cells'];b=json.load(open('/tmp/r2/clean/DOCUMENTATION/Phase 3/scripts/results_phase3_summary.json'))['cells']
K=lambda x:(x['family'],x['architecture'],x['technique'],x['level'],x['direction'])
A={K(x):x for x in a};B={K(x):x for x in b};print(len(A),len(B),set(A)==set(B))
E=lambda D:{k for k,x in D.items() if x['detectable_conservative']}
ea,eb=E(A),E(B);print('established new',len(ea),'published',len(eb),'both',len(ea&eb))
for n,D,S in(('new',A,ea),('published',B,eb)):print(n,'widened',sum(D[k]['mean_d_gap']>0 for k in S),'narrowed',sum(D[k]['mean_d_gap']<0 for k in S))
for k in sorted(ea|eb,key=str):print(k,'pub',round(B[k]['mean_d_gap'],4),k in eb,'new',round(A[k]['mean_d_gap'],4),k in ea)
import statistics as s
print('mean |diff| MLP cells',s.fmean(abs(A[k]['mean_d_gap']-B[k]['mean_d_gap']) for k in A if k[0]=='keras_mlp'),'max',max((abs(A[k]['mean_d_gap']-B[k]['mean_d_gap']),k) for k in A))
print('same sign',sum((A[k]['mean_d_gap']>0)==(B[k]['mean_d_gap']>0) for k in A if k[0]=='keras_mlp'),sum(k[0]=='keras_mlp' for k in A))
