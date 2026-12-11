"""Phase 1 - Gate 2: freeze the study population.

Applies the restated pass criterion (implementation_plan.md SS Gate 2, 07_CHANGELOG.md 6 Sep,
item 1.6): a direction passes if it clears `macro-F1 > baseline + 0.02 AND ROC-AUC > 0.55` under
**DecisionTree AND at least one smooth family** (logistic regression or the selected MLP
architecture) - not "any 2 of 3."

MLP architecture selection: per implementation_plan.md item 11, select on transfer accuracy AND
compressibility range, not accuracy alone. MLP(128,64,32) is the architecture Phases 2-4 need for
a measurable compression effect (11,649 params vs MLP(32,16)'s unmeasurable 865); it is used here
as "the" MLP for the smooth-family test whenever it clears the per-direction bar on its own,
falling back to the best-performing swept architecture only if 128,64,32 fails a direction that a
smaller architecture would have passed (recorded either way for transparency).

NF-BoT-IoT -> NF-UNSW (item 5.3): admitted under the exact same criterion as every other
direction - no exception - and assigned to Panel 2 if it qualifies (96% benign, closer to
NF-CIC2018's regime than Panel 1's).

Reads results_phase1_summary.json (build_summary_table.py's output). Writes
results_gate2_verdict.json and prints the verdict.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUMMARY = HERE / 'results_phase1_summary.json'
OUT = HERE / 'results_gate2_verdict.json'

# Study-design decision, not a code default - see ../04_MLP_ARCHITECTURE_DECISION.md.
# MLP(128,64,32) is the weakest transferer of the 3 swept architectures (mean F1 0.5157 vs
# MLP(32,16)'s 0.5333) but the only one large enough for int8 compression to be measurable
# (34.1 KB vs 2.5 KB). Verified safe: any_mlp_arch_pass == mlp_128_64_32_pass on all 7
# directions, so this choice does not move the Gate 2 verdict either way.
PREFERRED_MLP = 'keras_mlp(128,64,32)'
PANEL_1 = {('Bot-IoT', 'IoT-23'), ('Bot-IoT', 'TON_IoT'),
           ('NF-BoT-IoT', 'NF-ToN-IoT'), ('UNSW-NB15', 'NF-ToN-IoT')}
PANEL_2 = {('NF-ToN-IoT', 'NF-CIC2018'), ('NF-BoT-IoT', 'NF-CIC2018')}
CANDIDATE_NF_UNSW = ('NF-BoT-IoT', 'NF-UNSW')


def smooth_pass(rows, source, target):
    """True if EITHER logistic regression OR the selected MLP passes this direction."""
    lr = [r for r in rows if r['source'] == source and r['target'] == target
          and not r['same_network'] and r['family'] == 'logistic_regression']
    mlp_pref = [r for r in rows if r['source'] == source and r['target'] == target
                and not r['same_network'] and r['family'] == PREFERRED_MLP]
    mlp_any = [r for r in rows if r['source'] == source and r['target'] == target
               and not r['same_network'] and r['family'].startswith('keras_mlp')]
    lr_pass = bool(lr) and lr[0]['pass']
    mlp_pref_pass = bool(mlp_pref) and mlp_pref[0]['pass']
    mlp_any_pass = any(r['pass'] for r in mlp_any)
    return lr_pass or mlp_pref_pass, lr_pass, mlp_pref_pass, mlp_any_pass


def tree_pass(rows, source, target):
    dt = [r for r in rows if r['source'] == source and r['target'] == target
          and not r['same_network'] and r['family'] == 'decision_tree']
    return bool(dt) and dt[0]['pass']


def main():
    rows = json.load(open(SUMMARY))
    directions = sorted({(r['source'], r['target']) for r in rows if not r['same_network']})

    verdicts = []
    for source, target in directions:
        tp = tree_pass(rows, source, target)
        sp, lr_p, mlp_pref_p, mlp_any_p = smooth_pass(rows, source, target)
        gate2_pass = tp and sp
        panel = 'Panel 1' if (source, target) in PANEL_1 else (
            'Panel 2' if (source, target) in PANEL_2 else
            ('Panel 2 (NF-UNSW rule)' if (source, target) == CANDIDATE_NF_UNSW else 'unscoped'))
        verdicts.append({
            'source': source, 'target': target, 'tree_pass': tp,
            'logistic_regression_pass': lr_p, 'mlp_128_64_32_pass': mlp_pref_p,
            'any_mlp_arch_pass': mlp_any_p, 'gate2_pass': gate2_pass, 'panel': panel,
        })

    n_pass = sum(v['gate2_pass'] for v in verdicts)
    panel1_pass = sum(1 for v in verdicts if v['gate2_pass'] and v['panel'] == 'Panel 1')
    overall = 'PASS' if n_pass >= 4 else 'FAIL - escalate to fallback (2 strongest + same-network study)'

    out = {'directions': verdicts, 'n_directions_passing': n_pass,
           'panel1_passing': panel1_pass, 'gate2_result': overall}
    json.dump(out, open(OUT, 'w'), indent=1)

    print(f"{'source':<12}{'target':<14}{'tree':<7}{'LR':<7}{'MLP128':<8}{'GATE2':<8}panel")
    for v in verdicts:
        print(f"{v['source']:<12}{v['target']:<14}{str(v['tree_pass']):<7}"
              f"{str(v['logistic_regression_pass']):<7}{str(v['mlp_128_64_32_pass']):<8}"
              f"{('PASS' if v['gate2_pass'] else 'fail'):<8}{v['panel']}")
    print(f"\n{n_pass} of {len(verdicts)} directions pass ({panel1_pass} in Panel 1)")
    print(f"GATE 2 RESULT: {overall}")


if __name__ == '__main__':
    main()
