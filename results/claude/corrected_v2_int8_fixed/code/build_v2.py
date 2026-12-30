"""Fill the texts of version 2 from the final tables and assemble deliver2/."""
import csv,json,re,subprocess,shutil,os,io,contextlib
from collections import Counter
P='/tmp/ed/';O=P+'deliver2/'
RD=lambda f:list(csv.DictReader(open(P+'res2/'+f)))
F=RD('removed_pruning_fresh_start.csv');W=RD('removed_pruning_against_retraining_only.csv')
e=lambda r,v:0 if r[v+'_established']!='True' else (1 if float(r[v+'_change'])>0 else -1)
def ch(m,k,f=lambda r:True):
    R=[r for r in F if r['measure']==m and r['kind']==k and r['chained_change'] and f(r)];return len(R),sum(e(r,'chained')!=e(r,'fresh') for r in R),sum(e(r,'chained')!=0 for r in R),sum(e(r,'fresh')!=0 for r in R),sum(e(r,'chained')==e(r,'fresh')!=0 for r in R)
gap=ch('accuracy gap','gap');own=ch('macro-F1','own');uns=ch('macro-F1','unseen');eo=ch('evadable','own');eu=ch('evadable','unseen')
nf=ch('accuracy gap','gap',lambda r:r['source']!='Bot-IoT')
assert gap==(64,11,26,19,17) and own==(48,3,4,7,4) and uns==(64,5,21,18,17) and (eo[0]+eu[0],eo[1]+eu[1])==(28,4) and nf==(32,8,11,3,3),(gap,own,uns,eo,eu,nf)
assert not any(r['chained_minus_fresh_established']=='True' for r in F)
G=[r for r in W if r['kind']=='gap'];assert len(G)==64 and not any(r['established']=='True' for r in G)
# ---- claims
T=open(P+'claims.py').read()
fill={'@FRESH_WRITE':'Say that the levels are cumulative, or use the fresh-start numbers. The advice stays the same, 8 of the 11 narrowed NF gaps do not',
'@FRESH_V3S':'Same. Small network at 0.8 is a bad trade','@FRESH_V3':'Not worth it at every level, 0 bytes saved. On NF-ToN-IoT the small network also loses own-network F1 at 0.6 and 0.8 (0.016 and 0.043). Starting each level fresh gives the same advice',
'@FRESH_V5S':'0.8 becomes a trade-off, evasion gets easier. 0.2 to 0.6 unresolved','@FRESH_V5':'0.8 is Free by the rule, but the small network loses 0.042 F1 on NF-ToN-IoT. When started fresh the large one loses 0.023 as well. 0.2 to 0.6 unresolved, evasion was not scored there'}
for k,v in fill.items():
    assert k in T or k in('@FRESH_V3','@FRESH_V5'),k;T=T.replace(k,v)
