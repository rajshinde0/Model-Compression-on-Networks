import json,statistics as st,sys
from collections import defaultdict
S='/tmp/r2/clean/DOCUMENTATION/Security/scripts/';sys.path.insert(0,S);import evasion_analyse as ea,glob
rec=json.load(open(S+'results_evasion_records.json'))['records']
mono=lambda c:all(b>=a-1e-12 for a,b in zip(c,c[1:]))
ws=json.load(open('thr_ws.json'))
for m in('ws','drop','mag'):
    T=json.load(open(f'thr_{m}.json'))
    print('==',m,len(T),'fixed threshold used for all; true calibrated range',{f:(round(min(r['thr'] for r in T if r['family']==f),3),round(max(r['thr'] for r in T if r['family']==f),3)) for f in('decision_tree','logistic_regression')})
    g=defaultdict(list)
    for r in T:
        if r['technique']in('fp32',):g[r['family'],r['source'],r['pool']].append((r['fixed']['evadable'],r['calibrated']['evadable'],r['fixed']['f1'],r['calibrated']['f1'],r['calibrated']['detected']))
    for k,v in sorted(g.items()):print('  fp32',k,'evadable at 0.5 %.3f  at calibrated %.3f | F1 %.3f %.3f | det %d'%tuple(st.fmean(x[i] for x in v if x[i] is not None) for i in range(5)))
    # curve share
    R=rec if m=='ws' else [r for r in rec if r['source']=='Bot-IoT']+[r for f in sorted(glob.glob(f'sec/{m}_evasion_*.json')) for r in json.load(open(f))['records']]
    se=ea.build_seed_rows(R);nn=[r['monotonic_in_eps'] for r in se]
    fixed=[r['monotonic_in_eps'] for r in se if r['threshold']=='fixed_0.5']
    TT={(r['variant'],r['pool']):r for r in T+([] if m=='ws' else [x for x in ws if x['source']=='Bot-IoT'])}
    keep=[r['monotonic_in_eps'] for r in se if not(r['threshold']!='fixed_0.5' and r['family'] in('decision_tree','logistic_regression'))]
    repl=sum(1 for r in se if r['threshold']!='fixed_0.5' and r['family'] in('decision_tree','logistic_regression'))
    lv={(r['family'],r['technique'],r['level'],r['source'],r['pool'],r['seed']) for r in se if r['threshold']!='fixed_0.5' and r['family'] in('decision_tree','logistic_regression')}
    new=[mono(r['calibrated']['curve']) for r in TT.values() if None not in r['calibrated']['curve'] and (r['family']!='decision_tree' or r['technique']=='fp32' or any(abs(float(r['variant'].split('ccp-')[1].split('_')[0].split('-')[0])/100-l[2])<1e-6 for l in lv if l[1]=='ccp') )]
    f=lambda x:round(100*(1-st.fmean(x)),1)
    print('  curves with a drop: as published method',f(nn),len(nn),'| fixed 0.5 only',f(fixed),len(fixed),'| tree/LR calibrated rows recomputed',f(keep+new),len(keep)+len(new),'replaced',repl,'by',len(new))
    # calibrated ccp changes
    base={(r['family'],r['source'],r['pool'],r['seed']):r for r in T if r['technique']=='fp32'};d=defaultdict(list)
    for r in T:
        if r['technique']!='fp32':
            b=base[r['family'],r['source'],r['pool'],r['seed']]
            if r['calibrated']['evadable'] is not None and b['calibrated']['evadable'] is not None:d[r['family'][:8],r['variant'].split('_')[-1] if 0 else r['technique']+str(r['level']),r['source'],r['pool']].append((r['fixed']['evadable']-b['fixed']['evadable'],r['calibrated']['evadable']-b['calibrated']['evadable']))
    for k,v in d.items():print('   change',k,'at 0.5 %+.3f | calibrated %+.3f'%(st.fmean(a for a,_ in v),st.fmean(b for _,b in v)))
