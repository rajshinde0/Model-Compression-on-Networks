"""Verify every figure typed into Phase 5's prose documents against its source JSON.

01_PAPER_SKELETON.md and 02_LIMITATIONS.md are the first Phase 5 artifacts that are PROSE rather
than generated tables, so the project's "every figure is generated, never typed" rule cannot apply
to them directly. This is the substitute: each asserted figure is recomputed from the owning
results_*.json and the formatted string must appear verbatim in the document.

Errors #5 and #12 were both hand-typed figures in prose. This script is the check that exists
because of them.

Whitespace is collapsed before matching: the prose is hard-wrapped at 100 columns, so a figure that
happens to straddle a line break would otherwise read as a mismatch.

Figures owned by a changelog rather than a results_*.json are listed as NOT auto-verified with
their source named, instead of being silently skipped.

Run:  python verify_phase5_docs.py
"""
import io
import json
import math
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.abspath(os.path.join(HERE, '..', '..'))   # DOCUMENTATION/


def load(rel):
    with io.open(os.path.join(DOCS, rel), encoding='utf-8') as f:
        return json.load(f)


def doc(rel):
    with io.open(os.path.join(DOCS, rel), encoding='utf-8') as f:
        return f.read()


P3 = load('Phase 3/scripts/results_phase3_summary.json')
P4A = load('Phase 4/scripts/results_pi_cost_table.json')
P4B = load('Phase 4/scripts/results_pi_cost_table_pass2.json')
MG = load('Security/scripts/results_margin_summary.json')
EV = load('Security/scripts/results_evasion_summary.json')
TR = load('Phase 5/scripts/results_tradeoff.json')

SKEL = doc('Phase 5/01_PAPER_SKELETON.md')
LIMS = doc('Phase 5/02_LIMITATIONS.md')
BOTH = re.sub(r'\s+', ' ', SKEL + ' ' + LIMS)

CHECKS = []
UNVERIFIED = []


def chk(label, needle):
    """Assert a computed string appears in the prose."""
    flat = re.sub(r'\s+', ' ', str(needle))
    CHECKS.append((label, flat, flat in BOTH))


def note(label, why):
    UNVERIFIED.append((label, why))


# ---------------------------------------------------------------- Phase 3
d, dc = P3['decomposition'], P3['decomposition_conservative']
assert P3['n_cells'] == 116 and P3['n_paired_rows'] == 964
assert d['n_cells'] - d['n_detectable'] == 70
assert (d['n_detectable'], d['n_narrowed_gap'], d['n_widened_gap']) == (46, 41, 5)
assert (dc['n_detectable'], dc['n_widened_gap']) == (27, 4)

chk('p3 cells/rows', '**{} cells, {} paired rows**'.format(P3['n_cells'], P3['n_paired_rows']))
chk('p3 null count', '{} of {} cells are NULL'.format(
    d['n_cells'] - d['n_detectable'], d['n_cells']))
chk('p3 detectable', 'Of {} detectable cells, {} "narrowed the gap"'.format(
    d['n_detectable'], d['n_narrowed_gap']))
chk('p3 conservative shift', 'detectable **{} -> {}**, widened **{} -> {}**'.replace('->', '→')
    .format(d['n_detectable'], dc['n_detectable'], d['n_widened_gap'], dc['n_widened_gap']))

w = d['why_narrowed']
chk('p3 why-narrowed', '**{}** narrowed because the same-network side'.format(
    w['same_network_degraded_cross_held']))
assert w['same_network_degraded_cross_held'] == 21, w
assert w['both_degraded_same_more'] == 2, w
assert w['cross_improved_same_held'] == 18, w

roc = d['of_cross_improved_what_did_ROC_do']
assert sorted(roc.values()) == [6, 6, 6], roc
chk('p3 roc split', '**{} calibration / {} genuine / {} ROC-worsened-while-F1-rose**'.format(
    roc['roc_flat_calibration_artifact'],
    roc['roc_improved_genuine_ranking_gain'],
    roc['roc_WORSENED_while_f1_rose']))

# the four surviving cells, each with its d_gap exactly as typed
surv = [c for c in d['widened_cells'] if c.get('detectable_conservative')]
assert len(surv) == 4
assert all(c['family'] == 'decision_tree' and c['technique'] == 'ccp' for c in surv), \
    'the surviving cells should all be DecisionTree ccp_alpha'
for c in surv:
    chk('p3 surviving d_gap {} {}'.format(c['direction'], c['level']),
        '{:+.4f}'.format(c['mean_d_gap']))

# the largest effect is the one that FAILED the conservative floor
biggest = max(d['widened_cells'], key=lambda c: c['mean_d_gap'])
assert not biggest.get('detectable_conservative'), 'largest effect unexpectedly survived'
chk('p3 largest-failed cell', '`d_gap +{:.4f}` on MLP({}) `{}` {}'.format(
    biggest['mean_d_gap'], biggest['architecture'], biggest['technique'], biggest['level']))
