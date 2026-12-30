"""Run from EDI with a copy of this script one folder below the external rerun root."""
from pathlib import Path
import json,csv,statistics as st,math,hashlib
from collections import defaultdict,Counter
out=Path(__file__).resolve().parent
w=out.parent
p=Path('results/chatgpt')
def read(f):return json.loads(f.read_text(encoding='utf-8-sig'))
def table(f):return list(csv.DictReader(f.open(encoding='utf-8-sig')))
def export(name,rows):
 with (out/name).open('w',encoding='utf-8-sig',newline='') as g:
  wr=csv.DictWriter(g,list(rows[0]));wr.writeheader();wr.writerows(rows)
for v in table(w/'freeze.txt'):
 assert hashlib.sha256(Path(v['Path']).read_bytes()).hexdigest().upper()==v['Hash']
a=table(p/'02_all_cells.csv')
old=read(w/'ORIGINAL/DOCUMENTATION/Security/scripts/results_evasion_records.json')
grid=[.12,.45,1.6,5.6,20,69]
assert old['budget_grid']==grid
trade=read(w/'ORIGINAL/DOCUMENTATION/Phase 5/scripts/results_tradeoff.json')['rows']
cost=table(p/'pi.csv')
modes=['published','REMOVED','REPAIRED']
def key(r):return (r['family'],r['architecture'],r['technique'],str(r['level'] or ''))
refs={key(r):r for r in trade}
curves=[];summary=[];clean=[];scatter=[];coverage=[]
for mode in modes:
 def val(r,x):return r[x+'_'+mode]
 def num(r,x):return float(val(r,x))
 ev=old['records']
 if mode!='published':
  ev=[z for z in ev if z['source']=='Bot-IoT']
  extra=[]
  for path in sorted((w/mode/'rerun').glob('rob_*.json')):
   obj=read(path)
   (ev if obj['planned'] else extra).extend(obj['evasion'])
  for arch in ('128,64,32','32,16'):
   for source in ('NF-BoT-IoT','NF-ToN-IoT'):
    def count(x):
     z=[r for r in x if r['source']==source and r['architecture']==arch and r['direction']=='all']
     assert set(r['seed'] for r in z)=={0,1,2}
     assert all(r['evasion_rate'] is not None for r in z)
     by=defaultdict(list)
     for r in z:by[r['variant_id'],r['pool'],r['threshold']].append(r['eps'])
     assert all(sorted(v)==grid for v in by.values())
     return len(by)
    n1,n2=count(ev),count(extra)
    fits=[r for r in a if r['section']=='Accuracy' and r['source']==source and r['architecture']==arch]
    assert len(fits)==11 and all(num(r,'n')==3 for r in fits) and n1==45 and n2==54
    coverage.append(dict(version=mode,architecture=arch,source=source,seeds='0,1,2',clean_arms=len(fits),paper_curves=n1,supplementary_curves=n2))
 fields=['family','architecture','technique','level','source','pool','kind','threshold','seed']
 q=defaultdict(dict);baseline=defaultdict(list)
 for r in ev:
  if r['direction']=='all':
   k=tuple(r[t] for t in fields)
   assert r['eps'] not in q[k]
   q[k][r['eps']]=r['evasion_rate']
  if r['direction']=='all_union' and r['threshold']=='fixed_0.5' and r['technique'].startswith('fp32'):
   baseline[r['family'],r['architecture'],r['source'],r['pool']].append(r['evasion_rate'])
 subset=[]
 for k,b in q.items():
  assert sorted(b)==grid and None not in b.values()
  y=[b[e] for e in grid];drop=max(x-z for x,z in zip(y,y[1:]))
  subset.append(dict(version=mode,**dict(zip(fields,k)),**{str(e):v for e,v in zip(grid,y)},decrease=int(drop>1e-12),largest_drop=max(0.,drop)))
 curves+=subset
 head=[r for r in a if r['section']=='Headline']
 def add(name,metric,n='',d=''):
  summary.append(dict(version=mode,metric=name,numerator=n,denominator=d,value=metric))
 for lab,part in [('all',subset),('matched',[r for r in subset if int(r['seed'])<=2])]:
  n=sum(r['decrease'] for r in part); d=len(part)
  rec=next(r for r in head if r['side']==lab and r['technique']=='decreasing curves')
  assert num(rec,'n')==n and num(rec,'denominator')==d
  add('decrease_'+lab,n/d,n,d)
 for h in [r for r in head if r['technique']=='fp32 evadability']:
  rates=[st.mean(v) for k,v in baseline.items() if ' '.join(k[:2])==h['family']]
  assert len(rates)==7 and abs(st.mean(rates)-num(h,'value'))<1e-12
  add(h['family'],st.mean(rates))
 for r in a:
  if r['section']!='Accuracy':continue
  gap=num(r,'same_f')-num(r,'F1')
  clean.append(dict(version=mode,**{k:r[k] for k in ['source','target_or_pool','family','architecture','technique','level']},n=val(r,'n'),gap=gap,delta=num(r,'gap'),floor=num(r,'floor'),established=int(val(r,'above')=='True')))
  if r['source']=='NF-BoT-IoT' and key(r)==('keras_mlp','128,64,32','prune_then_int8','0.2'):
   src=[s for s in a if s['section']=='Accuracy seed' and key(s)==key(r) and s['source']==r['source'] and val(s,'gap')!='not run']
   deltas=[num(s,'gap') for s in src]
   main=2.8*st.stdev(deltas)/math.sqrt(len(src))
   assert abs(st.mean(deltas)-num(r,'gap'))<1e-12 and abs(main*{3:6.28,10:1.83}[len(src)]-num(r,'floor'))<1e-12
   add('candidate_gap',st.mean(deltas));add('primary_floor',main);add('conservative_floor',num(r,'floor'))
   print(mode,'candidate seeds',deltas)
 for c in cost:
  if c['method'].startswith('fp32'):continue
  k=c['family'],c['arch'],c['method'],c['level']
  ref=refs[k]
  acc=[r for r in a if r['section']=='Accuracy' and key(r)==k]
  rob=[r for r in a if r['section'] in ('evade','unreach') and key(r)==k and r['direction']=='all' and r['threshold']=='fixed_0.5' and val(r,'planned')=='True']
  a_bad=any(val(r,'widened')=='True' for r in acc)
  r_bad=any(val(r,'above')=='True' and num(r,'delta')*(1 if r['section']=='evade' else -1)>0 for r in rob)
  b,l=float(c['saved']),float(c['ratio'])
  assert abs(ref['cost']['bytes_saved']-b)<1e-6 and abs(ref['cost']['per_flow_vs_fp32']-l)<1e-6
  gain=b>=1 or l<.97;penalty=a_bad or r_bad or l>1.1
  if gain:result='TRADE-OFF' if penalty else ('UNRESOLVED' if not rob or (not acc and c['method']!='ptq_int8_io') else 'FREE')
  else:result='BAD TRADE' if penalty else 'NOT WORTH IT'
  if mode=='published':assert result==ref['verdict'],(k,result,ref['verdict'])
  if result!=ref['verdict']:print('changed verdict',mode,k,result,ref['verdict'])
  scatter.append(dict(version=mode,family=k[0],architecture=k[1],technique=k[2],level=k[3],historical_bytes_saved=b,historical_latency_ratio=l,accuracy_penalties=a_bad,security_penalties=r_bad,security_cells=len(rob),verdict=result))
 print(mode,Counter(r['verdict'] for r in scatter if r['version']==mode))
 assert len(scatter)==(modes.index(mode)+1)*27
export('clean.csv',clean);export('curves.csv',curves);export('coverage.csv',coverage)
export('summary.csv',summary);export('tradeoff.csv',scatter)
print([(r['metric'],r['value']) for r in summary if r['version']=='REPAIRED'])

