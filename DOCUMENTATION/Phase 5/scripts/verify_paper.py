"""Recompute every figure typed into the paper from the results_*.json that owns it.

main.tex is prose, so "every figure is generated, never typed" cannot apply directly. This is the
substitute, and it is the same mechanism as verify_phase5_docs.py: each asserted number is
recomputed from source and the formatted string must appear in the .tex.

Two of this project's logged errors were hand-typed figures in prose. Do not add a number to the
paper without adding a check for it here.

LaTeX-specific handling:
  - whitespace is collapsed (the source is hard-wrapped)
  - LaTeX digit separators are normalised: 11{,}649 -> 11,649, and \\, thin spaces are removed
  - escaped percent signs \\% are unescaped before matching

Run:  python verify_paper.py
"""
import io
import json
import math
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.abspath(os.path.join(HERE, '..', '..'))
TEX = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'SUBMISSION',
                                   'paper', 'main.tex'))


def load(rel):
    with io.open(os.path.join(DOCS, rel), encoding='utf-8') as f:
        return json.load(f)


P3 = load('Phase 3/scripts/results_phase3_summary.json')
P4A = load('Phase 4/scripts/results_pi_cost_table.json')
P4B = load('Phase 4/scripts/results_pi_cost_table_pass2.json')
MG = load('Security/scripts/results_margin_summary.json')
EV = load('Security/scripts/results_evasion_summary.json')
TR = load('Phase 5/scripts/results_tradeoff.json')

if not os.path.isfile(TEX):
    print('FAIL: {} not found'.format(TEX))
    sys.exit(1)

RAW = io.open(TEX, encoding='utf-8').read()
# strip comments so a VERIFY note or a commented-out number cannot satisfy a check
BODY = re.sub(r'(?<!\\)%.*', '', RAW)
# normalise LaTeX number formatting before matching
TXT = BODY.replace('{,}', ',').replace('\\,', '').replace('\\%', '%').replace('\\$', '$')
TXT = re.sub(r'\s+', ' ', TXT)

CHECKS, UNVERIFIED = [], []


def chk(label, needle):
    flat = re.sub(r'\s+', ' ', str(needle))
    CHECKS.append((label, flat, flat in TXT))


def note(label, why):
    UNVERIFIED.append((label, why))


# ------------------------------------------------------------------ Phase 3
d, dc = P3['decomposition'], P3['decomposition_conservative']
w, roc = d['why_narrowed'], d['of_cross_improved_what_did_ROC_do']
assert P3['n_cells'] == 116 and P3['n_paired_rows'] == 964

chk('cells + paired rows', 'Across {} cells and {} paired rows'.format(
    P3['n_cells'], P3['n_paired_rows']))
chk('nulls', '{} of {} cells fall below their own noise floor'.format(
    d['n_cells'] - d['n_detectable'], d['n_cells']))
chk('detectable/narrowed', 'Of the {} detectable cells, \\textbf{{{} appear to have narrowed'
    .format(d['n_detectable'], d['n_narrowed_gap']))
chk('same degraded', 'In {}'.format(w['same_network_degraded_cross_held']))
chk('both degraded', 'in {} both degraded'.format(w['both_degraded_same_more']))
chk('cross rose', 'Only {} cells show cross-network'.format(w['cross_improved_same_held']))
chk('roc split', '{} are calibration artifacts, {} are genuine ranking gains'.format(
    roc['roc_flat_calibration_artifact'], roc['roc_improved_genuine_ranking_gain']))
chk('conservative shift', 'from {} to {} and widened cells from {} to {}'.format(
    d['n_detectable'], dc['n_detectable'], d['n_widened_gap'], dc['n_widened_gap']))

surv = sorted([c for c in d['widened_cells'] if c.get('detectable_conservative')],
              key=lambda c: c['level'])
assert len(surv) == 4 and all(c['technique'] == 'ccp' for c in surv)
tri = [c for c in surv if c['direction'] == 'NF-BoT-IoT->NF-ToN-IoT']
chk('three surviving cells', '${:+.4f}$, ${:+.4f}$, ${:+.4f}$'.format(
    *[c['mean_d_gap'] for c in sorted(tri, key=lambda c: c['level'])]))
solo = [c for c in surv if c['direction'] == 'NF-ToN-IoT->NF-CIC2018'][0]
chk('fourth surviving cell', '(${:+.4f}$)'.format(solo['mean_d_gap']))

biggest = max(d['widened_cells'], key=lambda c: c['mean_d_gap'])
assert not biggest['detectable_conservative']
chk('largest effect value', '\\Delta\\textrm{{gap}} = {:+.4f}$ on'.format(biggest['mean_d_gap']))
chk('largest effect arch+tech', 'MLP$({})$ \\texttt{{{}}} {}'.format(
    biggest['architecture'], biggest['technique'].replace('_', '\\_'), biggest['level']))