chk('p3 largest-failed ratio', 'clears its primary floor by {:.2f}×'.format(
    abs(biggest['mean_d_gap']) / biggest['mde_cell']))

# chi-square sd inflation factors, recomputed rather than trusted
try:
    from scipy.stats import chi2
    for n_seeds in (3, 10):
        f = math.sqrt((n_seeds - 1) / chi2.ppf(0.025, n_seeds - 1))
        chk('chi2 sd inflation n={}'.format(n_seeds), '**{:.2f}×**'.format(f))
except ImportError:
    note('chi2 inflation factors (6.28x / 1.83x)', 'scipy unavailable in this environment')

# ---------------------------------------------------------------- Phase 4
runs = P4A['n_accepted'] + P4B['n_accepted_forward'] + P4B['n_accepted_reversed']
arts = P4A['n_accepted'] + P4B['n_accepted_forward']
assert (runs, arts) == (342, 279), (runs, arts)
assert P4A['n_rejected'] == 0
chk('p4 artifact/run counts',
    '**{} distinct artifacts measured across {} runs**'.format(arts, runs))
chk('p4 arm split', '({} MLP + {} sklearn'.format(P4A['n_accepted'], P4B['n_accepted_forward']))

pit = P4A['prune_identity_test']
assert all(p['size_identical'] and p['latency_within_noise'] for p in pit)
chk('p4 prune cells', '**{} of {}** cells: identical size'.format(len(pit), len(pit)))
lo = min(p['rel_diff_per_flow'] for p in pit) * 100
hi = max(p['rel_diff_per_flow'] for p in pit) * 100
chk('p4 prune latency band',
    'latency within **{:.2f}–{:.2f}%**'.format(lo, hi))


def cell(arch, tech, level=None):
    for c in P4A['cells']:
        if (c['architecture'], c['technique'], c['level']) == (arch, tech, level):
            return c
    raise KeyError((arch, tech, level))


for arch, tag in (('128,64,32', '**{:.3f}×** per-flow'), ('32,16', '**{:.3f}×**')):
    base = cell(arch, 'fp32_tflite')
    q8 = cell(arch, 'ptq_int8')
    chk('p4 int8 latency {}'.format(arch), tag.format(q8['per_flow_us'] / base['per_flow_us']))

rss = [c['peak_rss_kb'] for c in P4A['cells']]
chk('p4 memory band', 'all {} cells in {:,.0f}–{:,.0f} kB'.format(
    len(P4A['cells']), min(rss), max(rss)))

cf = P4B['cross_family']
fast = min(cf, key=lambda r: r['per_flow_us'])
slow = max(cf, key=lambda r: r['per_flow_us'])
smallest = min(cf, key=lambda r: r['file_bytes'])
assert 'logistic' in smallest['family'].lower() and smallest is slow, \
    'the smallest artifact should also be the slowest -- the inversion the prose claims'
chk('p4 runtime spread', '{:.1f} µs to {:,.1f} µs'.format(
    fast['per_flow_us'], slow['per_flow_us']))
chk('p4 runtime ratio', 'runtime matters {:.0f}× more than the model'.format(
    slow['per_flow_us'] / fast['per_flow_us']))
chk('p4 smallest artifact', '({:,.0f} B)'.format(smallest['file_bytes']))

note('p4 batching inversion (33x slower per flow, 2.6x faster at 1024)',
     'the DT-vs-MLP pairing is stated in Phase 4 07_CHANGELOG.md; cross_family carries '
     'throughput_1024 per row but not the paired ratio used in prose')
note('p4 int8-I/O overhead (4.9x, 7.1x, 4.0x the inference, 0.68 us)',
     'owned by results_probe_int8io_overhead.json; the 4.9x/7.1x pair IS cross-checked below '
     'against results_tradeoff.json')
note('p4 residual memory confound (594 kB more RSS, 0.6 kB smaller on disk)',
     'stated in Phase 4 07_CHANGELOG.md; not a field in the cost table')

# ---------------------------------------------------------------- Security
assert MG['evasion_budget_grid']['grid'] == EV['budget_grid'], \
    'FROZEN GRID DRIFTED between the margin and evasion steps'
chk('mg/ev record counts', '{:,} and {:,} records'.format(MG['n_records'], EV['n_records']))
chk('mg/ev variant count', '{} variants each'.format(MG['n_variants_complete']))
chk('frozen grid', str(MG['evasion_budget_grid']['grid']))

