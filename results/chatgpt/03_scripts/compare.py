"""Run in an external folder from the EDI directory only AFTER freezing step 3."""
import csv, statistics as st
from collections import Counter,defaultdict
from pathlib import Path
w=Path(__file__).resolve().parent
def read(f):return list(csv.DictReader(Path(f).open(encoding='utf-8-sig')))
a=read('results/claude/accuracy_cells.csv')
b=read('results/claude/security_cells.csv')
rows=read('results/chatgpt/02_all_cells.csv')
def key(r):return tuple(r[k] for k in ('family','architecture','technique','level'))
ours={(r['section'],*key(r),r['source'],r['target_or_pool'],r['threshold']):r for r in rows if r['direction'] in ('','all') and r['section'] in ('Accuracy','evade','unreach','evade gap','unreach gap')}
cases=['published','REMOVED','REPAIRED']
out=[]
for c in a+b:
 acc='measure' not in c
 sec='Accuracy' if acc else c['measure'][2:].replace('_',' ')
 s,t=c['direction'].split('->') if acc else (c['source'],c['pool'])
 th=c.get('threshold','')
 k=(sec,*key(c),s,t,th)
 r=ours[k]
 for i,m in enumerate(cases):
    v=(['published','removed','repaired'] if acc else ['published','drop','mag'])[i]
    prior=c[v+('_d_gap' if acc else '_value')]
    new=r[('gap_' if acc or 'gap' in sec else 'delta_')+m]
    limit=.04 if 'unreach' in sec else .02 if c['family']=='keras_mlp' else .001
    def test(x,y):
        if x in ('','undefined','not run') or y in ('','undefined','not run'):return 'unavailable'
        return 'match' if abs(float(x)-float(y))<=limit+1e-12 else 'mismatch'
    flag1=c[v+'_established']
    flag2=r['above_'+m]
    f1=c.get(v+'_floor','')
    f2=r['floor_'+m]
    stat=test(prior,new)
    fl=test(f1,f2) if not acc else 'not provided'
    fs='match' if flag1==flag2 else 'mismatch'
    why=[]
    if 'mismatch' in (stat,fl,fs):
        if c['family']=='keras_mlp':why.append('N')
        elif th=='source_calibrated':why.append('C')
        if 'unreach' in sec:why.append('M')
        if fs=='mismatch':why.append('F')
    out.append(dict(version=m,metric=sec,source=s,target=t,**{z:c[z] for z in ('family','architecture','technique','level')},threshold=th,tolerance=limit,Claude=prior,local=new,value_result=stat,Claude_floor=f1,local_floor=f2,floor_result=fl,Claude_above=flag1,local_above=flag2,above_result=fs,explanation=' '.join(why)))
with (w/'03_cell_checks.csv').open('w',encoding='utf-8-sig',newline='') as f:
 wr=csv.DictWriter(f,list(out[0]));wr.writeheader();wr.writerows(out)
print(len(a),len(b))
for m in cases:
 for sec in ('Accuracy','evade','unreach'):
    for z in [False,True]:
        group=[r for r in out if r['metric'].startswith(sec) and r['version']==m and (r['family']=='keras_mlp')==z]
        print(m,sec,'MLP' if z else 'simple',len(group),*[Counter(r[key] for r in group) for key in ('value_result','floor_result','above_result')])
 print('pos',sum(r['version']==m and r['metric']=='Accuracy' and r['Claude_above']=='True' and float(r['Claude'])>0 for r in out))
for r in out:
 if 'mismatch' in r.values() and (not r['explanation'] or r['family']!='keras_mlp'):
    print(r['version'],r['metric'],r['source'],r['target'],r['technique'],r['level'],r['threshold'],r['Claude'],round(float(r['local']),6),r['Claude_floor'],round(float(r['local_floor']),6),r['above_result'],r['explanation'])
print(Counter(r['explanation'] for r in out))

