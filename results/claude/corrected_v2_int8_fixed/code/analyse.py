"""Averages, ranges and tests over the 20 splits. Rules are in PLAN.md and were fixed before any result was seen."""
import json,glob,csv,math,os,sys,statistics as st,importlib.util
from collections import defaultdict,Counter
from scipy.stats import t as TD
OUT=sys.argv[1] if len(sys.argv)>1 else '/tmp/ed/res';os.makedirs(OUT,exist_ok=True)
C='/tmp/r2/clean/DOCUMENTATION/';FX='/tmp/r2/fx/orig/DOCUMENTATION/'
FP={'fp32','fp32_tflite'};DIR={'Bot-IoT':['IoT-23','TON_IoT'],'NF-BoT-IoT':['NF-ToN-IoT'],'NF-ToN-IoT':['NF-CIC2018']}
def load(copy,srcs):
    d=[json.load(open(f)) for f in sorted(glob.glob(os.environ.get('ED_IN','/tmp/ed/out')+f'/{copy}_*.json'))];return [x for x in d if x['source'] in srcs]
bot=load('removed',{'Bot-IoT'});NF={'NF-BoT-IoT','NF-ToN-IoT'}
RUN={'removed':bot+load('removed',NF),'repaired':bot+load('repaired',NF)}
if os.environ.get('MAIN_ONLY') or not any(x['source'] in NF for x in RUN['repaired']):RUN.pop('repaired')
# published numbers
pub_acc={(c['family'],c['architecture'],c['technique'],c['level'],c['source'],c['target']):c for c in json.load(open(FX+'Phase 3/scripts/results_phase3_summary.json'))['cells']}
PE=json.load(open(FX+'Security/scripts/results_evasion_summary.json'));PM=json.load(open(FX+'Security/scripts/results_margin_summary.json'))
f4=lambda x:None if x is None else round(x,4)
def test(v):
    n=len(v);m=st.fmean(v);s=st.stdev(v) if n>1 else 0.
    se=s*math.sqrt(1/n+1/9)
    p=1. if se==0 and abs(m)<1e-12 else 0. if se==0 else 2*TD.sf(abs(m/se),n-1)
    return dict(splits=n,mean=m,sd=s,lowest=min(v),highest=max(v),splits_up=sum(x>1e-9 for x in v),splits_down=sum(x<-1e-9 for x in v),ci95=TD.ppf(.975,n-1)*se if n>1 else None,p=p)
def bh(rows):
    o=sorted(rows,key=lambda r:r['p']);q=1.;n=len(o)
    for i in range(n,0,-1):q=min(q,o[i-1]['p']*n/i);o[i-1]['q']=q;o[i-1]['established']=q<=.05
def per_split(recs,key,val):
    """average over model seeds inside a split"""
    g=defaultdict(lambda:defaultdict(list))
    for r in recs:
        x=val(r)
        if x is not None:g[key(r)][r['split']].append(x)
    return {k:{s:st.fmean(v) for s,v in d.items()} for k,d in g.items()}
def write(name,rows):
    F=[]
    for r in rows:F+= [k for k in r if k not in F]
    w=csv.DictWriter(open(f'{OUT}/{name}.csv','w',newline=''),F);w.writeheader()
    for r in rows:w.writerow({k:(('%.6g'%v) if isinstance(v,float) else v) for k,v in r.items()})
