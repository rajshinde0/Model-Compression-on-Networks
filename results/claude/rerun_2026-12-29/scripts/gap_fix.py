"""The project's gap tables key by source only, so Bot-IoT's two unseen networks overwrite each other. Same functions, but one unseen pool at a time."""
import io,contextlib,csv,sys
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('/tmp/r2/sec_analyse.py').read().split("key=lambda c:")[0])
def full(fn,cells):
    out={}
    pools={c['pool'] for c in cells if c['kind']=='cross'}
    for p in sorted(pools):
        for g in fn([c for c in cells if c['kind']=='same' or c['pool']==p]):
            out[(g['family'],g['architecture'],g['technique'],g['level'],g['source'],g.get('direction'),g['threshold'],g['cross_pool'])]=g
    return list(out.values())
W=csv.writer(open('/tmp/r2/deliver/gap_fix.csv','w',newline=''));W.writerow('data measure family architecture technique level source unseen threshold own_change unseen_change gap floor established in_project_table'.split())
for m in modes:
    r=res[m]
    for nm,fn,cells,old,gk,s,x in(('evasion',ea.gap,r['pe'],r['ge'],'d_evade_gap','d_evade_same','d_evade_cross'),('unreachable',ma.gap_reach,r['cm'],r['gm'],'d_unreach_gap','d_unreach_same','d_unreach_cross')):
        F=full(fn,cells);own=(lambda g:g[gk]<0) if nm=='evasion' else (lambda g:g[gk]>0)
        O={(g['family'],g['architecture'],g['technique'],g['level'],g['source'],g.get('direction'),g['threshold'],g['cross_pool']) for g in old}
        sel=lambda L:[g for g in L if g['detectable_conservative'] and g.get('direction','all') in('all',None)]
        a,b=sel(old),sel(F)
        print(m,nm,'| table size',len(old),'->',len(F),'| established',len(a),'own worse',sum(map(own,a)),'-> established',len(b),'own worse',sum(map(own,b)),'unseen worse',len(b)-sum(map(own,b)))
        # fixed threshold only
        b5=[g for g in b if g['threshold']=='fixed_0.5'];print('     fixed 0.5 only:',len(b5),'own',sum(map(own,b5)))
        for g in b:
            k=(g['family'],g['architecture'],g['technique'],g['level'],g['source'],g.get('direction'),g['threshold'],g['cross_pool'])
            if k not in O or g['source']=='Bot-IoT':print('    ',g['family'][:8],g['architecture'],g['technique'],g['level'],g['source'],'->',g['cross_pool'],g['threshold'],'own %+.4f unseen %+.4f gap %+.4f floor %.4f'%(g[s],g[x],g[gk],g['mde_conservative_combined']),'' if k in O else 'DROPPED BY PROJECT TABLE')
        for g in F:
            if g.get('direction') in('all',None):
                k=(g['family'],g['architecture'],g['technique'],g['level'],g['source'],g.get('direction'),g['threshold'],g['cross_pool'])
                W.writerow([m,nm,*[str(z) for z in(g['family'],g['architecture'],g['technique'],g['level'],g['source'],g['cross_pool'],g['threshold'])],round(g[s],4),round(g[x],4),round(g[gk],4),'' if g['mde_conservative_combined'] is None else round(g['mde_conservative_combined'],4),g['detectable_conservative'],k in O])
