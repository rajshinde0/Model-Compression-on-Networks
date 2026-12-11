"""Evasion analysis -- THE ONLY PLACE AGGREGATION HAPPENS. RUNS ON THE PC.

Reads  results_evasion_records.json   (unaggregated per-(cell, budget))
       results_margin_summary.json    (for the criterion-2 consistency check and the frozen grid)
Writes results_evasion_summary.json + .md   (generated, never hand-typed)

Implements `03_EVASION_SPEC.md` sections 4-6.

Three things that are easy to get wrong and are handled explicitly:

1. **Evasion is NOT monotonic in eps.** The cone is upward-only and decision regions are bounded, so
   a large enough perturbation can carry a flow back into the attack region. Measured: 11.3% evasion
   at eps=20 versus 1.2% at eps=69 on one cell -- a 9x understatement if only the largest budget
   were reported. The **attacker-optimal** figure is therefore the MAX over the frozen grid, and
   that is what the headline uses. This adds no budget: all six are pre-registered.

2. **The sign convention is the OPPOSITE of the margin analysis.** POSITIVE d_evade means weaker
   (more evasion succeeds); NEGATIVE d_unreach meant weaker (more flows became reachable). Both are
   restated at every table, because a silent flip between two tables in one study survives review.

3. **The stronger-attacker arm exceeds the threat model.** It is reported in its own table, labelled
   as an upper bound, and never mixed into the primary numbers.
"""
import json
import math
import statistics as st
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
IN = HERE / 'results_evasion_records.json'
MARGIN = HERE / 'results_margin_summary.json'
MARGIN_RECORDS = HERE / 'results_margin_records.json'
OUT_JSON = HERE / 'results_evasion_summary.json'
OUT_MD = HERE / 'results_evasion_summary.md'

Z = 2.8
SD_UPPER = {2: 31.91, 3: 6.28, 4: 3.73, 5: 2.87, 6: 2.45, 7: 2.20, 8: 2.04, 9: 1.92, 10: 1.83}
CONSISTENCY_TOL = 0.03          # spec section 6 criterion 2
FP32 = ('fp32_tflite', 'fp32')


def fmt(v, nd=4):
    return '—' if v is None else '{:.{}f}'.format(v, nd)


def pc(v, nd=1):
    return '—' if v is None else '{:.{}f}%'.format(v * 100, nd)


def key_cell(r):
    return (r['family'], r['architecture'], r['technique'], r['level'],
            r['source'], r['pool'], r['kind'], r['threshold'])


def best_over_grid(rows):
    """Attacker-optimal: the max evasion rate over the pre-registered grid, and where it occurs."""
    # the union row carries eps=None by design, so guard before comparing numerically
    cand = [r for r in rows if r.get('evasion_rate') is not None
            and r.get('eps') is not None and r['eps'] > 0]
    if not cand:
        return None, None, None
    b = max(cand, key=lambda r: r['evasion_rate'])
    last = max(cand, key=lambda r: r['eps'])
    return b['evasion_rate'], b['eps'], last['evasion_rate']