assert abs(EV['frac_curves_non_monotonic'] - 0.399) < 0.001
chk('ev non-monotonic share',
    '**{:.1f}%** of curves'.format(EV['frac_curves_non_monotonic'] * 100))

gains = [r['search'] - r['nofeedback'] for r in EV['stronger_attacker']]
chk('ev adaptive attacker gain', '**+{:.3f} mean, +{:.3f} max**'.format(
    sum(gains) / len(gains), max(gains)))

note('mg unreachable 99.6% -> 0.0%, 66x its floor',
     'the headline cell pair is named in Security 07_CHANGELOG.md; per-cell reachability is in '
     'MG["reach_gap_cells"] and MG["cells"]')
note('ev evadable 0.4% -> 100.0%, ~2000x its floor', 'same: owned by the Security changelog')
note('ev fp32 evadable by family (LR 28.4 / DT 47.8 / MLP 69.5%)',
     'per-family fp32 baselines, Security 07_CHANGELOG.md')
note('ev union understatement 1.53x and 14x; grid disagreement 0.60',
     'EV["consistency_check"] carries mean_union and the per-grid counts; the ratios as typed '
     'are stated in the Security changelog')
note('mg unreachable before compression (MLP 28.3 / DT 52.8 / LR 71.5%)',
     'quoted from CLAUDE.md; owned by Security 07_CHANGELOG.md')
note('DT artifact structure (67 nodes, 33 split, 24 attacker-controlled)',
     'from direct artifact inspection, recorded in Security 07_CHANGELOG.md')

# ---------------------------------------------------------------- Phase 5 trade-off
vc = Counter(r['verdict'] for r in TR['rows'])
chk('tr counts', '**{} candidate variants, {} with all three axes**'.format(
    TR['n_rows'], TR['n_rows_all_three_axes']))
chk('tr verdict tally', '**{} NOT WORTH IT · {} UNRESOLVED · {} TRADE-OFF · '
                        '{} FREE**'.format(vc['NOT WORTH IT'], vc['UNRESOLVED'],
                                           vc['TRADE-OFF'], vc['FREE']))

prune = [r for r in TR['rows'] if r['technique'] == 'prune']
pb = [r for r in prune if r['verdict'] == 'NOT WORTH IT']
assert len(pb) == len(prune) == 8
chk('tr prune verdict', '{}/{} pruning NOT WORTH IT'.format(len(pb), len(prune)))

int8 = [r for r in TR['rows'] if r['technique'] == 'ptq_int8']
free = [r for r in int8 if r['verdict'] == 'FREE']
chk('tr int8 free', '{}/{} `ptq_int8` FREE'.format(len(free), len(int8)))
big = next(r for r in int8 if r['architecture'] == '128,64,32')
chk('tr int8 gain', '+{:,.0f} B, {:.0f}% faster'.format(
    big['cost']['bytes_saved'], (1 - big['cost']['per_flow_vs_fp32']) * 100))

lr = next(r for r in TR['rows'] if r['family'] == 'logistic_regression')
assert lr['cost']['bytes_saved'] < 0, 'LR int8 should be LARGER, not smaller'
chk('tr lr bigger', '**{:,.0f} B larger**'.format(abs(lr['cost']['bytes_saved'])))

ccp3 = [r for r in TR['rows'] if r['technique'] == 'ccp' and r['axes_measured'] == 3]
ct = [r for r in ccp3 if r['verdict'] == 'TRADE-OFF']
chk('tr ccp trade-off', '{}/{} fully-measured `ccp` TRADE-OFF'.format(len(ct), len(ccp3)))

for r in [r for r in TR['rows'] if r['technique'] == 'ptq_int8_io']:
    chk('tr int8io slowdown {}'.format(r['architecture']),
        '{:.1f}×'.format(r['cost']['per_flow_vs_fp32']))

# ---------------------------------------------------------------- report
ok = [c for c in CHECKS if c[2]]
bad = [c for c in CHECKS if not c[2]]
print('=' * 86)
print('PHASE 5 PROSE VERIFICATION  --  {}/{} figures matched their source JSON'.format(
    len(ok), len(CHECKS)))
print('=' * 86)
for label, needle, good in CHECKS:
    print('  {}  {:<46} {}'.format('OK  ' if good else 'FAIL', label, needle[:72]))
if UNVERIFIED:
    print()
    print('{} figures NOT auto-verified -- source named, confirm by hand:'.format(len(UNVERIFIED)))
    for label, why in UNVERIFIED:
        print('      {}'.format(label))
        print('      source: {}'.format(why))
print()
if bad:
    print('FAILED: {} figure(s) in the prose do not match source.'.format(len(bad)))
    sys.exit(1)
print('PASS -- every auto-verifiable figure in 01_PAPER_SKELETON.md and 02_LIMITATIONS.md')
print('       matches the results_*.json that owns it.')