new="""add('A12','Accuracy','Gap changes after pruning a network come from the pruning','assumed','20 splits, extra check, 120 jobs','11 NF gaps narrowed with the chained levels, 3 with fresh ones. Against a network retrained equally long without pruning, 0 of 64 is established','Not run',F,'certain','Do not credit network pruning with a gap change. This test cannot separate it from extra training','tables/removed_pruning_*.csv')
"""
if "add('A12'" not in T:T=T.replace('# ---- hardware\n',new+'# ---- hardware\n')
assert '@' not in T;open(P+'claims_final.py','w').write(T)
os.makedirs(O,exist_ok=True)
tab=subprocess.run(['/tmp/lt/t/bin/python',P+'claims_final.py',O],capture_output=True,text=True,check=True).stdout
C=list(csv.DictReader(open(O+'CLAIMS_RECORD.csv',encoding='utf-8-sig')));n=Counter(c['status'] for c in C);print(len(C),n)
mean={'HOLDS':'Stays as it is','HOLDS, NEW NUMBERS':'True, but the numbers change','DEPENDS ON DURATION':'True in one version of the NF data only','FAILED':'Tested and not supported','WRONG AS WRITTEN':'The sentence does not match your own files or code','NOT RETESTED':'Kept as recorded'}
st='\n'.join(f"| **{k}** | {v} | {', '.join(c['id'] for c in C if c['status']==k)} ({n[k]}) |" for k,v in mean.items())
bad=n['FAILED']+n['DEPENDS ON DURATION']+n['WRONG AS WRITTEN']
H=open(P+'claims_head.md').read()+tab.split('\n',1)[1]+open(P+'claims_tail.md').read()
sub={'@NBAD':bad,'@NALL':len(C),'@NFAIL':n['FAILED'],'@NDEP':n['DEPENDS ON DURATION'],'@NWRONG':n['WRONG AS WRITTEN'],'@NOK':len(C)-bad,'@NNEW':n['HOLDS, NEW NUMBERS'],'@NNOT':n['NOT RETESTED'],'@STATUS':st,'@QNF':'78.0% to 87.3%, +9.3 points',
'@FRESH_RESULT':'7. **Extra training can look like an effect of pruning.** With the project\'s procedure 11 of 32 NF gaps narrowed after pruning a network. With every level started fresh it is 3, and against a network retrained equally long without pruning it is 0. **(certain)** for the counts, **(likely)** for the reason',
'@FRESH_FAULT':'Not changed in the main numbers, because the paper used it. A second run with fresh levels is reported beside them'}
for k in sorted(sub,key=len,reverse=True):H=H.replace(k,str(sub[k]))
H=H.replace('could not be retested (@NNOT).'.replace('@NNOT',str(n['NOT RETESTED'])),'could not be retested ('+str(n['NOT RETESTED'])+'). Most entries are sentences from the paper. S6 and A12 are assumptions behind it, E3 is something it leaves out, and E12 stands only in the project notes.');H=H.replace('do not match your own recorded files. The','do not match your own files or code. The')
# ---- results
R=open(P+'RESULTS_v2.md').read()
sec="""**Does it matter that each level continues from the one before?** Your code prunes the same network again and again, so the 0.8 network has had 60 extra training epochs and the uncompressed one none. The paper does not say this. I ran every level again from the uncompressed network, plus one network with the extra training and no pruning (120 jobs, `duration` removed, rules written beforehand).

| F1 on own network, average of 20 splits | Uncompressed | Extra training only | 0.8, paper's way | 0.8, fresh start |
|---|---|---|---|---|
@ROWS

- **The advice does not change.** Pruning a network still saves 0 bytes. The small network still loses F1 on NF-ToN-IoT at 0.6 and 0.8 both ways. **(certain)**
- **The paper's way flatters the 0.8 level a little.** A fresh start scores lower in all six cases, and three small losses of the large network become established (up to 0.024). The difference between the two ways is not established for any single score. **(certain)**
- **The narrowed NF gaps do not hold up.** 11 of 32 narrowed the paper's way, 3 of 32 with a fresh start. Compared with the network that only had extra training, 0 of all 64 gap changes is established. **(certain)** This last comparison was added after the run, and it shows missing evidence, not proof of no effect. Evasion does change there: on Bot-IoT the large network pruned at 0.8 is harder to evade on both unseen networks than the one with extra training only.
- **On Bot-IoT the narrowing comes from int8.** Pruning alone narrows 0 of 16 there (1 of 16 with a fresh start). Pruning then int8 narrows 15 of 16 both ways, and int8 on the network with extra training only narrows 3 of 4. **(likely)**
- **"Pruned at 0.8 is harder to evade" on NF-BoT-IoT does not hold either.** All four of those results disappear with a fresh start. **(certain)**

![Pruning](figures/New_pruning_fresh_start_own_network.png)
"""
rows=[]
for s in('Bot-IoT','NF-BoT-IoT','NF-ToN-IoT'):
    for a,nm in(('128,64,32','large'),('32,16','small')):
        g=lambda t,l:[r for r in F if (r['source'],r['network'],r['method'],r['level'],r['measure'],r['kind'])==(s,a,t,l,'macro-F1','own')][0]
        z=g('retrain_only','0');p=g('prune','0.8');assert float(p['fresh'])<float(p['chained']);rows.append(f"| {s}, {nm} | {float(p['uncompressed']):.3f} | {float(z['fresh']):.3f} | {float(p['chained']):.3f}{'*' if p['chained_established']=='True' else ''} | {float(p['fresh']):.3f}{'*' if p['fresh_established']=='True' else ''} |")
