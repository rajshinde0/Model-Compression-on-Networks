"""Checks on the corrections. Run: python test_fixes.py  (each check stops the run if it fails)"""
import os,sys,json,importlib.util,numpy as np
os.environ.update(TF_USE_LEGACY_KERAS='1',TF_CPP_MIN_LOG_LEVEL='3')
W=sys.argv[1];ROOT='/tmp/ed/';C='/tmp/r2/clean/DOCUMENTATION/'
def mod(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
if W=='gaps':      # 1. both unseen networks kept; every row the old table had is unchanged
    fx='/tmp/r2/fx/orig/DOCUMENTATION/Security/scripts/'
    for f,fn,cells,old in(('evasion','gap','paired_cells','gap_cells'),('margin','gap_reach','reach_paired_cells','reach_gap_cells'),('margin','gap','paired_cells','gap_cells')):
        S=json.load(open(fx+f'results_{f}_summary.json'));A=mod(ROOT+f'removed/DOCUMENTATION/Security/scripts/{f}_analyse.py','new'+f);B=mod(C+f'Security/scripts/{f}_analyse.py','old'+f)
        n,o=getattr(A,fn)(S[cells]),getattr(B,fn)(S[cells]);k=lambda g:json.dumps([g[x] for x in('family','architecture','technique','level','source','threshold','cross_pool')]+[g.get('direction')])
        N,O={k(g):g for g in n},{k(g):g for g in o}
        assert len(N)==len(n) and all(N[q]==O[q] for q in O),fn
        bot=lambda L:sorted({g['cross_pool'] for g in L if g['source']=='Bot-IoT'})
        assert bot(n)==['IoT-23','TON_IoT'],bot(n)
        print('ok',f,fn,'rows',len(o),'->',len(n),'| Bot-IoT unseen networks',bot(o),'->',bot(n))
        if fn=='gap' and f=='evasion':
            e=[g for g in n if g['detectable_conservative'] and g['threshold']=='fixed_0.5'];eo=[g for g in o if g['detectable_conservative'] and g['threshold']=='fixed_0.5']
            print('   established, own network worse:',sum(g['d_evade_gap']<0 for g in eo),'of',len(eo),'->',sum(g['d_evade_gap']<0 for g in e),'of',len(e))
else:
    D=ROOT+W+'/DOCUMENTATION/';sys.path.insert(0,D+'Security/scripts');sys.path.insert(0,D+'Phase 3/scripts')
    import margin_driver as md,phase3_crosseval as pc,perturb as P
    h=md.h;J=lambda *a:json.load(open(ROOT+'out/'+'_'.join(a)+'.json'))
if W=='original':  # 2. with original data and split 11, trees and logistic regression still give the recorded numbers
    new=J('original','Bot-IoT','sk','11');rec=json.load(open(C+'Phase 3/scripts/results_phase3_records.json'))['records']
    R={(r['variant_id'],r['kind'],r['target']):r for r in rec};n=0
    for r in new['accuracy']:
        q=R[(r['variant_id'],r['kind'],r['target'])]
        for f in('macro_f1_at_0.5','roc_auc','node_count','file_bytes'):
            assert r[f]==q[f] or f=='file_bytes',(r['variant_id'],f,r[f],q[f]);n+=1
    print('ok',len(new['accuracy']),'accuracy records identical to the recorded ones')
    x='/tmp/r2/fx/orig/DOCUMENTATION/Security/scripts/results_evasion_records.json';R={(r['variant_id'],r['pool'],r['threshold'],r['direction'],r['eps']):r for r in json.load(open(x))['records']};n=b=0;big=0.
    for r in new['evasion']:
        if r['threshold']!='fixed_0.5' or r['direction']=='search':continue
        q=R.get((r['variant_id'],r['pool'],r['threshold'],r['direction'],r['eps']))
        if q:x_=abs((r['evasion_rate'] or 0)-(q['evasion_rate'] or 0));n+=1;b+=x_>1e-9;big=max(big,x_)
    print('evasion records compared',n,'different',b,'largest difference %.6f'%big);assert n and big<1e-4
    # 3. thresholds: stored for every tree and logistic regression variant, used, and equal to a separate calculation
    from sklearn.metrics import f1_score
    assert all(v['source_calibrated_threshold'] is not None for v in new['accounting'])
    T={v['variant_id']:v['source_calibrated_threshold'] for v in new['accounting']};print('ok thresholds',sorted(set(T.values())))
    assert all(abs(r['tau']-T[r['variant_id']])<1e-9 for r in new['evasion'] if r['threshold']=='source_calibrated')
    old={r['variant']:r['thr'] for r in json.load(open('/tmp/r2/thr_ws.json'))};m=[(T[k],old[k]) for k in T if k in old];assert m and all(abs(a-b)<1e-4 for a,b in m);print('ok',len(m),'thresholds equal my separate calculation of 29 December')
    v=dict(new['accounting'][0]);v.pop('source_calibrated_threshold')
    for load in(pc.load_variant_model,md.load_variant):
        try:load(v)
        except ValueError as e:print('ok a missing threshold stops the run:',str(e)[:60])
        else:raise SystemExit('FAIL missing threshold was accepted')
if W=='removed':   # 4. moving duration changes nothing for NF models, and still matters for Bot-IoT models
    for a,pool,must in((('removed','NF-ToN-IoT','128-64-32','11'),'NF-CIC2018',False),(('removed','NF-ToN-IoT','sk','11'),'NF-CIC2018',False),(('removed','Bot-IoT','32-16','11'),'IoT-23',True)):
        df=h.load_pool('target',pool).iloc[:4000];ch=0;leak=0
        for v in J(*a)['accounting']:
            if (v['technique'],v['level']) not in md.WANT[(v['family'],v['architecture'])]:continue
            tm,_=md.load_variant(v);p0=md.score(tm,df);p1=md.score(tm,P.perturb(df,(1.,0.,0.),20.));ch=max(ch,float(abs(p1-p0).max()))
            raw=h.smoothfeat if v['family']!='decision_tree' else h.treeprep;tm.prep_fn=raw;leak=max(leak,float(abs(md.score(tm,P.perturb(df,(1.,0.,0.),20.))-p0).max()))
        assert (ch>0)==must,(a,ch);print('ok',a[1],a[2],'largest score change when only duration moves: %.4f (without the pin: %.4f)'%(ch,leak))
print('ALL OK',W)
