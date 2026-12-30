"""Build comparison cells from copies only. Requires completed neural, robust and independent runs."""
import json,statistics as st,math,csv,sys
from pathlib import Path
from collections import defaultdict,Counter
root=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text('utf-8-sig'))
def original(n,file):return read(root/'ORIGINAL'/'DOCUMENTATION'/('Phase '+str(n) if type(n)==int else n)/'scripts'/('results_'+file+'.json'))
cases=['published','REMOVED','REPAIRED']
bot='Bot-IoT';b='NF-BoT-IoT';t='NF-ToN-IoT';c='NF-CIC2018';u='UNSW-NB15';w='NF-UNSW'
dt='decision_tree';lr='logistic_regression';nn='keras_mlp'
big='128,64,32';small='32,16'
pairs=[(bot,'IoT-23'),(bot,'TON_IoT'),(b,t),(t,c)]
gates=pairs+[(b,c),(b,w),(u,t)]
families=[(dt,'default'),(lr,'default'),(nn,big),(nn,small)]
fp=['fp32','fp32_tflite']
def planned(m,l):return (m not in ['ccp','prune','prune_then_int8']) or (m=='ccp' and l!=.2) or l==.8
def mde(xs):
    k=len(xs)
    if k<2:return None
    return 2.8*st.stdev(xs)*{2:31.91,3:6.28,4:3.73,5:2.87,6:2.45,7:2.2,8:2.04,9:1.92,10:1.83}[k]/math.sqrt(k)
def mean(xs):
    z=[a for a in xs if a is not None]
    return st.fmean(z) if z else None
def basic(r):
    return (r['source'],r['pool'],r['family'],r['architecture'],r['technique'],r['level'],r['threshold'])
def olddata():
    clean=[];gate=[]
    for r in original(3,'phase3_records')['records']:
        clean.append(dict(source=r['source'],target=r['target'],family=r['family'],arch=r['architecture'],method=r['technique'],level=r['level'],seed=r['seed'],f=r['macro_f1_at_0.5'],auc=r['roc_auc'],base=r['trivial_baseline'],passed=r['pass_rule6'],cal=r['macro_f1_at_source_threshold'],tau=r['source_calibrated_threshold']))
    for r in original(1,'phase1_matrix'):
        if r['same_network']:continue
        gate.append(dict(source=r['source'],target=r['target'],family=r['family'],arch=r['architecture'],seed=r['seeds']['model'],f=r['macro_f1_at_0.5'],auc=r['roc_auc'],base=r['trivial_baseline']))
    return clean,gate,original('Security','margin_summary')['per_cell_seed_rows'],original('Security','evasion_records')['records']
old=olddata()
legacy={}
for name,file,var in [('evade','evasion','gap_cells'),('unreach','margin','reach_gap_cells')]:
    legacy[name]={(r['source'],r['cross_pool'],r['family'],r['architecture'],r['technique'],r['level']) for r in original('Security',file+'_summary')[var] if r.get('direction','all')=='all' and r['threshold']=='fixed_0.5'}
def data(v):
    if v=='published':return old
    x=root/v/'rerun'
    clean,g,m,e=([r for r in a if r['source']==bot] for a in old)
    for r in read(x/'simple.json'):
        s,a=r['source'],r['target']
        if s!=a and r['method']=='fp32':g.append(r)
        if s in [b,t] and (s==a or (s,a) in pairs):clean.append(r)
    for p in x.glob('gate_*.json'):g.extend(read(p))
    for p in x.glob('mlp_*.json'):clean.extend(read(p))
    for p in x.glob('rob_*.json'):
        r=read(p);e+=r['evasion'];m+=r['margin']
    return clean,g,m,e
table={};summaries={}
def put(section,key,values):
    ident=(section,)+key
    if ident not in table:table[ident]={}
    for field,value in values.items():
        label=field+'_'+case
        assert label not in table[ident],(ident,label)
        table[ident][label]=value
