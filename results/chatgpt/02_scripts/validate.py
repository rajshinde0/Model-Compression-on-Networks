from pathlib import Path
import json,csv,hashlib,re
from collections import Counter
w=Path(__file__).resolve().parent
def get(p):return json.loads(p.read_text('utf8'))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
q=get(w/'ORIGINAL/rerun/simple.json')
assert len(q)==84 and all(a[k]==a['old_'+k] for a in q for k in ['f','auc','base'])
with (w/'control.csv').open('w',encoding='utf-8-sig',newline='') as f:
    wr=csv.DictWriter(f,list(q[0]));wr.writeheader();wr.writerows(q)
for case in ['REMOVED','REPAIRED']:
    folder=w/case/'rerun'
    tests=list(folder.glob('rob_*.json'))
    assert len(tests)==174
    planned=0
    for p in tests:
        r=get(p)
        planned+=r['planned']
        assert sum(a['direction']=='all' for a in r['evasion'])==18
        if case=='REMOVED':
            assert all(not a['n_evaded'] for a in r['evasion'] if a['direction']=='dur')
            assert all(not a['n_reachable'] for a in r['margin'] if a.get('direction')=='dur')
    assert planned==96
    assert len(list(folder.glob('mlp_*.json')))==12
    assert len(list(folder.glob('gate_*.json')))==15
    print(case,len(tests),planned)
    for name in ('harness','compression_sweep','margin_driver','evasion_driver'):
        loc={'harness':'Phase 1','compression_sweep':'Phase 2'}.get(name,'Security')
        path=Path('DOCUMENTATION')/loc/'scripts'/(name+'.py')
        assert digest(w/case/path)==digest(w/'ORIGINAL'/path)==digest(path)
rows=list(csv.DictReader((w/'02_all_cells.csv').open(encoding='utf-8-sig')))
print(len(rows),Counter(r['section'] for r in rows))
for case in ['published','REMOVED','REPAIRED']:
    assert sum(r['section']=='Accuracy' and r['gap_'+case]!='not run' for r in rows)==116
    for name in ['evade gap','unreach gap']:
        z=[r for r in rows if r['section']==name and r['direction']=='all' and r['planned_'+case]=='True']
        print(case,name,len(z),sum(r['above_'+case]=='True' for r in z))
        assert len(z)==48
for file in w.glob('*.py'):compile(file.read_text('utf-8-sig'),str(file),'exec')
txt=(w/'02_results.md').read_text('utf8')
assert not re.search('LEAD|CLEAN|SECURITY|ORIGINAL_KEYS',txt)
for block in txt.split('\n\n'):
    if block.startswith('|'):assert len(set(line.count('|') for line in block.splitlines()))==1
print('Validated')

