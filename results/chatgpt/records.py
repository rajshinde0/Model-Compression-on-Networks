"""Independent reductions of recorded measurements. Run after pools.py and trees.py. No project imports."""
from pools import *
import scipy
from scipy.stats import chi2
from collections import Counter,defaultdict
from statistics import fmean,stdev
from math import sqrt,hypot
def get(n,s):
    return read(docs/(f'Phase {n}' if type(n)==int else n)/'scripts'/f'results_{s}.json')
def csv(name,rows):pd.DataFrame(rows).to_csv(out/(name+'.csv'),index=False)
fp={'fp32','fp32_tflite'}
def upper(n):return sqrt((n-1)/chi2.ppf(.025,n-1))
def floor(x):
    n=len(x)
    return 2.8*stdev(x)/sqrt(n) if n>1 else 0.
def con(x):return floor(x)*{3:6.28,10:1.83}[len(x)]
def clean():
    screen=[r for r in get(0,'matrix_v2') if r['verdict']!='n/a']
    for test in ['any','both','dt','nn']:
        hits=set()
        for r in screen:
            flags=[r[m+'_f1']>r['baseline']+.02 and r[m+'_roc']>.55 for m in ['rf','dt','nn']]
            if dict(any=any(flags),both=any(flags[:2]) and flags[2],dt=flags[1],nn=flags[2])[test]:
                hits.add((r['source'],r['target']))
        print(test,len(screen),len(hits),[(a,b) for a,b in hits if a<b and (b,a) in hits])
    v=get(2,'compression_accounting')['variants']+get(2,'compression_accounting_mlp32')['variants']
    print('inventory',len(v),len(set(r['variant_id'] for r in v)),Counter(r['technique'] for r in v))
    r3=get(3,'phase3_records')['records']
    p1={(r['base_model_id'],r['target']):r for r in get(1,'phase1_matrix')}
    k='macro_f1_at_0.5'
    indexed={(r['variant_id'],r['target']):r for r in r3}
    parents={(r['parent_base_model_id'],r['target']):r for r in r3 if r['technique'] in fp}
    assert len(indexed)==len(r3)
    mlp=[(r,p1[key]) for key,r in parents.items() if r['kind']=='cross' and r['family']=='keras_mlp' and key in p1]
    print('parent checks',len(mlp),sum(r[k]!=q[k] for r,q in mlp),sum(r['roc_auc']!=q['roc_auc'] for r,q in mlp),max(abs(r[k]-q[k]) for r,q in mlp))
    print('DT LR threshold',Counter(r['source_calibrated_threshold'] for r in r3 if r['kind']=='cross' and r['family']!='keras_mlp'))
    print('DT LR P1 differing',sum(r['kind']=='cross' and r['family']!='keras_mlp' and p1[key]['source_calibrated_threshold']!=.5 for key,r in parents.items()))
    groups=defaultdict(list)
    for r in r3:
        if r['kind']!='cross':continue
        s,t=r['source'],r['target']
        a=indexed[r['variant_id'],s]; b=parents[r['parent_base_model_id'],s]; c=parents[r['parent_base_model_id'],t]
        assert a['seed']==b['seed']==c['seed']==r['seed']
        ds=a[k]-b[k];dc=r[k]-c[k]
        groups[s,t,r['family'],r['architecture'],r['technique'],r['level']].append((ds-dc,ds,dc,r['roc_auc']-c['roc_auc'],int(r['pass_rule6'])-int(c['pass_rule6']),r['seed']))
    rows=[]
    for (s,t,f,a,m,l),vals in groups.items():
        dg,ds,dc,dr,passes,seeds=zip(*vals)
        n=len(dg);assert sorted(seeds)==list(range(n))
        mu=fmean(dg);p=floor(dg);q=con(dg)
        rows.append(dict(source=s,target=t,family=f,arch=a,method=m,level=l,n=n,ds=fmean(ds),dc=fmean(dc),gap=mu,roc_delta=fmean(dr),passes=sum(passes),
            sd=stdev(dg),primary=p,conservative=q,exact_factor_floor=p*upper(n),detect=abs(mu)>p>0,est=abs(mu)>q>0,est_exact=abs(mu)>p*upper(n)>0))
    csv('clean',rows)
    x=pd.DataFrame(rows)
    print('cells',len(x),x.n.sum(),x.groupby('method')[['n','detect','est','est_exact']].sum())
    print('non-reference',x[~x.method.isin(fp)].shape,'zero',Counter(x[x.sd==0].method),'lost',Counter(x[x.passes<0].method))
    print('largest signed vs abs',x.loc[[x.gap.idxmax(),x.gap.abs().idxmax()]].to_string(index=False))
    print('floors',upper(3),upper(10),scipy.__version__)
    narrow=x[x.detect&(x.gap<0)]
    up=narrow[(narrow.dc>.005)&(narrow.ds>-.005)]
    print('narrow',len(narrow),((narrow.ds<-.005)&(narrow.dc>=-.005)).sum(),((narrow.ds<-.005)&(narrow.dc<-.005)).sum(),len(up),Counter(np.sign(up.roc_delta.where(up.roc_delta.abs()>=.01,0))))
    print(x[x.est&(x.gap>0)].to_string(index=False))
    print('ptq',x[x.method=='ptq_int8'].to_string(index=False))
