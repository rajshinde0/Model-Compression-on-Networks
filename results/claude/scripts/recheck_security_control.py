import json,glob,numpy as np
S='/tmp/lt/ws/DOCUMENTATION/Security/scripts/'
def L(ps):return[r for p in ps for r in json.load(open(p))['records']]
k=lambda r:(r['variant_id'],r['pool'],r['kind'],r['threshold'],r.get('direction'),r.get('eps'))
ref={k(r):r for r in L([S+'results_evasion_records.json'])}
new=L(sorted(glob.glob('/tmp/lt/sec/ws_evasion_*.json')))
d=[];df=[]
miss=0
for r in new:
    o=ref.get(k(r))
    if o is None:miss+=1;continue
    if r['evasion_rate'] is None or o['evasion_rate'] is None:assert r['evasion_rate']==o['evasion_rate'];continue
    d.append(abs(r['evasion_rate']-o['evasion_rate']));df.append(abs(r.get('macro_f1',0)-o.get('macro_f1',0)))
d=np.array(d);print('evasion',len(new),'missing',miss,'exact',(d==0).sum(),'of',len(d),'max',d.max(),'maxF1',max(df))
ref={k(r):r for r in L([S+'results_margin_records.part1.json',S+'results_margin_records.part2.json'])}
new=L(sorted(glob.glob('/tmp/lt/sec/ws_margin_*.json')))
d=[];p=0;miss=0
for r in new:
    o=ref.get(k(r))
    if o is None:miss+=1;continue
    if 'frac_unreachable' not in r:continue
    p+=r["n_eligible_pool"]!=o["n_eligible_pool"]
    d.append(abs(r['frac_unreachable']-o['frac_unreachable']))
d=np.array(d);print("margin",len(new),"missing",miss,"eligible-count mismatches",p,"max|d frac_unreach|",d.max(),"mean",d.mean())