sec=sec.replace('@ROWS','\n'.join(rows)+'\n\n\\* established drop against the uncompressed network.')
sub={'@AUCO1':'0.678','@AUCO2':'0.679','@VERDICTS':open(P+'verdict_table.md').read().strip(),'@FRESH_SECTION':sec.strip(),
'@FRESH_SHORT':"4. **Pruning a network still saves nothing, and most of its gap effects do not survive a fairer test.** Your code prunes the same network again and again. With every level started fresh, 8 of the 11 narrowed NF gaps disappear. The advice stays the same: do not prune networks. **(certain)**",
'@FRESH_CHECK':'- 120 of 120 pruning jobs with a fresh start finished. Their uncompressed scores are identical to the main run on all 280 values.'}
for k in sorted(sub,key=len,reverse=True):assert k in R,k;R=R.replace(k,sub[k])
a='The uncompressed networks score about 0.51 or 0.74 depending on the split, and int8 always gives about 0.74.';assert a in R
R=R.replace(a,'The uncompressed networks score about 0.51 on most splits and 0.74 on the rest (3 of 20 for the large network, 2 for the small one). After int8 it is about 0.74 on 19 and 20 splits.')
for nm,t in(('CLAIMS_RECORD.md',H),('RESULTS.md',R)):
    assert '@' not in t,re.findall('@\\w+',t);open(O+nm,'w').write(t);print(nm,len(t.split()))
# ---- tables, figures, code, raw
for d in('tables','figures','code','raw'):shutil.rmtree(O+d,ignore_errors=True);os.makedirs(O+d)
for f in sorted(os.listdir(P+'res2')):shutil.copy2(P+'res2/'+f,O+'tables/')
for f in sorted(os.listdir(P+'fig2')):shutil.copy2(P+'fig2/'+f,O+'figures/')
t=json.load(open(P+'tree_splits.json'));w=csv.DictWriter(open(O+'tables/tree_attacker_controlled_tests.csv','w',newline=''),list(t[0]));w.writeheader();w.writerows(t)
for f in'patch.py patch_int8.py test_fixes.py test_int8_recipe.py split_job.py prune_fresh.py analyse.py extra.py verdicts.py verdict_table.py final_numbers.py int8_compare.py int8_sensitivity.py sens_table.py fresh_compare.py weights_effect.py share_check.py tree_splits.py union_ratio.py independent_check.py identity_check.py check_paper_statements.py figs20.py figs_new.py build.sh prep_final.sh build_v2.py'.split():shutil.copy2(P+f,O+'code/')
shutil.copy2(P+'claims_final.py',O+'code/claims.py')
shutil.copy2('/mnt/project-files/corrected-study/PLAN.md',O);[shutil.copy2('/mnt/project-files/corrected-study/'+f,O) for f in('PLAN_ADDENDUM_INT8.md','PLAN_ADDENDUM_PRUNING.md')]
x=['--exclude=__pycache__','--exclude=models','--exclude=*.parquet','--exclude=results_*','--exclude=*.log','--exclude=*.csv','--exclude=*.npz']
d=subprocess.run(['diff','-ru',*x,'/tmp/r2/clean/DOCUMENTATION','/tmp/ed/removed/DOCUMENTATION'],capture_output=True,text=True).stdout
d='\n'.join(l for l in d.split('\n') if not l.startswith(('Only in','Binary files')));open(O+'code/corrections.patch','w').write(d);print('patch lines',d.count('\n'),re.findall(r'^\+\+\+ .*?DOCUMENTATION/(.*?)"?\t',d,re.M))
for nm,src in(('int8_new_recipe_raw_results','out2'),('pruning_fresh_start_raw_results','out_fresh')):subprocess.run(['tar','czf',O+f'raw/{nm}.tar.gz','-C',P,src],check=True)
[shutil.copy2(P+f,O+'raw/') for f in sorted(os.listdir(P)) if f.startswith('sens_') and f.endswith('.json')]
shutil.copy2(P+'paper_statements.txt',O+'raw/');shutil.copy2(P+'fresh_table.txt',O+'raw/pruning_fresh_start_table.txt')
