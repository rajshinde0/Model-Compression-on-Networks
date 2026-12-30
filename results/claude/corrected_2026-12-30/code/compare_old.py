"""Compare the corrected runs with my separate 29 Dec split runs (independent script). Trees: model seed 0 only."""
import json,glob,sys,re
from collections import defaultdict,Counter
mode={'asis':'removed','drop':'removed','mag':'repaired'}
N={}
for f in glob.glob('out/re*.json'):
    d=json.load(open(f))
    for r in d['evasion']:
        if r['direction']=='all_union' and r['threshold']=='fixed_0.5':N[d['copy'],r['source'],r['family'] if r['family']!='keras_mlp' else r['architecture'].replace(',','-'),r['technique'],r['level'],d['split'],r['seeds']['model'],r['pool']]=r['evasion_rate']
    for r in d['accuracy']:N['f1',d['copy'],r['source'],r['family'] if r['family']!='keras_mlp' else r['architecture'].replace(',','-'),r['technique'],r['level'],d['split'],r['seeds']['model'],r['target']]=r['macro_f1_at_0.5']
C=defaultdict(Counter);W=Counter();worst=0
for f in glob.glob('/tmp/r2/splits/*.json'):
    for r in json.load(open(f)):
        W[r['family'],r['variant']]+=1
        if r['mode']=='asis' and r['source']!='Bot-IoT':continue
        fam={'tree':'decision_tree','lr':'logistic_regression'}.get(r['family'],r['family']);cp=mode[r['mode']]
        v=r['variant'];num=re.search(r'ccp(\d+)',str(v));lvl=int(num.group(1))/100 if num else None
        tech=('ccp' if lvl else 'fp32') if fam=='decision_tree' else 'fp32' if fam=='logistic_regression' else 'fp32_tflite'
        seed=0 if fam in('decision_tree','logistic_regression') else r['split']
        for p,x in r.items():
            if not isinstance(x,dict):continue
            pool=r['source'] if p=='same' else p;k=(cp,r['source'],fam,tech,lvl,r['split'],seed,pool);kf=('f1',)+k
            for name,a,b in(('evadable',x.get('ev'),N.get(k)),('f1',x.get('f1'),N.get(kf))):
                if a is None or b is None:C[cp,r['family'],name]['missing']+=1;continue
                e=abs(a-b);worst=max(worst,e) if name=='evadable' else worst
                C[cp,r['family'],name]['same' if e<(1e-9 if name=='evadable' else 6e-5) else 'DIFF']+=1
print(W);[print(k,dict(v)) for k,v in sorted(C.items())];print('largest evadability difference',worst)