def build_seed_rows(records):
    """One row per (cell, seed): the whole budget curve collapsed to its attacker-optimal point."""
    g = defaultdict(list)
    for r in records:
        # the eps=0 baseline rows carry direction=None, and they are needed for the per-cell
        # reference metrics -- filtering on 'all' alone silently dropped every baseline
        if r.get('direction') not in ('all', 'all_union', None):
            continue
        g[key_cell(r) + (r['seed'],)].append(r)
    out = []
    for k, rows in g.items():
        base = next((r for r in rows if r.get('direction') is None), None)
        union = next((r for r in rows if r.get('direction') == 'all_union'), None)
        curve = sorted([r for r in rows if r.get('direction') == 'all'
                        and r.get('eps') is not None and r['eps'] > 0],
                       key=lambda r: r['eps'])
        if not curve:
            continue
        # HEADLINE: the per-flow union over the grid. See 03_EVASION_SPEC.md s6.1 -- evasion is
        # non-monotonic in eps and each attacker picks their own budget, so a max of per-budget
        # rates understates the adversary (measured 1.53x on one cross-network cell).
        _, eps_at, rate_last = best_over_grid(rows)
        rate = union['evasion_rate'] if union else None
        max_of_rates = max((r['evasion_rate'] for r in curve
                            if r['evasion_rate'] is not None), default=None)
        rates = [r['evasion_rate'] for r in curve]
        mono = all((rates[i] is not None and rates[i + 1] is not None
                    and rates[i] <= rates[i + 1] + 1e-12) for i in range(len(rates) - 1))
        worst = min(curve, key=lambda r: r.get('macro_f1', 1.0))
        out.append({
            'family': k[0], 'architecture': k[1], 'technique': k[2], 'level': k[3],
            'source': k[4], 'pool': k[5], 'kind': k[6], 'threshold': k[7], 'seed': k[8],
            'n_pool_rows': curve[0]['n_pool_rows'],
            'n_attack_rows': curve[0]['n_attack_rows'],
            'baseline_macro_f1': base['macro_f1'] if base else None,
            'baseline_roc_auc': base['roc_auc'] if base else None,
            'baseline_pass_rule6': base['pass_rule6'] if base else None,
            'trivial_baseline': curve[0]['trivial_baseline'],
            'evasion_best': rate, 'eps_at_best': eps_at, 'evasion_at_largest_eps': rate_last,
            'evasion_max_of_rates': max_of_rates,
            'union_vs_max_of_rates': (rate / max_of_rates)
            if (rate and max_of_rates) else None,
            'monotonic_in_eps': mono,
            'curve': [{'eps': r['eps'], 'evasion_rate': r['evasion_rate'],
                       'macro_f1': r['macro_f1'], 'roc_auc': r['roc_auc'],
                       'd_macro_f1': r.get('d_macro_f1'), 'd_roc_auc': r.get('d_roc_auc'),
                       'label': r.get('label')} for r in curve],
            'worst_macro_f1': worst.get('macro_f1'), 'worst_eps': worst['eps'],
            'worst_d_macro_f1': worst.get('d_macro_f1'),
            'worst_d_roc_auc': worst.get('d_roc_auc'),
            'worst_label': worst.get('label'),
        })
    return out


def _mean_or_none(vals):
    v = [x for x in vals if x is not None]
    return st.fmean(v) if v else None


def aggregate(rows):
    g = defaultdict(list)
    for r in rows:
        g[(r['family'], r['architecture'], r['technique'], r['level'],
           r['source'], r['pool'], r['kind'], r['threshold'])].append(r)
    cells = []
    for k, rs in g.items():
        eb = [r['evasion_best'] for r in rs if r['evasion_best'] is not None]
        cells.append({
            'family': k[0], 'architecture': k[1], 'technique': k[2], 'level': k[3],
            'source': k[4], 'pool': k[5], 'kind': k[6], 'threshold': k[7],
            'n_seeds': len(rs),
            'evasion_best': st.fmean(eb) if eb else None,
            'evasion_best_sd': st.stdev(eb) if len(eb) > 1 else 0.0,
            'evasion_at_largest_eps': st.fmean([r['evasion_at_largest_eps'] for r in rs
                                                if r['evasion_at_largest_eps'] is not None])
            if any(r['evasion_at_largest_eps'] is not None for r in rs) else None,
            'eps_at_best_mode': st.mode([r['eps_at_best'] for r in rs if r['eps_at_best']])
            if any(r['eps_at_best'] for r in rs) else None,
            'frac_seeds_monotonic': st.fmean([1.0 if r['monotonic_in_eps'] else 0.0 for r in rs]),
            'baseline_macro_f1': _mean_or_none([r['baseline_macro_f1'] for r in rs]),
            'baseline_roc_auc': _mean_or_none([r['baseline_roc_auc'] for r in rs]),
            'trivial_baseline': rs[0]['trivial_baseline'],
            'n_seeds_baseline_pass_rule6': sum(1 for r in rs if r['baseline_pass_rule6']),
            'worst_d_macro_f1': st.fmean([r['worst_d_macro_f1'] for r in rs
                                          if r['worst_d_macro_f1'] is not None])
            if any(r['worst_d_macro_f1'] is not None for r in rs) else None,
            'worst_d_roc_auc': st.fmean([r['worst_d_roc_auc'] for r in rs
                                         if r['worst_d_roc_auc'] is not None])
            if any(r['worst_d_roc_auc'] is not None for r in rs) else None,
            'worst_label_mode': st.mode([r['worst_label'] for r in rs if r['worst_label']])
            if any(r['worst_label'] for r in rs) else None,
        })
    cells.sort(key=lambda c: (c['family'], c['architecture'], c['threshold'], c['source'],
                              c['pool'], c['technique'],
                              c['level'] if c['level'] is not None else -1))
    return cells