chk('largest effect ratio', 'only ${:.2f}\\times$'.format(
    abs(biggest['mean_d_gap']) / biggest['mde_cell']))

try:
    from scipy.stats import chi2
    for n in (3, 10):
        f = math.sqrt((n - 1) / chi2.ppf(0.025, n - 1))
        chk('chi2 inflation n={}'.format(n), '{:.2f}\\times$'.format(f))
except ImportError:
    note('chi2 factors 6.28/1.83', 'scipy unavailable')

# ------------------------------------------------------------------ Phase 4
runs = P4A['n_accepted'] + P4B['n_accepted_forward'] + P4B['n_accepted_reversed']
arts = P4A['n_accepted'] + P4B['n_accepted_forward']
assert (runs, arts) == (342, 279) and P4A['n_rejected'] == 0
chk('artifact/run counts', '{} distinct artifacts were measured across {} runs'.format(
    arts, runs))

pit = P4A['prune_identity_test']
assert all(p['size_identical'] and p['latency_within_noise'] for p in pit)
chk('prune cells', 'In {} of {} paired cells'.format(len(pit), len(pit)))
lo = min(p['rel_diff_per_flow'] for p in pit) * 100
hi = max(p['rel_diff_per_flow'] for p in pit) * 100
chk('prune latency band', '{:.2f}--{:.2f}%'.format(lo, hi))


def cell(arch, tech):
    return next(c for c in P4A['cells']
                if c['architecture'] == arch and c['technique'] == tech and c['level'] is None)


for arch in ('128,64,32', '32,16'):
    r = cell(arch, 'ptq_int8')['per_flow_us'] / cell(arch, 'fp32_tflite')['per_flow_us']
    chk('int8 latency {}'.format(arch), '{:.3f}\\times$'.format(r))

rss = [c['peak_rss_kb'] for c in P4A['cells']]
chk('memory band', 'All {} measured cells land between {:,.0f} and {:,.0f}'.format(
    len(P4A['cells']), min(rss), max(rss)))

cf = P4B['cross_family']
fast, slow = min(cf, key=lambda r: r['per_flow_us']), max(cf, key=lambda r: r['per_flow_us'])
smallest = min(cf, key=lambda r: r['file_bytes'])
assert smallest is slow, 'the smallest artifact should also be the slowest'
chk('runtime ratio', 'dominates the model by ${:.0f}\\times$'.format(
    slow['per_flow_us'] / fast['per_flow_us']))
chk('latency span', 'spans {:.1f}$\\mu$s to {:,.1f}$\\mu$s'.format(
    fast['per_flow_us'], slow['per_flow_us']))
chk('smallest artifact', '{:,.0f}B)'.format(smallest['file_bytes']))

note('batching inversion (33x / 2.6x)', 'Phase 4 07_CHANGELOG.md -- paired ratio not a field')
note('int8-I/O 4.9x / 7.1x / 4x', 'results_probe_int8io_overhead.json; the 4.9/7.1 pair is '
                                  'cross-checked against results_tradeoff.json below')
note('892x framework ratio', 'Phase 4 07_CHANGELOG.md')
note('594 kB / 0.6 kB residual confound', 'Phase 4 07_CHANGELOG.md')

# ------------------------------------------------------------------ Security
assert MG['evasion_budget_grid']['grid'] == EV['budget_grid'], 'FROZEN GRID DRIFTED'
chk('margin+evasion records', '{:,} and {:,} records'.format(MG['n_records'], EV['n_records']))
chk('variants swept', 'over {} variants each'.format(MG['n_variants_complete']))
g = MG['evasion_budget_grid']['grid']
chk('frozen grid', r'\varepsilon \in \{' + ', '.join(str(x) for x in g) + r'\}')
chk('non-monotonic', '\\textbf{{{:.1f}%}} of measured'.format(
    EV['frac_curves_non_monotonic'] * 100))

gains = [r['search'] - r['nofeedback'] for r in EV['stronger_attacker']]
chk('adaptive attacker', 'gains ${:+.3f}$ mean and ${:+.3f}$'.format(
    sum(gains) / len(gains), max(gains)))

note('99.6% -> 0.0% unreachable, 66x floor', 'Security 07_CHANGELOG.md')
note('0.4% -> 100.0% evadable', 'Security 07_CHANGELOG.md')
note('67 nodes / 33 splits / 24 attacker-controlled', 'artifact inspection, Security changelog')
note('fp32 evadable 28.4 / 47.8 / 69.5%', 'Security 07_CHANGELOG.md')
note('union understatement 1.53x / 14x; grid disagreement 0.60', 'Security 07_CHANGELOG.md')
note('9.3% -> 64.9% seen vs 0.4% -> 0.4% unseen', 'joined in build_dashboard.py from '
                                                  'results_evasion_summary.json cells')
