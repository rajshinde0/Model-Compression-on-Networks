"""Recounts the paper's statements that depend only on the recorded files. Nothing is retrained and nothing is written there."""
import json,glob,statistics as st
from collections import Counter
import pandas as pd
P='/tmp/r2/clean/DOCUMENTATION/';L=lambda f:json.load(open(P+f));REF={'fp32','fp32_tflite'};rec=lambda d:d if isinstance(d,list) else d.get('variants') or d.get('records') or d.get('rows') or next(v for v in d.values() if isinstance(v,list))
print('1. "783 compressed variants, each evaluated on" all three axes')
V={r['variant_id']:r for f in('','_mlp32') for r in rec(L(f'Phase 2/scripts/results_compression_accounting{f}.json'))};r3=L('Phase 3/scripts/results_phase3_records.json')['records'];ev=L('Security/scripts/results_evasion_records.json')['records']
print('   files',len(V),'| uncompressed',sum(r['technique'] in REF for r in V.values()),'| compressed',sum(r['technique'] not in REF for r in V.values()),'| scored for accuracy',len({r['variant_id'] for r in r3}),'| for evasion',len({r['variant_id'] for r in ev}))
C=L('Phase 3/scripts/results_phase3_summary.json')['cells'];null=[c for c in C if c['label'].startswith('NULL')]
print('2. "70 of 116 paired cells show no shift"\n   cells',len(C),'| compare an uncompressed model with itself',sum(c['technique'] in REF for c in C),'| null',len(null),'| null without those',sum(c['technique'] not in REF for c in null),'of',sum(c['technique'] not in REF for c in C))
lost=Counter(c['technique'] for c in C if c['n_seeds_pass_rule6']<c['n_seeds_pass_rule6_fp32']);print('3. "pruning degrades clean accuracy in 32 cells"\n   cells with fewer seeds passing the gate, by method',dict(lost),'total',sum(lost.values()))
A=L('Phase 4/scripts/results_pi_cost_table.json');B=L('Phase 4/scripts/results_pi_cost_table_pass2.json')
print('4. "int8 cuts size by about 4x" and "int8 input and output saves the most"')
for c in A['cells']:
    if c['technique'] in('fp32_tflite','ptq_int8','ptq_int8_io','qat_int8'):print('   MLP(%s) %-12s %6.0f bytes, %.2f times smaller, saves %.0f, per flow %.1f us, batched %.0f flows per s'%(c['architecture'],c['technique'],c['file_bytes'],1/c['size_vs_fp32'],c['size_saved_bytes'],c['per_flow_us'],c['throughput_1024']))
print('5. "Keep unpruned trees for batches, 2.6x faster than neural inference"');Q={(c['technique'],c['level']):c for c in B['cells'] if c['family']=='decision_tree'};N={(c['architecture'],c['technique']):c for c in A['cells'] if c['level'] is None}
for n in('128,64,32','32,16'):print('   against int8 MLP(%s): unpruned tree %.2fx, tree pruned at 0.8 %.2fx; single flow: tree %.1fx slower'%(n,Q['fp32',None]['throughput_1024_same']/N[n,'ptq_int8']['throughput_1024'],Q['ccp',.8]['throughput_1024_same']/N[n,'ptq_int8']['throughput_1024'],Q['fp32',None]['per_flow_same_us']/N[n,'ptq_int8']['per_flow_us']))
x=[c['peak_rss_kb'] for c in A['cells']];print('6. "Peak memory 42.8 to 43.7 MB" for every model\n   networks %.0f to %.0f kB (%d cells)'%(min(x),max(x),len(x)))
for f in('decision_tree','logistic_regression'):
    y=[r['peak_rss_kb'] for g in('','_reversed') for r in L(f'Phase 4/scripts/results_pi_benchmark_sklearn{g}.json')['records'] if r['family']==f];print('   ',f,min(y),'to',max(y),'kB,',len(y),'runs')
print('   892x =','%.0f'%(min(x)/(N['128,64,32','fp32_tflite']['file_bytes']/1024)),'(smallest process against the largest network file)')
print('7. runs: accepted',A['n_accepted'],'+',B['n_accepted_forward'],'+',B['n_accepted_reversed'],'rejected',A['n_rejected']);lr=next(c for c in B['cells'] if c['family']=='logistic_regression' and c['technique']=='fp32');print('8. "runtime dominates 102x": slowest over fastest per flow %.1f'%(lr['per_flow_same_us']/N['32,16','ptq_int8']['per_flow_us']))
print('9. "Exports reproduce Keras exactly"');K={(r['base_model_id'],r['target']):r for r in rec(L('Phase 1/scripts/results_phase1_matrix.json'))};X=[(K[r['parent_base_model_id'],r['target']],r) for r in r3 if r['technique']=='fp32_tflite' and r['kind']=='cross' and (r['parent_base_model_id'],r['target']) in K]
print('   pairs',len(X),'| macro-F1 differs',sum(a['macro_f1_at_0.5']!=b['macro_f1_at_0.5'] for a,b in X),'| ROC-AUC differs',sum(a['roc_auc']!=b['roc_auc'] for a,b in X),'largest %.3f'%max(abs(a['roc_auc']-b['roc_auc']) for a,b in X),'| gate result differs',sum(a['pass']!=b['pass_rule6'] for a,b in X))
M=L('Phase 0/scripts/results_matrix_v2.json');v=[r for r in M if r['verdict']!='n/a'];ok={(r['source'],r['target']) for r in v if r['verdict']!='neither'};print('10. screening: directions',len(v),'| pass with any model',len(ok),'| pass both ways',sum(p[::-1] in ok for p in ok)//2,'| datasets',sorted({r['source'] for r in M}))
F=P+'Phase 0/frozen/';d=pd.read_parquet(F+'target_IoT-23.parquet');e=pd.read_parquet(F+'target_NF-CIC2018.parquet');print('11. src_bytes zero in IoT-23: attacks %.1f%%, all flows %.1f%% | NF-CIC2018 benign %.1f%%'%(100*(d[d.y==1].src_bytes==0).mean(),100*(d.src_bytes==0).mean(),100*(e.y==0).mean()))
n=pos=0;lo,hi=1e9,0
for f in glob.glob(F+'*NF-*.parquet'):
    if '.bak' in f:continue
    a=pd.read_parquet(f).duration;n+=len(a);a=a[a>0];pos+=len(a);lo,hi=min(lo,a.min()),max(hi,a.max())
print('12. duration in the NF files: rows',n,'| above zero',pos,'| all of those between %.1f and %.1f seconds'%(lo,hi))