def tag(s='',a='',f='',h='',m='',l='',side='',direction='',th='',budget=''):
    return s,a,f,h,m,l,side,direction,th,budget
def gatecalc(g,H):
    passed={}
    for s,a in gates:
        P=[]
        for f,h in families[:3]:
            z=[r for r in g if (r['source'],r['target'],r['family'],r['arch'])==(s,a,f,h)]
            assert z,(s,a,f,h)
            for record in z:
                put('Gate seed',tag(s,a,f,h,budget=record['seed']),dict(F1=record['f'],AUC=record['auc'],baseline=record['base']))
            F=mean(r['f'] for r in z);A=mean(r['auc'] for r in z);B=z[0]['base']
            ok=F>B+.02 and A>.55;P.append(ok)
            put('Gate 2',tag(s,a,f,h),dict(n=len(z),F1=F,AUC=A,baseline=B,pass_rule=ok))
        passed[s,a]=P[0] and (P[1] or P[2])
        H['gate'][s+' -> '+a]=dict(tree=P[0],lr=P[1],mlp=P[2],pass_gate=passed[s,a])
    return passed
def accuracy(clean,H,passes):
    by=defaultdict(dict)
    for r in clean:by[r['source'],r['target'],r['family'],r['arch'],r['method'],r['level']][r['seed']]=r
    for k,child in by.items():
        s,a,f,h,m,l=k
        if s==a:continue
        assert (s,a) in pairs
        par='fp32_tflite' if f==nn else 'fp32'
        same=by[s,s,f,h,m,l];pf=by[s,a,f,h,par,None];ps=by[s,s,f,h,par,None]
        assert child.keys()==same.keys()==pf.keys()==ps.keys()
        ds=[same[i]['f']-ps[i]['f'] for i in child];dc=[child[i]['f']-pf[i]['f'] for i in child]
        gap=[x-y for x,y in zip(ds,dc)]
        q=mde(gap);mu=mean(gap);v=bool(q and mu>q)
        val=dict(n=len(gap),same_f=mean(z['f'] for z in same.values()),same_roc=mean(z['auc'] for z in same.values()),same_base=ps[0]['base'],
            F1=mean(z['f'] for z in child.values()),AUC=mean(z['auc'] for z in child.values()),baseline=pf[0]['base'],
            calibrated_f=mean(z['cal'] for z in child.values()),threshold_mean=mean(z['tau'] for z in child.values()),
            ds=mean(ds),dc=mean(dc),gap=mu,sd=st.stdev(gap),floor=q,above=bool(q and abs(mu)>q),widened=v,gate=passes[s,a])
        put('Accuracy',tag(*k),val)
        if m=='ccp' and s!=bot and case!='published':
            vals=[(same[i]['exact']-ps[i]['exact'])-(child[i]['exact']-pf[i]['exact']) for i in child]
            H.setdefault('exact_trees',{})[s+' '+str(l)]=[mean(vals),mde(vals)]
        if m=='ccp':H['trees'][s+' '+str(l)]=val
        if v:H['wide'].append([*k,mu,q,passes[s,a]])
        if m not in fp:H['counts']['accuracy']+=1
        if m not in fp and q and abs(mu)>q:H['counts']['detectable']+=1
        if m not in fp and abs(mu)>2.8*st.stdev(gap)/math.sqrt(len(gap))>0:H['counts']['primary']+=1
        if s!=bot and m not in fp:
            for i in sorted(child):
                put('Accuracy seed',tag(*k,budget=i),dict(F1=child[i]['f'],AUC=child[i]['auc'],baseline=child[i]['base'],same_f=same[i]['f'],same_roc=same[i]['auc'],same_base=same[i]['base'],gap=(same[i]['f']-ps[i]['f'])-(child[i]['f']-pf[i]['f']),calibrated_f=child[i]['cal'],threshold_mean=child[i]['tau']))
    print(case,'trees',[(k,round(v['gap'],6),round(v['floor'],6)) for k,v in H['trees'].items() if k[:2]=='NF'])