VK=lambda r:(r['family'],r['architecture'],r['technique'],r['level'],r['source'])
par=lambda k:(k[0],k[1],'fp32_tflite' if k[0]=='keras_mlp' else 'fp32',None)+k[4:]
names=('family','architecture','technique','level','source')
S={}
for m,D in RUN.items():
    z=S[m]={'splits':{f"{s} {p}":len({x['split'] for x in D if x['source']==s and x['part']==p}) for s in DIR for p in('sk','128-64-32','32-16')}}
    A=[r for x in D for r in x['accuracy']];E=[r for x in D for r in x['evasion']];M=[r for x in D for r in x['margin']]
    # ---- accuracy
    get=lambda f:per_split(A,lambda r:VK(r)+(r['kind'],r['target']),lambda r:r.get(f))
    F1,RO,FC=get('macro_f1_at_0.5'),get('roc_auc'),get('macro_f1_at_source_threshold');rows=[];lev=[]
    for k in sorted({k[:5] for k in F1},key=str):
        for t in DIR[k[4]]:
            a,b=F1[k+('same',k[4])],F1[k+('cross',t)];p=par(k);pa,pb=F1[p+('same',k[4])],F1[p+('cross',t)];sp=sorted(a)
            base=dict(zip(names,k),unseen=t);g=[a[s]-b[s] for s in sp]
            lev.append(dict(base,own_f1=st.fmean(a.values()),own_f1_lowest=min(a.values()),own_f1_highest=max(a.values()),unseen_f1=st.fmean(b.values()),unseen_f1_lowest=min(b.values()),unseen_f1_highest=max(b.values()),gap=st.fmean(g),gap_lowest=min(g),gap_highest=max(g),
              own_roc=st.fmean(RO[k+('same',k[4])].values()),unseen_roc=st.fmean(RO[k+('cross',t)].values()),unseen_f1_calibrated=st.fmean(FC[k+('cross',t)].values()),splits_pass_gate=st.fmean([r['pass_rule6'] for r in A if VK(r)==k and r['target']==t and r['kind']=='cross'])*len(sp)))
            if k[2] in FP:continue
            ds=[a[s]-pa[s] for s in sp];dc=[b[s]-pb[s] for s in sp];dg=[x-y for x,y in zip(ds,dc)];q=pub_acc.get(k+(t,))
            c4=FC[k+('cross',t)];p4=FC[p+('cross',t)]
            rows.append(dict(base,**test(dg),own_change=st.fmean(ds),unseen_change=st.fmean(dc),unseen_roc_change=st.fmean([RO[k+('cross',t)][s]-RO[p+('cross',t)][s] for s in sp]),unseen_change_calibrated=st.fmean([c4[s]-p4[s] for s in sp]),
              paper_mean=q and q['mean_d_gap'],paper_established=q and q['detectable_conservative'],_v=dict(zip(sp,dg))))
    bh(rows);z['acc']=rows;z['lev']=lev
    # ---- evasion: attacker-optimal union
    ev=per_split([r for r in E if r['direction']=='all_union'],lambda r:VK(r)+(r['kind'],r['pool'],r['threshold']),lambda r:r['evasion_rate'])
    er=[];gr=[];bl=[]
    pe={(c['family'],c['architecture'],c['technique'],c['level'],c['source'],c['kind'],c['pool'],c['threshold']):c for c in PE['paired_cells']}
    for k,v in sorted(ev.items(),key=str):
        base=dict(zip(names,k[:5]),kind=k[5],pool=k[6],threshold=k[7]);x=list(v.values());p=ev[par(k)]
        r=dict(base,evadable=st.fmean(x),evadable_lowest=min(x),evadable_highest=max(x),splits_over_95=sum(i>.95 for i in x))
        bl.append(r)
        if k[2] in FP:continue
        sp=sorted(set(v)&set(p));q=pe.get(k);er.append(dict(base,evadable=r['evadable'],evadable_uncompressed=st.fmean(p.values()),**test([v[s]-p[s] for s in sp]),paper_mean=q and q['mean_d_evade'],paper_established=q and q['detectable_conservative']))
        if k[5]=='cross':
            o=ev[k[:5]+('same',k[4],'fixed_0.5')];op=ev[par(k)[:5]+('same',k[4],'fixed_0.5')];sp=[s for s in sp if s in o and s in op]
            gr.append(dict(zip(names,k[:5]),unseen=k[6],threshold=k[7],own_change=st.fmean([o[s]-op[s] for s in sp]),unseen_change=st.fmean([v[s]-p[s] for s in sp]),**test([(v[s]-p[s])-(o[s]-op[s]) for s in sp])))
    for R in(er,gr):
        for th in('fixed_0.5','source_calibrated'):bh([r for r in R if r['threshold']==th])
    z['ev']=er;z['gap']=gr;z['evlev']=bl
    # ---- margin: share of flows no budget can move
    mu=per_split([r for r in M if r['direction']=='all' and r['threshold']=='fixed_0.5'],lambda r:VK(r)+(r['kind'],r['pool']),lambda r:r['frac_unreachable']);ur=[];ug=[]
    for k,v in sorted(mu.items(),key=str):
        if k[2] in FP:continue
        p=mu[par(k)];sp=sorted(set(v)&set(p));ur.append(dict(zip(names,k[:5]),kind=k[5],pool=k[6],unreachable=st.fmean(v.values()),unreachable_uncompressed=st.fmean(p.values()),**test([v[s]-p[s] for s in sp])))
        if k[5]=='cross':
            o=mu[k[:5]+('same',k[4])];op=mu[par(k)[:5]+('same',k[4])];sp=[s for s in sp if s in o and s in op]
            ug.append(dict(zip(names,k[:5]),unseen=k[6],own_change=st.fmean([o[s]-op[s] for s in sp]),unseen_change=st.fmean([v[s]-p[s] for s in sp]),**test([(v[s]-p[s])-(o[s]-op[s]) for s in sp])))
    bh(ur);bh(ug);z['un']=ur;z['ungap']=ug
    # ---- baseline evadability per model: average over the 7 test pools, then over splits
    fam=lambda k:k[0] if k[0]!='keras_mlp' else 'MLP('+k[1]+')';B=defaultdict(lambda:defaultdict(list))
    for k,v in ev.items():
        if k[2] in FP and k[7]=='fixed_0.5':
            for s,x in v.items():B[fam(k)][s].append(x)
    z['base']={f:{s:st.fmean(x) for s,x in d.items() if len(x)==7} for f,d in B.items()}
    # ---- curves that fall at least once, every cell counted equally
    G=defaultdict(dict)
    for r in E:
        if r['direction']=='all' and r['evasion_rate'] is not None:G[VK(r)+(r['pool'],r['kind'],r['threshold'],r['split'],r['seed'])][r['eps']]=r['evasion_rate']
    H=defaultdict(lambda:defaultdict(list))
    for k,c in G.items():
        y=[c[e] for e in sorted(c)]
        if len(y)==6:H[k[8]][k[:8]].append(any(a>b+1e-12 for a,b in zip(y,y[1:])))
    z['fall']={s:st.fmean(st.fmean(x) for x in d.values()) for s,d in H.items()};z['curves']=len(G)
    # ---- 16-query attacker, same model and pool, both at their best budget
    sb=defaultdict(list)
    for r in E:
        if r['direction']=='search' and r['evasion_rate'] is not None:sb[VK(r)+(r['kind'],r['pool'],r['split'],r['seed'])].append(r['evasion_rate'])
    nb={VK(r)+(r['kind'],r['pool'],r['split'],r['seed']):r['evasion_rate'] for r in E if r['direction']=='all_union' and r['threshold']=='fixed_0.5' and r['evasion_rate'] is not None}
    Q=defaultdict(lambda:defaultdict(list))
    for k,v in sb.items():
        if k in nb:Q[k[:7]][k[7]].append((max(v),nb[k]))
    z['query']=[dict(zip(names+('kind','pool'),k),with_queries=st.fmean(st.fmean(a for a,_ in x) for x in d.values()),without=st.fmean(st.fmean(b for _,b in x) for x in d.values()),gain=st.fmean(st.fmean(a-b for a,b in x) for x in d.values())) for k,d in Q.items()]
    ps=defaultdict(list)
    for k,d in Q.items():
        for s,x in d.items():ps[s].append(st.fmean(a-b for a,b in x))
    z['query_split']={s:st.fmean(x) for s,x in ps.items()}
    for n,r in(('accuracy_change',rows),('accuracy_levels',lev),('evasion_change',er),('evasion_levels',bl),('evasion_own_vs_unseen',gr),('unreachable_change',ur),('unreachable_own_vs_unseen',ug),('query_attacker',z['query'])):write(f'{m}_{n}',[{a:b for a,b in x.items() if a!='_v'} for x in r])
