import json,glob,shutil,subprocess,collections,statistics as st,os
O=json.load(open('/home/user/rajshinde0/model-compression-on-networks/DOCUMENTATION/Phase 3/scripts/results_phase3_records.json'))
NF={'NF-BoT-IoT','NF-ToN-IoT'}
S={}
for m in ['drop','mag']:
    R=[r for f in sorted(glob.glob(f'out/{m}_*.json')) for r in json.load(open(f))['records']]
    d=dict(O);d['records']=R;d['n_records']=len(R)
    p=f'{m}/DOCUMENTATION/Phase 3/scripts/';json.dump(d,open(p+'results_phase3_records.json','w'))
    q=subprocess.run(['../../../../t/bin/python','phase3_analyse.py'],cwd=p,capture_output=True,text=True)
    if q.returncode:print(q.stderr[-1500:])
    S[m]=json.load(open(p+'results_phase3_summary.json'));print(m,len(R),S[m]['n_cells'])
S['orig']=json.load(open('/home/user/rajshinde0/model-compression-on-networks/DOCUMENTATION/Phase 3/scripts/results_phase3_summary.json'))
cells={}
for m,s in S.items():
    c={(x['family'],x['architecture'],x['technique'],x['level'],x['direction']):x for x in s['cells'] if x['source'] in NF};cells[m]=c
    est=[x for x in c.values() if x['detectable_conservative']]
    print(f"{m}: NF cells {len(c)} established {len(est)} widened {sum(x['mean_d_gap']>0 for x in est)} narrowed {sum(x['mean_d_gap']<0 for x in est)}")
    for x in est:
        if x['mean_d_gap']>0:print('   WIDENED',x['family'],x['architecture'],x['technique'],x['level'],x['direction'],round(x['mean_d_gap'],4),'cross',round(x['mean_d_cross'],4),'same',round(x['mean_d_same'],4))
print('--DT all')
for k in cells['orig']:
    if k[0]=='decision_tree':print(k[3],k[4],[(m,round(cells[m][k]['mean_d_gap'],4),cells[m][k]['detectable_conservative']) for m in('orig','drop','mag')])
print('--MLP')
for k in cells['orig']:
    if k[0]=='keras_mlp':print(k[1:],[(m,round(cells[m][k]['mean_d_gap'],4),'E' if cells[m][k]['detectable_conservative'] else '-') for m in('orig','drop','mag')])
json.dump({m:s['cells'] for m,s in S.items()},open('cells.json','w'))
print('--Gate 2')
base=json.load(open('/home/user/rajshinde0/model-compression-on-networks/DOCUMENTATION/Phase 1/scripts/results_phase1_matrix.json'))
print(open('/home/user/rajshinde0/model-compression-on-networks/DOCUMENTATION/Phase 1/scripts/build_summary_table.py').read()[-2600:])
for m in ['orig','drop','mag']:
    P=base if m=='orig' else [r for f in sorted(glob.glob(f'out/{m}_*.json')) for r in json.load(open(f))['phase1']]
    g=collections.defaultdict(list)
    for r in P:
        if r['architecture'] in('default','128,64,32') and (r['source'] in NF or r['source']=='UNSW-NB15'):
            g[(r['source'],r['same_network'],r['target'],r['family'][:8])].append(r)
    for k,v in sorted(g.items()):
        f=st.mean(x['macro_f1_at_0.5'] for x in v);a=st.mean(x['roc_auc'] for x in v);b=v[0]['trivial_baseline']
        print(m,k[0],'->','same' if k[1] else k[2],k[3],len(v),round(f,4),round(a,4),b,'PASS' if f>b+.02 and a>.55 else 'fail')