def security(marg,ev,H):
    by=defaultdict(dict)
    def add(r,typ,d,value):
        by[typ,d,*basic(r)][r['seed']]=value
    for r in marg:
        if not r.get('n_eligible'):continue
        add(r,'unreach',r['direction'],r['frac_unreachable'])
        add(r,'median',r['direction'],r.get('median_eps',r.get('median')))
    curves=defaultdict(dict);raw=defaultdict(list);baseline=defaultdict(list)
    for r in ev:
        d=r['direction']
        if d=='all_union':
            add(r,'evade','all',r['evasion_rate'])
        elif d is None:
            baseline[basic(r)].append(r)
        else:
            raw[basic(r),d,r['eps']].append(r)
            if d=='all':curves[basic(r),r['seed']][r['eps']]=r['evasion_rate']
    for (key,d,eps),rs in raw.items():
        s,a,f,h,m,l,th=key
        if s==bot:continue
        put('Evasion budgets',tag(s,a,f,h,m,l,'same' if s==a else 'cross',d,th,eps),dict(n=len(rs),value=mean(r['evasion_rate'] for r in rs),denominator=mean(r['n_detected_at_zero'] for r in rs),
            F1=mean(r.get('macro_f1') for r in rs),AUC=mean(r.get('roc_auc') for r in rs),baseline=rs[0].get('trivial_baseline')))
    rate=defaultdict(list)
    for (key,k),curve in curves.items():
        s,a,f,h,m,l,th=key
        if not planned(m,l):continue
        z=[curve[i] for i in sorted(curve)]
        if len(z)!=6 or None in z:continue
        dec=any(y+1e-12<x for x,y in zip(z,z[1:]))
        for label in ['all',th,'matched' if k<3 else 'higher_seeds','bot' if s==bot else 'nf']:
            rate[label].append(dec)
    H['curves']={label:[sum(z),len(z),mean(z)] for label,z in rate.items()}
    fam=defaultdict(list);fampass=defaultdict(list)
    for key,g in by.items():
        typ,d,s,a,f,h,m,l,th=key;par='fp32_tflite' if f==nn else 'fp32'
        fake=not planned(m,l)
        p=by.get((typ,d,s,a,f,h,par,None,th),{})
        z={i:g[i]-p[i] for i in g if i in p and None not in (g[i],p[i])}
        if typ=='median':
            own=by['unreach',d,s,a,f,h,m,l,th];parent=by['unreach',d,s,a,f,h,par,None,th]
            z={i:v for i,v in z.items() if abs(own[i]-parent[i])<=.1}
        q=mde(list(z.values()));mu=mean(z.values())
        val=dict(n=len(g),value=mean(g.values()),parent=mean(p.values()),delta=mu,floor=q,above=bool(q and abs(mu)>q),planned=not fake,paired_n=len(z))
        if typ=='median':val['suppressed']=mean(own.values())>.5
        if typ=='evade':
            rs=baseline[s,a,f,h,m,l,th]
            F=mean(r['macro_f1'] for r in rs);A=mean(r['roc_auc'] for r in rs);bl=rs[0]['trivial_baseline']
            val.update(F1=F,AUC=A,baseline=bl,denominator=mean(r['n_detected_at_zero'] for r in rs))
            if m in fp and th=='fixed_0.5':
                fam[f+' '+h].append(val['value'])
                if F>bl+.02 and A>.55:fampass[f+' '+h].append(val['value'])
        put(typ,tag(s,a,f,h,m,l,'same' if s==a else 'cross',d,th),val)
        if s==b and f==dt and l==.6 and th=='fixed_0.5' and d=='all' and typ=='evade':H['check'][a]=val['value']
        if th!='fixed_0.5' or s==a or m in fp or typ=='median':continue
        same=by.get((typ,d,s,s,f,h,m,l,th),{});pref=by.get((typ,d,s,s,f,h,par,None,th),{})
        dz=[same[i]-pref[i] for i in same if i in pref and None not in (same[i],pref[i])]
        if len(dz)<2 or not z or q is None:continue
        ds=mean(dz);gap=mu-ds;floor=math.hypot(mde(dz),q);passed=abs(gap)>floor>0
        ownworse=gap<0 if typ=='evade' else gap>0
        absworse=ds>0 if typ=='evade' else ds<0
        oldkey=(s,a,f,h,m,l) in legacy[typ]
        put(typ+' gap',tag(s,a,f,h,m,l,'paired',d,th),dict(n=len(dz),ds=ds,dc=mu,gap=gap,floor=floor,above=passed,planned=not fake,legacy=oldkey))
        if passed and not fake and d=='all':
            H['security'].append([typ,s,a,h,m,l,ds,mu,gap,floor,ownworse,absworse,oldkey])
    H['family']={k:mean(v) for k,v in fam.items()}
    H['pass_family']={k:mean(v) for k,v in fampass.items()}
    for label,select in [('legacy',lambda z:z[-1]),('complete',lambda z:True)]:
        z=[r for r in H['security'] if select(r)]
        H[label]=[sum(r[-3] for r in z),len(z),sum(r[-3] and r[-2] for r in z),sum(r[0]=='evade' for r in z),sum(r[0]=='unreach' for r in z)]