def pair(rows):
    """d_evade against the fp32 sibling at the same (source, seed, pool, threshold)."""
    by = {}
    for r in rows:
        if r['technique'] in FP32:
            by[(r['family'], r['architecture'], r['source'], r['pool'], r['kind'],
                r['threshold'], r['seed'])] = r
    out = []
    for r in rows:
        if r['technique'] in FP32:
            continue
        p = by.get((r['family'], r['architecture'], r['source'], r['pool'], r['kind'],
                    r['threshold'], r['seed']))
        if p is None or r['evasion_best'] is None or p['evasion_best'] is None:
            continue
        out.append({
            'family': r['family'], 'architecture': r['architecture'],
            'technique': r['technique'], 'level': r['level'], 'source': r['source'],
            'pool': r['pool'], 'kind': r['kind'], 'threshold': r['threshold'], 'seed': r['seed'],
            'evasion_best': r['evasion_best'], 'evasion_best_fp32': p['evasion_best'],
            'd_evade': r['evasion_best'] - p['evasion_best'],
        })
    return out


def paired_cells(paired):
    g = defaultdict(list)
    for p in paired:
        g[(p['family'], p['architecture'], p['technique'], p['level'],
           p['source'], p['pool'], p['kind'], p['threshold'])].append(p)
    out = []
    for k, ps in g.items():
        d = [p['d_evade'] for p in ps]
        n = len(d)
        m = st.fmean(d)
        sd = st.stdev(d) if n > 1 else 0.0
        mde = Z * sd * (1 / n) ** 0.5 if n else None
        sdu = sd * SD_UPPER[n] if n in SD_UPPER else None
        mdec = Z * sdu * (1 / n) ** 0.5 if sdu is not None else None
        out.append({
            'family': k[0], 'architecture': k[1], 'technique': k[2], 'level': k[3],
            'source': k[4], 'pool': k[5], 'kind': k[6], 'threshold': k[7], 'n_seeds': n,
            'mean_d_evade': m, 'sd_d_evade': sd,
            'mean_evasion_best': st.fmean([p['evasion_best'] for p in ps]),
            'mean_evasion_best_fp32': st.fmean([p['evasion_best_fp32'] for p in ps]),
            'mde_cell': mde, 'mde_conservative': mdec,
            'detectable_at_n': bool(mde is not None and mde > 0 and abs(m) > mde),
            'detectable_conservative': bool(mdec is not None and mdec > 0 and abs(m) > mdec),
            'interpretation': ('compression made the model EASIER to evade' if m > 0 else
                               'compression made the model HARDER to evade' if m < 0 else
                               'no change'),
        })
    out.sort(key=lambda c: -c['mean_d_evade'])
    return out


def gap(cells):
    by = defaultdict(dict)
    for c in cells:
        by[(c['family'], c['architecture'], c['technique'], c['level'],
            c['source'], c['threshold'])][c['kind']] = c
    out = []
    for k, kinds in by.items():
        if 'same' not in kinds or 'cross' not in kinds:
            continue
        s_, x = kinds['same'], kinds['cross']
        g = x['mean_d_evade'] - s_['mean_d_evade']
        mc = None
        if s_['mde_conservative'] is not None and x['mde_conservative'] is not None:
            mc = (s_['mde_conservative'] ** 2 + x['mde_conservative'] ** 2) ** 0.5
        out.append({
            'family': k[0], 'architecture': k[1], 'technique': k[2], 'level': k[3],
            'source': k[4], 'threshold': k[5], 'cross_pool': x['pool'],
            'd_evade_same': s_['mean_d_evade'], 'd_evade_cross': x['mean_d_evade'],
            'd_evade_gap': g, 'mde_conservative_combined': mc,
            'detectable_conservative': bool(mc is not None and mc > 0 and abs(g) > mc),
            'interpretation': ('compression made the UNSEEN network disproportionately easier to '
                               'evade' if g > 0 else
                               'compression made the OWN network disproportionately easier to '
                               'evade' if g < 0 else 'no differential'),
        })
    out.sort(key=lambda c: -c['d_evade_gap'])
    return out


