"""Verdict table for the report, from final_numbers.json and the paper's recorded verdicts."""
import json
O=json.load(open('/tmp/ed/res2/final_numbers.json'));P={(r['family'],r['architecture'],r['technique'],r['level']):r['verdict'] for r in json.load(open('/tmp/r2/clean/DOCUMENTATION/Phase 5/scripts/results_tradeoff.json'))['rows']}
nice=lambda v:v.capitalize().replace('Trade-off','Trade-off');K=lambda r:(r['family'],r['architecture'],r['technique'],r['level'])
A={m:{K(r):r for r in O[m]['verdicts']} for m in O};N={'128,64,32':'Large network','32,16':'Small network'}
def name(k):
    if k[0]=='decision_tree':return f'Tree, pruned {k[3]}'
    if k[0]=='logistic_regression':return 'Logistic regression, int8 weights'
    t={'prune':f'pruned {k[3]}','prune_then_int8':f'pruned {k[3]}, then int8','ptq_int8':'int8 after training','ptq_int8_io':'int8 with int8 input and output','qat_int8':'QAT int8'}[k[2]];return N[k[1]]+', '+t
def cell(r):a,b=nice(r['verdict']),nice(r['verdict_own'] if 'verdict_own' in r else r['own']);return a if a==b else f'{a}, **{b}** with own accuracy'
rows=[]
for k in A['removed']:rows.append((name(k),nice(P[k]),cell(A['removed'][k]),cell(A['repaired'][k]),f"{A['removed'][k]['bytes']:,}"))
print('| Model and method | Paper | Main result | Side check | Bytes saved (main) |\n|---|---|---|---|---|');[print('| '+' | '.join(r)+' |') for r in rows]