def hardware():
    runs=[]; cells=defaultdict(list)
    for file in ['mlp','sklearn','sklearn_reversed']:
        for r in get(4,'pi_benchmark_'+file)['records']:
            runs.append(r)
            if file.endswith('reversed'):continue
            e=r if file=='mlp' else r['per_input_set']['same']
            cells[r['family'],r['architecture'],r['technique'],r['level']].append((r['file_bytes'],e['per_flow_full_call']['median_us'],e['throughput']['1024']['flows_per_s'],r['peak_rss_kb']))
    print('runs',len(runs),sum(not r['accepted'] for r in runs),len(set(r['variant_id'] for r in runs)),Counter(r['seeds']['model'] for r in runs))
    rows=[]
    for (f,a,m,l),g in cells.items():
        b,u,t,rss=map(fmean,zip(*g))
        p=cells[f,a,'fp32_tflite' if f=='keras_mlp' else 'fp32',None]
        rows.append(dict(family=f,arch=a,method=m,level=l,n=len(g),size=b,us=u,batch=t,rss=rss,ratio=u/fmean(x[1] for x in p),saved=fmean(x[0] for x in p)-b))
    csv('pi',rows)
    d=pd.DataFrame(rows)
    print('hardware',d.us.max()/d.us.min(),d[d.family=='keras_mlp'].rss.agg(['min','max']).tolist())
    print(d[~d.method.isin(['prune_then_int8'])].to_string(index=False))
    trade=get(5,'tradeoff')['rows']
    print('decision',Counter(r['verdict'] for r in trade),Counter(r['axes_measured'] for r in trade))
