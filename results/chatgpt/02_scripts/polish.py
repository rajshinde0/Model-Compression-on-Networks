from pathlib import Path
import json,csv,re,collections
root=Path(__file__).resolve().parent
D=json.loads((root/'heads.json').read_text())
p=root/'02_results.md'
s=p.read_text(encoding='utf8')
def update(a,b):
    global s
    assert a in s,a
    s=s.replace(a,b)
update('LEAD','''**None of the four published clean results clears the conservative floor under both duration treatments.** REMOVED retains the 40% tree on NF-BoT-IoT → NF-ToN-IoT. REPAIRED retains the 80% tree on NF-ToN-IoT → NF-CIC2018. The number of positive crossings falls from four to one in each rerun. There is no common surviving case.

The security reversal is also sensitive. Under the paper’s target selection, the relative disadvantage at home changes from **7/7** to **4/6** and **6/7**. The large MLP remains the most evadable family on average. Its rate and the fraction of declining curves depend on how the data and seeds are combined. New neural results use three model seeds, so a null result gives little assurance of equivalence.''')
update('CLEAN','''The loss of three positives in each version is not a consequence of dropping a direction. Both original NF transfers clear Gate 2 each time. On NF-BoT-IoT → NF-ToN-IoT, 60% pruning still widens the gap in both reruns, but by less than the floor. At 80%, that gap narrows in both reruns. On NF-ToN-IoT → NF-CIC2018, the 80% sign reverses only after removal. Repeating the tree screen with unrounded predictions yields the same qualifying cases.''')
update('Gate 2 uses the seven','''The additional REPAIRED pass is fragile. On UNSW-NB15 → NF-ToN-IoT the large MLP averages F1 0.497733 against baseline 0.3903 and ROC-AUC 0.559233. Only seed 2 exceeds the 0.55 AUC cutoff individually. Counting the mean follows the gate, but this is weak evidence of a new transfer.

Gate 2 uses the seven''')
update('SECURITY','''**The unanimous wording fails both tests.** Under REMOVED, the NF-ToN-IoT → NF-CIC2018 80% tree improves robustness on both sides, more at home. Both metrics therefore point against the published relative pattern. Under REPAIRED the contrary evasion contrast is just +0.000038 at NF-BoT-IoT → NF-ToN-IoT 40%. It passes because its floor is tiny. Giving all crossings equal weight hides this difference in magnitude. The original seven also include two measurements of improvement on both networks. A sign comparison alone cannot show absolute damage.

All qualifying primary contrasts in these runs are trees. The next table shows changes in fractions. Positive evadability means worse, while positive unreachability means better. The old-key column indicates inclusion in the original aggregator’s retained comparisons.''')
update('The headline pools','''The large MLP ranks highest in all three versions. The fall in LR’s REMOVED rate deserves caution. Its same-network NF-BoT-IoT evadability changes from 96.009% to zero. On the corresponding external target its fixed-threshold F1 is 0.419046, baseline 0.390253 and AUC 0.469649, which fails Rule 6. A low conditional rate can coexist with poor clean ranking.

The headline pools''')
update('The matched row equalizes seed counts.', '''The matched row equalizes seed counts. In particular REMOVED changes from 28.132% to 43.561% when matched, versus 42.992% in the matched original. The apparent aggregate drop under removal cannot be attributed solely to duration.''')
update('## Independent check','''## Fate of the exact seven originally selected contrasts

These rows follow the same seven keys regardless of which new cells qualify. Values are signed gaps. Of the original seven, six clear the floor after removal and five do after subtraction. Evasion and margin contrasts on the same tree are related. A star denotes a positive floor cleared in absolute value. New crossings elsewhere cannot rescue a lost one here.

ORIGINAL_KEYS

## Independent check''')
def key(x):return tuple(x[:6])
def fmtgap(x):
    return ('+' if x>=0 else '')+format(x,'.8g')
def head(row):return '| '+' | '.join(row)+' |'
def seckey(row):return (row[0],row[1],row[2],row[3],row[4],row[5])
csvrows=list(csv.DictReader((root/'02_all_cells.csv').open(encoding='utf-8-sig')))
L=[head(['Contrast','Published','REMOVED','REPAIRED']),'|---|---:|---:|---:|']
for x in sorted(D['published']['security']):
    if not x[-1]:continue
    metric,src,tgt,h,m,l=x[:6]
    r,=[r for r in csvrows if (r['section'],r['source'],r['target_or_pool'],r['technique'],r['level'],r['direction'])==(metric+' gap',src,tgt,m,str(l),'all')]
    L.append(head([f'{metric} • {src} → {tgt} • {l}']+[fmtgap(float(r['gap_'+v]))+(' ★' if r['above_'+v]=='True' else '') for v in D]))
update('ORIGINAL_KEYS','\n'.join(L))
update('## Scope and file guide','''## Scope and file guide

Each rerun includes 174 model/seed artifacts scored for clean accuracy on each of two sides across the NF transfers, and the same 174 in the joint and single-axis security runs. The paper’s security subset covers 96 of those artifacts per version, with the stronger-search diagnostic kept separate. The other 78 extend coverage to lighter pruning levels. The original Bot-IoT records contribute 590 complete curves. Each NF rerun contributes 288 under the paper’s subset. Margin and evasion counts are related observations, not independent replications.

[Control rows](02_scripts/control.csv) include both recalibrated and original secondary scores. The control used the same depth-8 balanced tree and logistic settings. For speed, I applied scikit-learn’s pruning operation to copies of the unpruned fit at the positive alphas on its cost-complexity path, choosing the nearest requested reduction. The original-data control and the independent direct refit check this optimization. Source thresholds used the same rounded candidate grid and a sorted-count implementation. The rerun comparison changes both the data and the calibration fallback for calibrated tree and LR curves. Fixed-0.5 curves avoid this additional change.
''')
update('The project’s training','The project’s training')
update('The starting freeze','[Rerun scripts and instructions](02_scripts/README.md) describe how to regenerate the measurements. Audit inputs came from the copied Phase 1 matrix, Phase 3 records, Security margin seed summaries and evasion records. All tables use the settings below.\n\nThe starting freeze')
update('The comparison directory','\nThe comparison directory')
update('On the original frozen data','\nOn the original frozen data')
update('The paper reports four','\nThe paper reports four')
update('The paper counts 116','\nThe paper counts 116')
update('[02_all_cells.csv]', '\n[02_all_cells.csv]')
s=re.sub(r'^(##? .+)$',r'\1\n',s,flags=re.M)
s=re.sub(r'\n{3,}','\n\n',s)
assert len(D['published']['security'])==9
assert all(not r['planned_REMOVED']=='True' or r['value_REMOVED']!='not run' for r in csvrows if r['section']=='evade')
p.write_text(s,encoding='utf8')