def consistency(records):
    """Criterion 2, in the AMENDED form of `03_EVASION_SPEC.md` section 6.1.

    The ORIGINAL criterion demanded that evasion_rate(eps) EQUAL the margin-measured fraction with
    eps* <= eps. That assumed flipping is monotonic in eps. It is not -- 40% of curves here are
    non-monotonic, because the cone is upward-only while decision regions are bounded, so a flow
    can evade at a small budget and be detected again at a large one. "eps* <= 69" means "flipped
    SOMEWHERE below 69", not "flipped AT 69", so the original form compared two different
    quantities and reported a ~0.99 discrepancy on cells where BOTH measurements were correct.

    The amended test is an INEQUALITY on the per-flow union:

        union_over_grid  <=  frac(eps* <= max grid)  +  tolerance

    The margin search bisects continuously and therefore finds flips between grid points that a
    6-point sweep never tests, so the bound should hold with room to spare. The SIZE of that gap is
    a measurement of grid sparsity, which is information rather than error.
    """
    if not MARGIN_RECORDS.exists():
        return None
    import numpy as np
    marg = {}
    for r in json.loads(MARGIN_RECORDS.read_text())['records']:
        if 'eps_star' not in r or r.get('direction') != 'all':
            continue
        marg[(r['variant_id'], r['pool'], r['threshold'])] = np.array(
            [e if e is not None else math.inf for e in r['eps_star']], dtype=float)
    grid = [r['eps'] for r in records
            if r.get('direction') == 'all' and r.get('eps') is not None]
    emax = max(grid) if grid else None
    rows = []
    for r in records:
        if r.get('direction') != 'all_union' or r.get('evasion_rate') is None:
            continue
        k = (r['variant_id'], r['pool'], r['threshold'])
        if k not in marg or emax is None:
            continue
        v = marg[k]
        bound = float((v <= emax).sum()) / len(v)
        rows.append({'variant_id': r['variant_id'], 'pool': r['pool'],
                     'threshold': r['threshold'], 'union': r['evasion_rate'],
                     'margin_bound': bound,
                     'violation': max(0.0, r['evasion_rate'] - bound),
                     'slack': bound - r['evasion_rate']})
    if not rows:
        return None
    # SECOND AMENDMENT. Neither form of criterion 2 is satisfiable, and the reason is structural:
    # the two budget sets are DISJOINT -- the margin search tested {0.01 .. 100}, the sweep tested
    # {0.12 .. 69}, with no overlap -- and flipping is non-monotonic. The margin search bisects only
    # INSIDE a bracket that already flipped, so a flow none of its 12 points flips is recorded
    # 'unreachable' and never revisited, even if it flips at 0.12. Under non-monotonicity a finite
    # grid measures a LOWER BOUND on evadability, and two different grids give two INCOMPARABLE
    # lower bounds. So this is no longer a pass/fail bound test; it is a measurement of GRID
    # SENSITIVITY, and the union of the two grids is a strictly better lower bound than either.
    higher_sweep = [x for x in rows if x['union'] > x['margin_bound']]
    higher_marg = [x for x in rows if x['margin_bound'] > x['union']]
    combined = [max(x['union'], x['margin_bound']) for x in rows]
    return {'form': 'SECOND AMENDMENT -- a grid-sensitivity DIAGNOSTIC, not a pass/fail bound '
                    'test. The two budget grids are disjoint and flipping is non-monotonic, so '
                    'each grid yields an incomparable LOWER BOUND on true evadability. Neither '
                    'can bound the other. See 07_CHANGELOG.md.',
            'n_compared': len(rows), 'max_grid_eps': emax,
            'grids_disjoint': True,
            'n_sweep_higher': len(higher_sweep), 'n_margin_higher': len(higher_marg),
            'mean_union': st.fmean([x['union'] for x in rows]),
            'mean_margin_bound': st.fmean([x['margin_bound'] for x in rows]),
            'mean_combined_lower_bound': st.fmean(combined),
            'max_disagreement': max(abs(x['union'] - x['margin_bound']) for x in rows),
            'median_disagreement': st.median([abs(x['union'] - x['margin_bound']) for x in rows]),
            'interpretation': 'Both measurements are lower bounds on true evadability. Their max '
                              'per cell is the best available estimate, and the disagreement '
                              'measures how grid-dependent an evasion rate is on a non-monotonic '
                              'model. Any single-grid evasion number -- including any published '
                              'one -- is a grid-dependent lower bound.',
            'diagnostic_only': True}