note('372,736 pooled flows', 'Security 02_MARGIN_SPEC.md')

# ------------------------------------------------------------------ trade-off
vc = Counter(r['verdict'] for r in TR['rows'])
chk('candidate counts', 'yields {} candidate variants, {} of which'.format(
    TR['n_rows'], TR['n_rows_all_three_axes']))
chk('verdict tally', 'gives {} \\textsc{{not worth it}}, {} \\textsc{{unresolved}}, {} '
                     '\\textsc{{trade-off}} and {} \\textsc{{free}}'.format(
                         vc['NOT WORTH IT'], vc['UNRESOLVED'], vc['TRADE-OFF'], vc['FREE']))

prune = [r for r in TR['rows'] if r['technique'] == 'prune']
assert all(r['verdict'] == 'NOT WORTH IT' for r in prune)
chk('prune verdict', 'All {} pruning variants are \\textsc{{not worth'.format(len(prune)))

big = next(r for r in TR['rows']
           if r['technique'] == 'ptq_int8' and r['architecture'] == '128,64,32')
chk('int8 gain', '$+{:,.0f}$B saved and {:.0f}% faster'.format(
    big['cost']['bytes_saved'], (1 - big['cost']['per_flow_vs_fp32']) * 100))

ccp3 = [r for r in TR['rows'] if r['technique'] == 'ccp' and r['axes_measured'] == 3]
assert all(r['verdict'] == 'TRADE-OFF' for r in ccp3)
chk('ccp trade-off', 'All\n{} fully-measured'.replace('\n', ' ').format(len(ccp3)))

lr = next(r for r in TR['rows'] if r['family'] == 'logistic_regression')
assert lr['cost']['bytes_saved'] < 0
chk('lr bigger', 'int8 file is {:,.0f}B \\emph{{larger}}'.format(abs(lr['cost']['bytes_saved'])))

for r in [r for r in TR['rows'] if r['technique'] == 'ptq_int8_io']:
    chk('int8io {}'.format(r['architecture']), '{:.1f}\\times$'.format(
        r['cost']['per_flow_vs_fp32']))

# ------------------------------------------------------------------ structure
need = ['\\begin{abstract}', '\\section{Introduction}', '\\section{Related Work}',
        '\\section{Methodology}', '\\section{Results}', '\\section{Limitations}',
        '\\section{Conclusion and Future Work}', '\\begin{thebibliography}']
missing = [n for n in need if n not in BODY]
figs = re.findall(r'\\includegraphics\[[^\]]*\]\{([^}]+)\}', BODY)
badfig = [f for f in figs
          if not os.path.isfile(os.path.abspath(
              os.path.join(os.path.dirname(TEX), f)))]
cites = set(re.findall(r'\\cite\{([^}]+)\}', BODY))
cites = {c.strip() for grp in cites for c in grp.split(',')}
defined = set(re.findall(r'\\bibitem\{([^}]+)\}', BODY))
undef = sorted(cites - defined)
unused = sorted(defined - cites)
verify_tags = len(re.findall(r'%\s*VERIFY', RAW))

# ------------------------------------------------------------------ report
ok = [c for c in CHECKS if c[2]]
bad = [c for c in CHECKS if not c[2]]
print('=' * 80)
print('PAPER VERIFICATION  --  main.tex  ({}/{} figures matched source)'.format(
    len(ok), len(CHECKS)))
print('=' * 80)
for label, needle, good in CHECKS:
    print('  {}  {:<34} {}'.format('OK  ' if good else 'FAIL', label, needle[:60]))

print()
print('  sections present      : {}'.format('all' if not missing else 'MISSING ' + str(missing)))
print('  figures referenced    : {}  (all files exist: {})'.format(
    len(figs), 'yes' if not badfig else 'NO -> ' + str(badfig)))
print('  citations used/defined: {}/{}'.format(len(cites), len(defined)))
if undef:
    print('    UNDEFINED: {}'.format(undef))
if unused:
    print('    defined but never cited: {}'.format(unused))
print('  %VERIFY tags open     : {}  (citation details to confirm before submission)'.format(
    verify_tags))

if UNVERIFIED:
    print()
    print('  {} figures NOT auto-verified -- source named, confirm by hand:'.format(
        len(UNVERIFIED)))
    for label, why in UNVERIFIED:
        print('    -- {}\n       {}'.format(label, why))

print()
hard = bad or missing or badfig or undef
if hard:
    if bad:
        print('FAILED: {} number(s) in the paper do not match source.'.format(len(bad)))
    sys.exit(1)
print('PASS -- every auto-verifiable number in main.tex matches the JSON that owns it,')
print('        all sections present, all figures exist, no undefined citations.')