if __name__=='__main__':
    lab=lambda r:' '.join(str(x) for x in(r['family'].replace('keras_','').replace('decision_',''),r['architecture'],r['technique'],r['level'] or '',r['source'],'->',r.get('unseen') or r.get('pool'),r.get('threshold','')[:5]))
    for m,z in S.items():
        print('\n########',m,z['splits'])
        a=z['acc'];e=[r for r in a if r['established']];print('ACCURACY cells',len(a),'established',len(e),'widened',sum(r['mean']>0 for r in e),'narrowed',sum(r['mean']<0 for r in e),'| paper established now:',[(lab(r),f4(r['mean'])) for r in e if r['paper_established']].__len__(),'of',sum(bool(r['paper_established']) for r in a))
        for r in sorted(a,key=lambda r:-r['mean']):
            if r['mean']>0 and(r['established'] or r['p']<.05) or (r['paper_established'] and r['paper_mean']>0) or (r['paper_mean'] or 0)>.05:print('  +',lab(r),'%+.4f [%+.3f,%+.3f] up %d/%d q %.3g'%(r['mean'],r['lowest'],r['highest'],r['splits_up'],r['splits'],r['q']),'EST' if r['established'] else '','| own %+.3f unseen %+.3f roc %+.3f | paper %+.4f %s'%(r['own_change'],r['unseen_change'],r['unseen_roc_change'],r['paper_mean'] or 0,'EST' if r['paper_established'] else ''))
        for r in sorted(e,key=lambda r:r['mean']):
            if r['mean']<0:print('  -',lab(r),'%+.4f [%+.3f,%+.3f] down %d q %.3g | own %+.3f unseen %+.3f roc %+.3f'%(r['mean'],r['lowest'],r['highest'],r['splits_down'],r['q'],r['own_change'],r['unseen_change'],r['unseen_roc_change']),'| paper %+.3f %s'%(r['paper_mean'] or 0,'EST' if r['paper_established'] else ''))
        print('GATE',[(r['family'][:8],r['architecture'],r['source'],r['unseen'],round(r['splits_pass_gate'],1),'F1 %.3f/%.3f roc %.3f'%(r['own_f1'],r['unseen_f1'],r['unseen_roc'])) for r in z['lev'] if r['technique'] in FP])
        print('BASE',{f:'%.1f%% [%.1f,%.1f] n%d'%(100*st.fmean(d.values()),100*min(d.values()),100*max(d.values()),len(d)) for f,d in z['base'].items() if d})
        b=z['base'];ss=sorted(set.intersection(*[set(d) for d in b.values()])) if b else []
        print('  easiest',Counter(max(b,key=lambda f:b[f][s]) for s in ss),'hardest',Counter(min(b,key=lambda f:b[f][s]) for s in ss),'big MLP > tree',sum(b['MLP(128,64,32)'][s]>b['decision_tree'][s] for s in ss),'of',len(ss))
        if z['fall']:print('FALL %.1f%% [%.1f,%.1f] curves %d'%(100*st.fmean(z['fall'].values()),100*min(z['fall'].values()),100*max(z['fall'].values()),z['curves']))
        for th in('fixed_0.5','source_calibrated'):
            x=[r for r in z['ev'] if r['threshold']==th];e=[r for r in x if r['established']];print('EVASION',th,'cells',len(x),'established easier',sum(r['mean']>0 for r in e),'harder',sum(r['mean']<0 for r in e))
            for r in e:print('   ',lab(r),r['kind'],'%.3f -> %.3f (%+.3f [%+.2f,%+.2f] up %d down %d) q %.3g'%(r['evadable_uncompressed'],r['evadable'],r['mean'],r['lowest'],r['highest'],r['splits_up'],r['splits_down'],r['q']),'| paper %+.3f %s'%(r['paper_mean'] or 0,'EST' if r['paper_established'] else ''))
            x=[r for r in z['gap'] if r['threshold']==th];e=[r for r in x if r['established']];print('OWN VS UNSEEN',th,'cells',len(x),'mean<0 (own worse)',sum(r['mean']<0 for r in x),'established own worse',sum(r['mean']<0 for r in e),'unseen worse',sum(r['mean']>0 for r in e))
            for r in e:print('   ',lab(r),'own %+.3f unseen %+.3f gap %+.3f up %d down %d q %.3g'%(r['own_change'],r['unseen_change'],r['mean'],r['splits_up'],r['splits_down'],r['q']))
        x=[r for r in z['un'] if r['established']];print('UNREACHABLE cells',len(z['un']),'established fewer unreachable (weaker)',sum(r['mean']<0 for r in x),'more',sum(r['mean']>0 for r in x));x=[r for r in z['ungap'] if r['established']];print('  own vs unseen established own worse',sum(r['mean']>0 for r in x),'unseen worse',sum(r['mean']<0 for r in x),[lab(r) for r in x])
        print('TREES');[print('   ',lab(r),r['kind'],'%.3f [%.3f,%.3f] >95%%: %d'%(r['evadable'],r['evadable_lowest'],r['evadable_highest'],r['splits_over_95'])) for r in z['evlev'] if r['family']=='decision_tree']
        q=z['query'];print('QUERY without %.3f with %.3f gain %+.3f largest %+.3f'%(st.fmean(r['without'] for r in q),st.fmean(r['with_queries'] for r in q),st.fmean(r['gain'] for r in q),max(r['gain'] for r in q)),'split range %+.3f..%+.3f'%(min(z['query_split'].values()),max(z['query_split'].values())))
        g=defaultdict(list);[g[(r['family'],r['technique'],r['level'],r['kind'])].append(r['gain']) for r in q];print('   largest paper-style group',max((st.fmean(v),k) for k,v in g.items()))