def md(payload, cells, pcells, gaps, cons, single, search, seed_rows):
    grid = payload['budget_grid']
    L = ['# Evasion under compression — results', '',
         '**Generated by `evasion_analyse.py` from `results_evasion_records.json` — do not hand-edit.**',
         '', '| | |', '|---|---|',
         '| Spec | `03_EVASION_SPEC.md` (pre-registered) |',
         '| Threat model | `01_THREAT_MODEL.md` |',
         '| Budget grid (FROZEN by the margin pilot) | `{}` |'.format(grid),
         '| Variants | {} of {} |'.format(payload.get('n_variants_complete'),
                                          payload.get('n_variants_selected')),
         '| Records | {} |'.format(payload.get('n_records')),
         '| Run complete | {} |'.format(payload.get('complete')),
         '',
         '**Evasion rate** = missed-at-ε / detected-at-zero. A flow the model already missed needs '
         'no evasion and is excluded, per spec §4.1 — a raw accuracy drop would be dominated by '
         'class balance.',
         '',
         '⚠️ **Sign convention: POSITIVE `d_evade` = compression made the model EASIER to evade.** '
         'This is the **opposite** of `d_unreach` in the margin analysis, where *negative* meant '
         'weaker. One counts successes, the other counts failures.',
         '']
    nonmono = [r for r in seed_rows if not r['monotonic_in_eps']]
    L += ['## 1. ⚠️ Evasion is NOT monotonic in the budget', '',
          '**{:.0%} of measured (cell, seed) curves are non-monotonic in ε.** The cone is '
          'upward-only and decision regions are bounded, so a large enough perturbation can carry a '
          'flow back *into* the attack region — more perturbation is not strictly better for the '
          'attacker.'.format(len(nonmono) / max(len(seed_rows), 1)), '',
          '**Consequence for reporting, and it is not cosmetic:** the headline figure is the '
          '**attacker-optimal** rate — the max over the pre-registered grid — not the rate at the '
          'largest budget. Taking no budget-choice into account would understate the adversary. '
          '*(This adds no budget: all six are pre-registered in the spec.)*', '']
    worst_gap = None
    for r in seed_rows:
        if r['evasion_best'] is not None and r['evasion_at_largest_eps'] is not None:
            d = r['evasion_best'] - r['evasion_at_largest_eps']
            if worst_gap is None or d > worst_gap[0]:
                worst_gap = (d, r)
    if worst_gap and worst_gap[0] > 0:
        _, r = worst_gap
        L += ['**Largest understatement if only the top budget were reported:** `{}` {} on `{}` — '
              'attacker-optimal **{}** at ε={:g}, versus **{}** at ε={:g}, a **{:.0f}×** '
              'difference.'.format(
                  r['family'], r['technique'], r['pool'], pc(r['evasion_best']), r['eps_at_best'],
                  pc(r['evasion_at_largest_eps']), max(grid),
                  (r['evasion_best'] / r['evasion_at_largest_eps'])
                  if r['evasion_at_largest_eps'] else float('inf')), '']

    if cons:
        L += ['## 2. Criterion 2 — now a GRID-SENSITIVITY diagnostic (spec §6.1, amended twice)', '',
              '⚠️ **Criterion 2 is not satisfiable in any bound form, and the reason is a finding.**',
              '',
              'It was first written as an equality: `evasion_rate(ε)` must equal the margin-measured '
              'fraction with `ε* ≤ ε`. That assumes monotonic flipping, which §1 refutes. It was '
              'then amended to an inequality on the per-flow union. **That fails too**, and '
              'structurally: the two budget grids are **disjoint** — the margin search tested '
              '`{0.01 … 100}`, this sweep tested `{0.12 … 69}`, with no overlap — and the margin '
              'search bisects only *inside* a bracket that already flipped, so a flow none of its '
              'twelve points flips is recorded *unreachable* and never revisited even if it flips '
              'at ε=0.12.', '',
              '**Under non-monotonic flipping a finite grid measures a LOWER BOUND on evadability, '
              'and two different grids give two INCOMPARABLE lower bounds.** Neither can bound the '
              'other, so this is reported as a diagnostic rather than a pass/fail test.', '',
              '| | |', '|---|---|',
              '| Cells compared | {:,} |'.format(cons['n_compared']),
              '| Sweep grid found more | {} cells |'.format(cons['n_sweep_higher']),
              '| Margin grid found more | {} cells |'.format(cons['n_margin_higher']),
              '| Mean lower bound — sweep grid | {:.4f} |'.format(cons['mean_union']),
              '| Mean lower bound — margin grid | {:.4f} |'.format(cons['mean_margin_bound']),
              '| **Mean COMBINED lower bound** | **{:.4f}** |'.format(
                  cons['mean_combined_lower_bound']),
              '| Median disagreement | {:.4f} |'.format(cons['median_disagreement']),
              '| Max disagreement | {:.4f} |'.format(cons['max_disagreement']),
              '',
              '**The methodological consequence, which generalises beyond this project:** any '
              'single-grid evasion rate on a non-monotonic model is a **grid-dependent lower '
              'bound**. Two reasonable grids here disagree by up to {:.2f} on the same model and '
              'pool. A published evasion number without its grid is therefore not reproducible, '
              'and the honest reporting unit is the combined bound plus the disagreement.'.format(
                  cons['max_disagreement']), '']

    L += ['## 3. Did compression make models easier to evade? — paired `d_evade`', '',
          'Attacker-optimal evasion rate, paired against each variant\'s own fp32 sibling at the '
          'same seed. Both floors shown; with n=3 the true sd can be 6.28× the point estimate, so '
          'a result clearing only the primary floor is **suggestive, not established**.', '',
          '| Family | Arch | Technique | Level | Source | Pool | Kind | n | fp32 evade | variant '
          'evade | **d_evade** | conservative floor | established |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    shown = [c for c in pcells if c['threshold'] == 'fixed_0.5']
    for c in shown[:40]:
        L.append('| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | **{:+.4f}** | {} | {} |'
                 .format(c['family'], c['architecture'], c['technique'],
                         c['level'] if c['level'] is not None else '—', c['source'], c['pool'],
                         c['kind'], c['n_seeds'], pc(c['mean_evasion_best_fp32']),
                         pc(c['mean_evasion_best']), c['mean_d_evade'],
                         fmt(c['mde_conservative']),
                         '**yes**' if c['detectable_conservative'] else 'no'))
    if len(shown) > 40:
        L.append('| … | | | | | | | | | | *{} further cells in the JSON* | | |'.format(
            len(shown) - 40))
    est = [c for c in pcells if c['detectable_conservative']]
    easier = [c for c in est if c['mean_d_evade'] > 0]
    L += ['', '**{} of {} paired cells established under the conservative floor; {} of those are '
          'compression making the model EASIER to evade.**'.format(
              len(est), len(pcells), len(easier)), '']

    L += ['## 4. The project question — `d_evade_gap`', '',
          '`d_evade_gap = d_evade(cross) − d_evade(same)`. **Positive means compression made the '
          'unseen network disproportionately easier to evade** — the security analogue of this '
          'project\'s headline question.', '',
          '| Family | Arch | Technique | Level | Source → cross | d_same | d_cross | **gap** | '
          'conservative floor | established |',
          '|---|---|---|---|---|---|---|---|---|---|']
    gshown = [c for c in gaps if c['threshold'] == 'fixed_0.5']
    for c in gshown[:25]:
        L.append('| {} | {} | {} | {} | {} → {} | {:+.4f} | {:+.4f} | **{:+.4f}** | {} | {} |'
                 .format(c['family'], c['architecture'], c['technique'],
                         c['level'] if c['level'] is not None else '—', c['source'],
                         c['cross_pool'], c['d_evade_same'], c['d_evade_cross'],
                         c['d_evade_gap'], fmt(c['mde_conservative_combined']),
                         '**yes**' if c['detectable_conservative'] else 'no'))
    ge = [c for c in gaps if c['detectable_conservative']]
    pos = [c for c in ge if c['d_evade_gap'] > 0]
    L += ['', '**{} of {} gap cells established; {} positive (unseen network worse), {} negative '
          '(own network worse).**'.format(len(ge), len(gaps), len(pos), len(ge) - len(pos)), '']
    if ge:
        L += ['The spec pre-registered this as **predicted positive-or-null**, because the margin '
              'analysis found all three of its established gap cells pointing the other way. '
              '{}'.format('That prediction holds.' if len(pos) == len(ge) and ge else
                          'That prediction does **not** hold uniformly — see the JSON.'), '']

    if single:
        L += ['## 5. Which manipulation matters? — single-axis directions at ε = {:g}'.format(
            payload.get('single_axis_eps')), '',
              '| Family | Technique | Level | Kind | `dur` | `byt` | `pkt` | `all` |',
              '|---|---|---|---|---|---|---|---|']
        for row in single[:25]:
            L.append('| {} | {} | {} | {} | {} | {} | {} | {} |'.format(
                row['family'], row['technique'],
                row['level'] if row['level'] is not None else '—', row['kind'],
                pc(row.get('dur')), pc(row.get('byt')), pc(row.get('pkt')), pc(row.get('all'))))
        L += ['']

    if search:
        L += ['## 6. Stronger-attacker bound — ⚠️ EXCEEDS THE THREAT MODEL', '',
              '**These rows are an upper bound, never the headline.** This adversary queries the '
              'model 16 times per flow per budget, which `01_THREAT_MODEL.md` §3.2 forbids in the '
              'primary setting — the deployment scores flows offline and provides no feedback. '
              'Reported to bracket the result: if the no-feedback attack and the 16-query attack '
              'agree, direction choice does not matter much.', '',
              '| Family | Technique | Level | Kind | no-feedback | 16-query | gain |',
              '|---|---|---|---|---|---|---|']
        for row in search[:25]:
            gain = (row['search'] - row['nofeedback']) if (
                row['search'] is not None and row['nofeedback'] is not None) else None
            L.append('| {} | {} | {} | {} | {} | {} | {} |'.format(
                row['family'], row['technique'],
                row['level'] if row['level'] is not None else '—', row['kind'],
                pc(row['nofeedback']), pc(row['search']),
                ('{:+.1f} pts'.format(gain * 100) if gain is not None else '—')))
        L += ['']
    return '\n'.join(L) + '\n'


def single_axis(records, payload):
    g = defaultdict(dict)
    for r in records:
        if r.get('direction') in ('dur', 'byt', 'pkt') and r['threshold'] == 'fixed_0.5':
            k = (r['family'], r['technique'], r['level'], r['kind'])
            g[k].setdefault(r['direction'], []).append(r.get('evasion_rate'))
    e1 = payload.get('single_axis_eps')
    for r in records:
        if (r.get('direction') == 'all' and r['threshold'] == 'fixed_0.5'
                and abs(r['eps'] - e1) < 1e-12):
            k = (r['family'], r['technique'], r['level'], r['kind'])
            if k in g:
                g[k].setdefault('all', []).append(r.get('evasion_rate'))
    out = []
    for k, dd in g.items():
        row = {'family': k[0], 'technique': k[1], 'level': k[2], 'kind': k[3]}
        for d, vals in dd.items():
            v = [x for x in vals if x is not None]
            row[d] = st.fmean(v) if v else None
        out.append(row)
    out.sort(key=lambda r: (r['family'], r['technique'], str(r['level']), r['kind']))
    return out


def search_rows(records, seed_rows):
    best = {}
    for r in seed_rows:
        if r['threshold'] == 'fixed_0.5':
            best[(r['family'], r['technique'], r['level'], r['kind'], r['pool'],
                  r['seed'])] = r['evasion_best']
    g = defaultdict(lambda: {'s': [], 'n': []})
    for r in records:
        if r.get('direction') != 'search':
            continue
        k = (r['family'], r['technique'], r['level'], r['kind'])
        if r.get('evasion_rate') is not None:
            g[k]['s'].append(r['evasion_rate'])
        nb = best.get((r['family'], r['technique'], r['level'], r['kind'], r['pool'], r['seed']))
        if nb is not None:
            g[k]['n'].append(nb)
    out = []
    for k, d in g.items():
        out.append({'family': k[0], 'technique': k[1], 'level': k[2], 'kind': k[3],
                    'search': max(d['s']) if d['s'] else None,
                    'nofeedback': st.fmean(d['n']) if d['n'] else None})
    out.sort(key=lambda r: (r['family'], r['technique'], str(r['level']), r['kind']))
    return out


def main():
    if not IN.exists():
        raise SystemExit('missing {} -- run evasion_driver.py first'.format(IN.name))
    payload = json.loads(IN.read_text())
    recs = payload['records']
    seed_rows = build_seed_rows(recs)
    cells = aggregate(seed_rows)
    paired = pair(seed_rows)
    pcells = paired_cells(paired)
    gaps = gap(pcells)
    cons = consistency(recs)
    single = single_axis(recs, payload)
    search = search_rows(recs, seed_rows)

    OUT_JSON.write_text(json.dumps({
        'generated_from': IN.name,
        'spec': 'DOCUMENTATION/Security/03_EVASION_SPEC.md',
        'budget_grid': payload['budget_grid'],
        'grid_provenance': payload.get('grid_provenance'),
        'n_variants_complete': payload.get('n_variants_complete'),
        'n_variants_selected': payload.get('n_variants_selected'),
        'run_complete': payload.get('complete'), 'n_records': payload.get('n_records'),
        'headline_metric': 'attacker-optimal evasion rate = the PER-FLOW UNION over the frozen '
                           'grid. Evasion is non-monotonic in eps and each attacker chooses their '
                           'own budget, so neither the rate at the largest budget nor the max of '
                           'per-budget rates is what the adversary achieves. See '
                           '03_EVASION_SPEC.md s6.1.',
        'sign_convention': payload.get('sign_convention'),
        'policy': {'Z': Z, 'sd_upper_factors': SD_UPPER,
                   'consistency_tolerance': CONSISTENCY_TOL},
        'consistency_check': cons,
        'n_cells': len(cells), 'n_paired_cells': len(pcells), 'n_gap_cells': len(gaps),
        'frac_curves_non_monotonic': 1.0 - st.fmean(
            [1.0 if r['monotonic_in_eps'] else 0.0 for r in seed_rows]) if seed_rows else None,
        'cells': cells, 'paired_cells': pcells, 'gap_cells': gaps,
        'single_axis': single, 'stronger_attacker': search,
        'per_cell_seed_rows': seed_rows,
    }, indent=1))
    with open(OUT_MD, 'w', encoding='utf-8', newline='\n') as f:
        f.write(md(payload, cells, pcells, gaps, cons, single, search, seed_rows))

    nm = 1.0 - st.fmean([1.0 if r['monotonic_in_eps'] else 0.0 for r in seed_rows])
    print('{} cells, {} paired, {} gap cells'.format(len(cells), len(pcells), len(gaps)))
    print('non-monotonic curves: {:.1%}'.format(nm))
    if cons:
        print('grid-sensitivity diagnostic (criterion 2, 2nd amendment):')
        print('  sweep grid higher in {} cells, margin grid higher in {} cells'.format(
            cons['n_sweep_higher'], cons['n_margin_higher']))
        print('  mean lower bound: sweep {:.4f} | margin {:.4f} | COMBINED {:.4f}'.format(
            cons['mean_union'], cons['mean_margin_bound'],
            cons['mean_combined_lower_bound']))
        print('  median disagreement {:.4f}, max {:.4f}'.format(
            cons['median_disagreement'], cons['max_disagreement']))
    est = [c for c in pcells if c['detectable_conservative']]
    print('established (conservative): {} of {}; {} easier to evade'.format(
        len(est), len(pcells), sum(1 for c in est if c['mean_d_evade'] > 0)))
    ge = [c for c in gaps if c['detectable_conservative']]
    print('gap cells established: {} of {}; {} positive'.format(
        len(ge), len(gaps), sum(1 for c in ge if c['d_evade_gap'] > 0)))
    print('wrote {} and {}'.format(OUT_JSON.name, OUT_MD.name))


if __name__ == '__main__':
    main()