for case in cases:
    H={'gate':{},'wide':[],'trees':{},'security':[],'check':{},'counts':Counter()}
    clean,g,m,e=data(case)
    P=gatecalc(g,H);accuracy(clean,H,P)
    security(m,e,H)
    if case!='published':
        H['changes']=read(root/case/'rerun/changes.json')
        H['verified']=read(root/case/'rerun/independent.json')
        chk=H['verified']
        assert abs(H['trees'][b+' 0.6']['gap']-chk['record_precision_gap'])<1.e-12
        assert abs(H['check'][b]-chk['union_same'])<1.e-12 and abs(H['check'][t]-chk['union_cross'])<1.e-12
    assert H['counts']['accuracy']==100
    print(case,'gate',[(k,r['pass_gate']) for k,r in H['gate'].items()])
    print('headline',H['counts'],H['wide'],H['legacy'],H['complete'],H['family'],H['curves'])
    print('security',H['security'])
    for k,y in H['family'].items():put('Headline',tag(f=k,m='fp32 evadability'),dict(value=y))
    for k,y in H['curves'].items():put('Headline',tag(m='decreasing curves',side=k),dict(value=y[2],denominator=y[1],n=y[0]))
    for k in ('legacy','complete'):
        z=H[k]
        put('Headline',tag(m='relative security sign',side=k),dict(value=z[0]/z[1] if z[1] else None,n=z[0],denominator=z[1]))
    put('Headline',tag(m='widened count'),dict(n=len(H['wide']),denominator=100))
    put('Headline',tag(m='Gate 2 passes'),dict(n=sum(r['pass_gate'] for r in H['gate'].values()),denominator=7))
    summaries[case]=H
(root/'heads.json').write_text(json.dumps(summaries,indent=1,ensure_ascii=False),'utf8')
fields=['n','same_f','same_roc','same_base','F1','AUC','baseline','pass_rule','calibrated_f','threshold_mean','value','parent','delta','ds','dc','gap','sd','floor','above','widened','gate','paired_n','denominator','suppressed','planned','legacy']
with (root/'02_all_cells.csv').open('w',newline='',encoding='utf-8-sig') as f:
    writer=csv.writer(f)
    writer.writerow(['section','source','target_or_pool','family','architecture','technique','level','side','direction','threshold','budget_or_seed']+[f'{field}_{v}' for field in fields for v in cases])
    for key,line in sorted(table.items(),key=lambda it:tuple(str(i) for i in it[0])):
        vals=[]
        for field in fields:
            used=any(f'{field}_{v}' in line for v in cases)
            for v in cases:
                x=line.get(f'{field}_{v}','not run' if used else '')
                vals.append('undefined' if x is None else x)
        writer.writerow(list(key)+vals)



