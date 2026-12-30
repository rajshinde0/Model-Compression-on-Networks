"""Build complete result files (recorded Bot-IoT + rerun NF) for each duration fix, then run the project's own analysis scripts on them."""
import json,glob,shutil,subprocess,os,sys
C='/tmp/r2/clean/DOCUMENTATION/';J=lambda p:json.load(open(p))
NF=('NF-BoT-IoT','NF-ToN-IoT')
for m in('orig','drop','mag'):
    W=f'/tmp/r2/fx/{m}/DOCUMENTATION/';shutil.rmtree(f'/tmp/r2/fx/{m}',ignore_errors=True)
    for d in('Phase 1/scripts','Phase 2/scripts','Phase 3/scripts','Phase 4/scripts','Phase 5/scripts','Security/scripts'):shutil.copytree(C+d,W+d,ignore=shutil.ignore_patterns('*.keras','*.tflite','*.joblib','artifacts*'))
    if m!='orig':
        d=J(C+'Phase 3/scripts/results_phase3_records.json');old=len(d['records'])
        new=[r for f in sorted(glob.glob(f'/tmp/r2/out/{m}_NF-*.json')) for r in J(f)['records']]
        d['records']=[r for r in d['records'] if r['source'] not in NF]+new;d['n_records']=len(d['records']);print(m,'phase 3 records',old,'->',len(d['records']))
        json.dump(d,open(W+'Phase 3/scripts/results_phase3_records.json','w'))
        e=J(C+'Security/scripts/results_evasion_records.json');old=len(e['records'])
        e['records']=[r for r in e['records'] if r['source']=='Bot-IoT']+[r for f in sorted(glob.glob(f'/tmp/r2/sec/{m}_evasion_*.json')) for r in J(f)['records']];
        if 'n_records' in e:e['n_records']=len(e['records'])
        print(m,'evasion records',old,'->',len(e['records']));json.dump(e,open(W+'Security/scripts/results_evasion_records.json','w'))
        P=[J(C+f'Security/scripts/results_margin_records.part{i}.json') for i in(1,2)];old=sum(len(p['records']) for p in P)
        R=[r for p in P for r in p['records'] if r['source']=='Bot-IoT']+[r for f in sorted(glob.glob(f'/tmp/r2/sec/{m}_margin_*.json')) for r in J(f)['records']]
        P[0]['records']=R
        for i in(1,2):os.remove(W+f'Security/scripts/results_margin_records.part{i}.json')
        json.dump(P[0],open(W+'Security/scripts/results_margin_records.json','w'));print(m,'margin records',old,'->',len(R))