def security():
    # No new perturbations. Count only stored outcomes. Keep pool in every cross key.
    ev=get('Security','evasion_records')['records']
    print('evasion',len(ev),len(set(r['variant_id'] for r in ev)))
    def key(r):return r['variant_id'],r['pool'],r['threshold']
    curves=defaultdict(dict);unions={}; rows=[]
    def append(r,metric,d,val,den):
        rows.append(dict(metric=metric,source=r['source'],pool=r['pool'],threshold=r['threshold'],axis=d,arch=r['architecture'],family=r['family'],method=r['technique'],level=r['level'],seed=r['seed'],value=val,denominator=den))
    for r in ev:
        if r['direction'] not in ('all','all_union'):continue
        n=r['n_detected_at_zero']
        rate=r['n_evaded']/n if n else None
        assert rate==r['evasion_rate']
        if r['direction']=='all_union':
            unions[key(r)]=rate
            append(r,'evade','all',rate,n)
        else:curves[key(r)][r['eps']]=rate
    tests=[]
    for k,curve in curves.items():
        a=[curve[i] for i in sorted(curve)]
        if len(a)!=6 or None in a:continue
        u=unions[k]
        assert max(a)<=u+1e-12 and u<=sum(a)+1e-12
        tests.append(dict(variant=k[0],pool=k[1],threshold=k[2],decrease=any(y<x-1e-12 for x,y in zip(a,a[1:])),best=max(a),last=a[-1],union=u))
    print('curve counts',len(curves),len(tests),sum(r['decrease'] for r in tests))
    csv('curves',tests)
    m=get('Security','margin_records')['records']
    print('margin',len(m),len(set(r['variant_id'] for r in m)))
    grid=[]; violation=[]; pooled=0
    for r in m:
        if 'eps_star' not in r:continue
        z=r['eps_star'];n=len(z)
        assert n==r['n_eligible'] and n-z.count(None)==r['n_reachable']
        append(r,'unreach',r['direction'],z.count(None)/n,n)
        if r['direction']=='all':
            if r['threshold']=='fixed_0.5' and r['technique'] in fp:pooled+=n
            delta=unions[key(r)]-sum(a is not None and a<=69 for a in z)/n;grid.append(abs(delta));violation.append(delta)
    del m
    print('violate .03',sum(z>.03 for z in violation),max(violation));print('grid max abs',max(grid),len(grid),'pooled',pooled)
    csv('security_seed',rows)
    x=pd.DataFrame(rows)
    base=x[(x.metric=='evade')&x.method.isin(fp)]
    for label,df in [('all',base),('fixed',base[base.threshold=='fixed_0.5']),('cross fixed',base[(base.threshold=='fixed_0.5')&(base.source!=base.pool)])]:
        print(label,df.groupby(['family','arch']).value.mean())
    # Same-side calibration is unavailable. Only fixed threshold can enter a difference of differences.
    ref={}; by=defaultdict(dict)
    for r in rows:
        if r['threshold']!='fixed_0.5':continue
        k=tuple(r[c] for c in ('metric','axis','family','arch','source','pool','seed'))
        if r['method'] in fp:ref[k]=r['value']
        else:by[k[:-1]+(r['method'],r['level'])][r['seed']]=r['value']
    stats=[];gaps=[];deltas={}
    for k,vals in by.items():
        metric,d,f,a,s,t,m,l=k
        assert sorted(vals)==list(range(len(vals)))
        p=[ref[k[:6]+(i,)] for i in sorted(vals)]
        z=[vals[i]-p[i] for i in sorted(vals)]
        deltas[k]=z
        stats.append(dict(metric=metric,axis=d,family=f,arch=a,source=s,pool=t,method=m,level=l,parent=fmean(p),child=fmean(vals.values()),delta=fmean(z),floor=con(z)))
    csv('security_pairs',stats)
    for k,cross in deltas.items():
        metric,d,f,a,s,t,m,l=k
        if s==t:continue
        same=deltas[metric,d,f,a,s,s,m,l]
        assert len(same)==len(cross)
        z=[u-v for u,v in zip(cross,same)]
        q=hypot(con(cross),con(same)); paired=con(z)
        gaps.append(dict(metric=metric,axis=d,family=f,arch=a,source=s,target=t,method=m,level=l,
           same=fmean(same),cross=fmean(cross),gap=fmean(z),combined=q,passes=abs(fmean(z))>q>0,
           paired=paired,paired_pass=abs(fmean(z))>paired>0))
    for metric,file,field in [('evade','evasion','gap_cells'),('unreach','margin','reach_gap_cells')]:
        orig=get('Security',file+'_summary')[field]
        for r in [r for r in gaps if r['metric']==metric]:
            found=[v for v in orig if (v.get('direction','all'),v['source'],v['cross_pool'],v['architecture'],v['family'],v['technique'],v['level'])==tuple(r[c] for c in ('axis','source','target','arch','family','method','level'))]
            r['in_original']=bool(found)
            if found:
                assert abs(r['gap']-found[0]['d_'+metric+'_gap'])<1e-12
                assert r['passes']==found[0]['detectable_conservative']
        print(metric,'published',len(orig),'retained',sum(r['in_original'] for r in gaps if r['metric']==metric))
    csv('security_gaps',gaps)
    g=pd.DataFrame(gaps)
    print(g[g.axis=='all'].drop(columns='axis').groupby(['metric','in_original'])[['passes','paired_pass']].agg(['size','sum']))
    print(g[(g.axis=='all')&(g.passes|g.paired_pass)].to_string(index=False))
    print(pd.DataFrame(stats).query("axis=='all' and source=='Bot-IoT' and family=='decision_tree'").to_string(index=False))
    search=get('Security','evasion_summary')['stronger_attacker']
    diff=[r['search']-r['nofeedback'] for r in search]
    print('search groups',len(diff),fmean(diff),max(diff))
if __name__=='__main__':
    clean()
    hardware()
    security()


