"""Margin analysis -- THE ONLY PLACE AGGREGATION HAPPENS. RUNS ON THE PC.

Reads  results_margin_records.json   (unaggregated per-flow eps*)
Writes results_margin_summary.json + .md   (generated, never hand-typed)

Implements `02_MARGIN_SPEC.md` sections 5 and 6. The driver deliberately emits per-flow records,
because a paired design cannot be rebuilt from pre-averaged numbers -- the same constraint Phases 2
and 3 enforced.

Three things here are easy to get wrong, and the spec pre-committed to how they are handled:

1. **eps* = infinity breaks a median.** Unreachable flows are recorded, never dropped. Medians are
   computed over REACHABLE flows only and always reported beside `frac_unreachable`; a cell more
   than half unreachable has its median SUPPRESSED, because a median over a minority does not
   describe the cell.

2. **A d_margin across cells with different reachability is meaningless** -- the two medians would
   be over different sub-populations. Those pairs are flagged non-comparable and EXCLUDED, not
   silently averaged. Spec section 5.4.

3. **A point-estimate noise floor is not exact.** Both the primary and the conservative floor are
   reported, the latter using the chi-square upper bound on sd. With n=3 the true sd can be 6.28x
   the estimate. This is the correction that overturned a Phase 3 headline on 4 Nov.
"""
import json
import math
import statistics as st
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
IN = HERE / 'results_margin_records.json'
OUT_JSON = HERE / 'results_margin_summary.json'
OUT_MD = HERE / 'results_margin_summary.md'

Z = 2.8
# 95% upper bound multiplier on an sd estimated from n points: sqrt((n-1)/chi2_{0.025,n-1}).
# Precomputed so this file needs no scipy. n=3 -> 6.28x, n=10 -> 1.83x.
SD_UPPER = {2: 31.91, 3: 6.28, 4: 3.73, 5: 2.87, 6: 2.45, 7: 2.20, 8: 2.04, 9: 1.92, 10: 1.83}

SUPPRESS_IF_UNREACHABLE_ABOVE = 0.5     # spec section 5.4
REACH_COMPARABLE_TOL = 0.10             # |d frac_unreachable| above this -> non-comparable
CHEAP_EPS = 0.1                         # "flippable by a <=10% / 0.1-unit budget"
GRID_POINTS = 6                         # spec section 6
RULE6_MARGIN = 0.02
RULE6_ROC = 0.55


def pct(xs, q):
    if not xs:
        return None
    s = sorted(xs)
    if len(s) == 1:
        return s[0]
    i = (len(s) - 1) * q
    lo, hi = math.floor(i), math.ceil(i)
    return s[lo] if lo == hi else s[lo] + (s[hi] - s[lo]) * (i - lo)


def cell_key(r):
    return (r['family'], r['architecture'], r['technique'], r['level'],
            r['source'], r['pool'], r['kind'], r['direction'], r['threshold'])


def parent_key(r):
    """The fp32 sibling of this record, at the same seed and same evaluation cell."""
    fp = 'fp32_tflite' if r['family'] == 'keras_mlp' else 'fp32'
    return (r['family'], r['architecture'], fp, None,
            r['source'], r['pool'], r['kind'], r['direction'], r['threshold'], r['seed'])


def self_key(r):
    return cell_key(r) + (r['seed'],)


def build_percell(records):
    """One row per (variant-cell, seed) -- still unaggregated across seeds."""
    rows = []
    for r in records:
        if 'eps_star' not in r:
            continue
        eps = r['eps_star']
        reach = [e for e in eps if e is not None]
        n = len(eps)
        frac_un = 1.0 - (len(reach) / n) if n else None
        rows.append({
            **{k: r[k] for k in ('variant_id', 'family', 'architecture', 'technique', 'level',
                                 'source', 'pool', 'kind', 'direction', 'threshold', 'seed',
                                 'n_eligible', 'n_eligible_pool', 'n_reachable',
                                 'macro_f1_at_0.5', 'roc_auc', 'trivial_baseline', 'pass_rule6',
                                 'model_calls')},
            'n_flows': n,
            'frac_unreachable': frac_un,
            'median_eps': st.median(reach) if reach else None,
            'p10_eps': pct(reach, 0.10), 'p25_eps': pct(reach, 0.25),
            'p75_eps': pct(reach, 0.75), 'p90_eps': pct(reach, 0.90),
            'frac_eps_below_cheap': (sum(1 for e in reach if e <= CHEAP_EPS) / n) if n else None,
            'median_suppressed': bool(frac_un is not None
                                      and frac_un > SUPPRESS_IF_UNREACHABLE_ABOVE),
        })
    return rows


def aggregate(rows):
    """Average across seeds into cells, and carry the spread needed for the floors."""
    g = defaultdict(list)
    for r in rows:
        g[cell_key(r)].append(r)
    cells = []
    for k, rs in g.items():
        fam, arch, tech, lvl, src, pool, kind, dirn, thr = k
        med = [r['median_eps'] for r in rs if r['median_eps'] is not None]
        fu = [r['frac_unreachable'] for r in rs]
        cells.append({
            'family': fam, 'architecture': arch, 'technique': tech, 'level': lvl,
            'source': src, 'pool': pool, 'kind': kind, 'direction': dirn, 'threshold': thr,
            'n_seeds': len(rs),
            'n_eligible_mean': st.fmean([r['n_eligible'] for r in rs]),
            'median_eps': st.fmean(med) if med else None,
            'median_eps_sd': st.stdev(med) if len(med) > 1 else 0.0,
            'p10_eps': st.fmean([r['p10_eps'] for r in rs if r['p10_eps'] is not None])
            if any(r['p10_eps'] is not None for r in rs) else None,
            'p90_eps': st.fmean([r['p90_eps'] for r in rs if r['p90_eps'] is not None])
            if any(r['p90_eps'] is not None for r in rs) else None,
            'frac_unreachable': st.fmean(fu),
            'frac_unreachable_sd': st.stdev(fu) if len(fu) > 1 else 0.0,
            'frac_eps_below_cheap': st.fmean([r['frac_eps_below_cheap'] for r in rs]),
            'median_suppressed': bool(st.fmean(fu) > SUPPRESS_IF_UNREACHABLE_ABOVE),
            'macro_f1_at_0.5': st.fmean([r['macro_f1_at_0.5'] for r in rs]),
            'roc_auc': st.fmean([r['roc_auc'] for r in rs]),
            'trivial_baseline': rs[0]['trivial_baseline'],
            'n_seeds_pass_rule6': sum(1 for r in rs if r['pass_rule6']),
        })
    cells.sort(key=lambda c: (c['family'], c['architecture'], c['threshold'], c['direction'],
                              c['source'], c['pool'], c['technique'],
                              c['level'] if c['level'] is not None else -1))
    return cells


def pair_reach(rows):
    """d_unreach per (variant-cell, seed) against its own fp32 parent.

    SPEC EXTENSION, 5 Nov 2026 -- see 07_CHANGELOG.md. Spec section 5.3 defined the paired
    comparison on `median_eps` only. The dominant measured effect turned out to live in
    REACHABILITY, not in the median among reachable flows: fp32 DecisionTrees are 88-99.8%
    unreachable on their own network while their ccp-compressed siblings are 0% unreachable, so the
    fp32 median is suppressed and `d_margin` is undefined for exactly the cells where the effect is
    largest.

    `frac_unreachable` is already a primary reported quantity in spec section 5.2; this applies
    section 5.3's pairing logic to it. It needs no median, so it is immune to the sub-population
    problem that forces d_margin exclusions, and it is defined for EVERY pair.

    NEGATIVE d_unreach = compression made MORE flows evadable = compression weakened the model.
    """
    by = {self_key(r): r for r in rows}
    out = []
    for r in rows:
        if r['technique'] in ('fp32_tflite', 'fp32'):
            continue
        p = by.get(parent_key(r))
        if p is None:
            continue
        out.append({
            'variant_id': r['variant_id'], 'family': r['family'],
            'architecture': r['architecture'], 'technique': r['technique'], 'level': r['level'],
            'source': r['source'], 'pool': r['pool'], 'kind': r['kind'],
            'direction': r['direction'], 'threshold': r['threshold'], 'seed': r['seed'],
            'frac_unreachable': r['frac_unreachable'],
            'frac_unreachable_fp32': p['frac_unreachable'],
            'd_unreach': (r['frac_unreachable'] or 0) - (p['frac_unreachable'] or 0),
        })
    return out


def paired_reach_cells(pr):
    """Aggregate d_unreach across seeds, with both floors."""
    g = defaultdict(list)
    for p in pr:
        g[(p['family'], p['architecture'], p['technique'], p['level'],
           p['source'], p['pool'], p['kind'], p['direction'], p['threshold'])].append(p)
    out = []
    for k, ps in g.items():
        d = [p['d_unreach'] for p in ps]
        n = len(d)
        m = st.fmean(d)
        sd = st.stdev(d) if n > 1 else 0.0
        mde = Z * sd * (1 / n) ** 0.5 if n else None
        sdu = sd * SD_UPPER[n] if n in SD_UPPER else None
        mdec = Z * sdu * (1 / n) ** 0.5 if sdu is not None else None
        out.append({
            'family': k[0], 'architecture': k[1], 'technique': k[2], 'level': k[3],
            'source': k[4], 'pool': k[5], 'kind': k[6], 'direction': k[7], 'threshold': k[8],
            'n_seeds': n, 'mean_d_unreach': m, 'sd_d_unreach': sd,
            'mean_frac_unreachable': st.fmean([p['frac_unreachable'] for p in ps]),
            'mean_frac_unreachable_fp32': st.fmean([p['frac_unreachable_fp32'] for p in ps]),
            'mde_cell': mde, 'mde_conservative': mdec,
            'detectable_at_n': bool(mde is not None and mde > 0 and abs(m) > mde),
            'detectable_conservative': bool(mdec is not None and mdec > 0 and abs(m) > mdec),
            'interpretation': ('compression made MORE flows evadable' if m < 0 else
                               'compression made FEWER flows evadable' if m > 0 else 'no change'),
        })
    out.sort(key=lambda c: c['mean_d_unreach'])
    return out


def gap_reach(cells):
    """d_unreach_gap = d_unreach(cross) - d_unreach(same)."""
    by = defaultdict(dict)
    for c in cells:
        by[(c['family'], c['architecture'], c['technique'], c['level'],
            c['source'], c['direction'], c['threshold'])][c['kind']] = c
    out = []
    for key, kinds in by.items():
        if 'same' not in kinds or 'cross' not in kinds:
            continue
        s_, x = kinds['same'], kinds['cross']
        g = x['mean_d_unreach'] - s_['mean_d_unreach']
        mc = None
        if s_['mde_conservative'] is not None and x['mde_conservative'] is not None:
            mc = (s_['mde_conservative'] ** 2 + x['mde_conservative'] ** 2) ** 0.5
        out.append({
            'family': key[0], 'architecture': key[1], 'technique': key[2], 'level': key[3],
            'source': key[4], 'direction': key[5], 'threshold': key[6], 'cross_pool': x['pool'],
            'd_unreach_same': s_['mean_d_unreach'], 'd_unreach_cross': x['mean_d_unreach'],
            'd_unreach_gap': g, 'mde_conservative_combined': mc,
            'detectable_conservative': bool(mc is not None and mc > 0 and abs(g) > mc),
        })
    out.sort(key=lambda c: c['d_unreach_gap'])
    return out


def pair(rows):
    """d_margin per (variant-cell, seed) against its own fp32 parent. Spec section 5.3."""
    by = {self_key(r): r for r in rows}
    paired, excluded = [], []
    for r in rows:
        fp = r['technique'] in ('fp32_tflite', 'fp32')
        if fp:
            continue
        p = by.get(parent_key(r))
        if p is None:
            excluded.append({**{k: r[k] for k in ('variant_id', 'kind', 'direction', 'threshold')},
                             'reason': 'no fp32 parent at this seed/cell'})
            continue
        # spec 5.4: medians over different sub-populations are not comparable
        dfu = abs((r['frac_unreachable'] or 0) - (p['frac_unreachable'] or 0))
        if r['median_eps'] is None or p['median_eps'] is None:
            excluded.append({'variant_id': r['variant_id'], 'kind': r['kind'],
                             'direction': r['direction'], 'threshold': r['threshold'],
                             'reason': 'no reachable flows on one side -- median undefined'})
            continue
        if dfu > REACH_COMPARABLE_TOL:
            excluded.append({'variant_id': r['variant_id'], 'kind': r['kind'],
                             'direction': r['direction'], 'threshold': r['threshold'],
                             'reason': 'non-comparable: frac_unreachable differs by '
                                       '{:.3f} (> {:.2f}) -- the two medians are over different '
                                       'sub-populations'.format(dfu, REACH_COMPARABLE_TOL),
                             'abs_d_frac_unreachable': dfu,
                             'd_frac_unreachable': ((r['frac_unreachable'] or 0)
                                                    - (p['frac_unreachable'] or 0))})
            continue
        paired.append({
            'variant_id': r['variant_id'], 'family': r['family'],
            'architecture': r['architecture'], 'technique': r['technique'], 'level': r['level'],
            'source': r['source'], 'pool': r['pool'], 'kind': r['kind'],
            'direction': r['direction'], 'threshold': r['threshold'], 'seed': r['seed'],
            'median_eps': r['median_eps'], 'median_eps_fp32': p['median_eps'],
            'd_margin': r['median_eps'] - p['median_eps'],
            'frac_unreachable': r['frac_unreachable'],
            'frac_unreachable_fp32': p['frac_unreachable'],
            'd_frac_unreachable': (r['frac_unreachable'] or 0) - (p['frac_unreachable'] or 0),
        })
    return paired, excluded


def paired_cells(paired):
    """Aggregate d_margin across seeds, with both noise floors. Spec sections 5.3 and 5.6."""
    g = defaultdict(list)
    for p in paired:
        g[(p['family'], p['architecture'], p['technique'], p['level'],
           p['source'], p['pool'], p['kind'], p['direction'], p['threshold'])].append(p)
    out = []
    for k, ps in g.items():
        d = [p['d_margin'] for p in ps]
        n = len(d)
        m = st.fmean(d)
        sd = st.stdev(d) if n > 1 else 0.0
        mde = Z * sd * (1 / n) ** 0.5 if n else None
        sdu = sd * SD_UPPER[n] if n in SD_UPPER else None
        mdec = Z * sdu * (1 / n) ** 0.5 if sdu is not None else None
        out.append({
            'family': k[0], 'architecture': k[1], 'technique': k[2], 'level': k[3],
            'source': k[4], 'pool': k[5], 'kind': k[6], 'direction': k[7], 'threshold': k[8],
            'n_seeds': n, 'mean_d_margin': m, 'sd_d_margin': sd,
            'mean_median_eps': st.fmean([p['median_eps'] for p in ps]),
            'mean_median_eps_fp32': st.fmean([p['median_eps_fp32'] for p in ps]),
            'mde_cell': mde, 'mde_conservative': mdec,
            'detectable_at_n': bool(mde is not None and mde > 0 and abs(m) > mde),
            'detectable_conservative': bool(mdec is not None and mdec > 0 and abs(m) > mdec),
            'interpretation': ('compression made evasion CHEAPER' if m < 0 else
                               'compression made evasion more expensive' if m > 0 else 'no change'),
        })
    out.sort(key=lambda c: c['mean_d_margin'])
    return out


def gap(paired_cells_list):
    """d_margin_gap = d_margin(cross) - d_margin(same). Spec section 5.3."""
    by = defaultdict(dict)
    for c in paired_cells_list:
        key = (c['family'], c['architecture'], c['technique'], c['level'],
               c['source'], c['direction'], c['threshold'])
        by[key][c['kind']] = c
    out = []
    for key, kinds in by.items():
        if 'same' not in kinds or 'cross' not in kinds:
            continue
        s, x = kinds['same'], kinds['cross']
        g = x['mean_d_margin'] - s['mean_d_margin']
        # conservative: a difference of two independent means
        mc = None
        if s['mde_conservative'] is not None and x['mde_conservative'] is not None:
            mc = (s['mde_conservative'] ** 2 + x['mde_conservative'] ** 2) ** 0.5
        out.append({
            'family': key[0], 'architecture': key[1], 'technique': key[2], 'level': key[3],
            'source': key[4], 'direction': key[5], 'threshold': key[6],
            'cross_pool': x['pool'],
            'd_margin_same': s['mean_d_margin'], 'd_margin_cross': x['mean_d_margin'],
            'd_margin_gap': g, 'mde_conservative_combined': mc,
            'detectable_conservative': bool(mc is not None and mc > 0 and abs(g) > mc),
            'interpretation': ('compression made evasion disproportionately CHEAPER on the unseen '
                               'network' if g < 0 else
                               'compression made evasion disproportionately more expensive on the '
                               'unseen network' if g > 0 else 'no differential'),
        })
    out.sort(key=lambda c: c['d_margin_gap'])
    return out


def derive_grid(rows):
    """THE PRE-REGISTERED RULE, spec section 6. Executed exactly as written, no judgement."""
    pool = []
    unreach_num = unreach_den = 0
    for r in rows:
        if r['technique'] not in ('fp32_tflite', 'fp32'):
            continue
        if r['direction'] != 'all' or r['threshold'] != 'fixed_0.5':
            continue
        unreach_den += r['n_flows']
        unreach_num += (r['n_flows'] - r['n_reachable'])
        # the per-flow values are needed, so recover them from the record set below
    frac_un = (unreach_num / unreach_den) if unreach_den else 1.0
    return {'pooled_frac_unreachable': frac_un, 'n_pooled_flows': unreach_den}


def derive_grid_full(records):
    """Same rule, but over the raw per-flow eps* values (which only the records carry)."""
    vals = []
    n_tot = n_un = 0
    for r in records:
        if 'eps_star' not in r:
            continue
        if r['technique'] not in ('fp32_tflite', 'fp32'):
            continue
        if r.get('direction') != 'all' or r.get('threshold') != 'fixed_0.5':
            continue
        for e in r['eps_star']:
            n_tot += 1
            if e is None:
                n_un += 1
            else:
                vals.append(e)
    frac_un = (n_un / n_tot) if n_tot else 1.0
    fallback = [0.01, 0.05, 0.1, 0.5, 1.0, 5.0]
    if frac_un > 0.5 or len(vals) < GRID_POINTS:
        return {
            'rule': 'spec section 6 fallback',
            'pooled_n_flows': n_tot, 'pooled_frac_unreachable': frac_un,
            'grid': fallback,
            'expected_null_by_construction': True,
            'why': 'more than 50% of pooled fp32 / all-direction / fixed-0.5 flows are unreachable, '
                   'so the fixed fallback grid applies and the evasion sweep is expected-null by '
                   'construction',
        }
    lo, hi = pct(vals, 0.05), pct(vals, 0.95)
    lo = max(lo, 1e-4)
    if hi <= lo:
        hi = lo * 10
    # 6 log-spaced points, rounded outward to 2 significant figures
    def sig2(x, up):
        if x <= 0:
            return 0.0
        e = math.floor(math.log10(abs(x)))
        f = 10 ** (e - 1)
        return (math.ceil(x / f) if up else math.floor(x / f)) * f
    grid = [lo * (hi / lo) ** (i / (GRID_POINTS - 1)) for i in range(GRID_POINTS)]
    grid = [sig2(grid[0], False)] + [sig2(g, True) for g in grid[1:]]
    # float(repr(round(...))) kills binary-representation tails like 1.7000000000000002 so the
    # published grid reads as the 2-significant-figure values the rule actually specifies.
    grid = [float('{:.6g}'.format(g)) for g in grid]
    return {
        'rule': 'spec section 6: 6 log-spaced points over the 5th-95th percentile of pooled eps* '
                'across fp32 cells, all-direction, fixed-0.5 threshold, rounded outward to 2 s.f.',
        'pooled_n_flows': n_tot, 'pooled_frac_unreachable': frac_un,
        'p05': lo, 'p95': hi,
        'eps_distribution': {'p01': pct(vals, 0.01), 'p05': pct(vals, 0.05),
                             'p10': pct(vals, 0.10), 'p25': pct(vals, 0.25),
                             'p50': pct(vals, 0.50), 'p75': pct(vals, 0.75),
                             'p90': pct(vals, 0.90), 'p95': pct(vals, 0.95),
                             'p99': pct(vals, 0.99), 'n': len(vals)},
        'grid': grid,
        'expected_null_by_construction': False,
    }


def fmt(v, nd=4):
    return '—' if v is None else '{:.{}f}'.format(v, nd)


def md(payload, cells, pcells, gaps, grid, excluded, rcells, rgaps):
    L = ['# Margin analysis — how far into the feasible cone must a flow travel?', '',
         '**Generated by `margin_analyse.py` from `results_margin_records.json` — do not hand-edit.**',
         '', '| | |', '|---|---|',
         '| Spec | `02_MARGIN_SPEC.md` (pre-registered) |',
         '| Threat model | `01_THREAT_MODEL.md` |',
         '| Variants measured | {} of {} |'.format(payload.get('n_variants_complete'),
                                                   payload.get('n_variants_selected')),
         '| Per-flow records | {} |'.format(payload.get('n_records')),
         '| Flows per cell | {} |'.format(payload.get('n_subsample')),
         '| Run complete | {} |'.format(payload.get('complete')),
         '',
         '**The cone:** `{}`, upward only. Budget `{}`, with `SCALE` = {}.'.format(
             ', '.join(payload['cone']['controllable_features']),
             payload['cone'].get('budget_form', 'x -> x*(1+eps)'),
             payload['cone'].get('scale_natural_units')),
         '',
         '⚠️ **`eps*` is the FIRST flip found** by the expansion-plus-bisection of spec §4.2. '
         'Monotonicity of the flip in ε is not assumed, because a quantized or tree model can be '
         'non-monotonic in its score.',
         '',
         '⚠️ **This measurement queries the model. That is not the adversary acting.** It is us '
         'measuring a geometric property; the no-feedback constraint of the threat model binds the '
         '*evasion* experiment, not this one.',
         '', '---', '',
         '## 1. The pre-registered budget grid for the evasion sweep (spec §6)', '',
         '**Rule applied:** {}'.format(grid['rule']), '',
         '| | |', '|---|---|',
         '| Pooled flows (fp32 · `all` · fixed-0.5) | {:,} |'.format(grid['pooled_n_flows']),
         '| Pooled fraction unreachable | **{:.1%}** |'.format(grid['pooled_frac_unreachable']),
         '| Expected-null by construction | **{}** |'.format(
             grid['expected_null_by_construction']),
         '| **Derived grid** | `{}` |'.format(grid['grid']),
         '']
    if 'eps_distribution' in grid:
        d = grid['eps_distribution']
        L += ['**The full pooled ε\\* distribution** — published regardless of outcome, as §6 '
              'requires, so the derivation is checkable and no slice was selected:', '',
              '| p01 | p05 | p10 | p25 | p50 | p75 | p90 | p95 | p99 | n |',
              '|---|---|---|---|---|---|---|---|---|---|',
              '| {} | {} | {} | {} | {} | {} | {} | {} | {} | {:,} |'.format(
                  *[fmt(d[k], 4) for k in ('p01', 'p05', 'p10', 'p25', 'p50', 'p75', 'p90',
                                           'p95', 'p99')], d['n']), '']

    L += ['## 2. Margins by cell — `all` direction, fixed 0.5 threshold', '',
          '`frac_unreachable` is the fraction of flows **no in-cone budget up to ε=100 could '
          'flip**. A median is over reachable flows only and is **suppressed** where the majority '
          'are unreachable, because a median over a minority does not describe the cell.', '',
          '| Family | Arch | Technique | Level | Source | Pool | Kind | n | median ε\\* | p10 | p90 | '
          'unreachable | ≤{} | Rule 6 |'.format(CHEAP_EPS),
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for c in cells:
        if c['direction'] != 'all' or c['threshold'] != 'fixed_0.5':
            continue
        med = '**suppressed**' if c['median_suppressed'] else '**{}**'.format(fmt(c['median_eps']))
        L.append('| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {:.1%} | {:.1%} | {}/{} |'
                 .format(c['family'], c['architecture'], c['technique'],
                         c['level'] if c['level'] is not None else '—', c['source'], c['pool'],
                         c['kind'], c['n_seeds'], med, fmt(c['p10_eps']), fmt(c['p90_eps']),
                         c['frac_unreachable'], c['frac_eps_below_cheap'],
                         c['n_seeds_pass_rule6'], c['n_seeds']))

    est = [c for c in rcells if c['detectable_conservative']]
    weaken = [c for c in est if c['mean_d_unreach'] < 0]
    L += ['', '## 3. Did compression make MORE flows evadable? — paired `d_unreach`', '',
          '*Spec extension, logged in `07_CHANGELOG.md`.* §5.3 defined the paired comparison on '
          '`median_eps` alone, but the dominant effect turned out to live in **reachability**: an '
          'fp32 model can be almost entirely un-evadable while its compressed sibling is entirely '
          'evadable, which suppresses the fp32 median and leaves `d_margin` undefined for exactly '
          'the cells where the effect is largest. `frac_unreachable` is already a §5.2 primary '
          'quantity; this applies the same pairing logic to it. It needs no median, so it is '
          'defined for **every** pair.', '',
          '**Negative `d_unreach` = compression made MORE flows evadable = compression weakened '
          'the model.**', '',
          '| Family | Arch | Technique | Level | Source | Kind | n | fp32 unreach | variant unreach '
          '| **d_unreach** | conservative floor | established |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|']
    for c in rcells:
        if c['direction'] != 'all' or c['threshold'] != 'fixed_0.5':
            continue
        L.append('| {} | {} | {} | {} | {} | {} | {} | {:.1%} | {:.1%} | **{:+.3f}** | {} | {} |'
                 .format(c['family'], c['architecture'], c['technique'],
                         c['level'] if c['level'] is not None else '—', c['source'], c['kind'],
                         c['n_seeds'], c['mean_frac_unreachable_fp32'],
                         c['mean_frac_unreachable'], c['mean_d_unreach'],
                         fmt(c['mde_conservative']),
                         '**yes**' if c['detectable_conservative'] else 'no'))
    L += ['', '**{} of {} reachability cells are established under the conservative floor; {} of '
          'those are weakenings** (compression made more flows evadable).'.format(
              len(est), len(rcells), len(weaken)), '']
    if weaken:
        w = min(weaken, key=lambda c: c['mean_d_unreach'])
        L += ['**Largest weakening:** `{}` {} {} on `{}` ({}-network) — unreachable falls from '
              '**{:.1%} to {:.1%}**, so `d_unreach` = **{:+.3f}** against a conservative floor of '
              '{}. An essentially un-evadable model becomes an evadable one.'.format(
                  w['family'], w['technique'],
                  w['level'] if w['level'] is not None else '', w['source'], w['kind'],
                  w['mean_frac_unreachable_fp32'], w['mean_frac_unreachable'],
                  w['mean_d_unreach'], fmt(w['mde_conservative'])), '']
    L += ['### 3b. The same question on the median, for the cells where it is defined', '',
          '`d_margin = median ε*(compressed) − median ε*(fp32)`, paired at the same seed. '
          '**Negative means compression made evasion cheaper.** Both noise floors are shown; with '
          'n=3 the true sd can be 6.28× the point estimate, so a result clearing only the primary '
          'floor is **suggestive, not established**.', '',
          '| Family | Arch | Technique | Level | Source | Kind | Dir | Thr | n | d_margin | '
          'primary floor | conservative | verdict |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    shown = [c for c in pcells if c['direction'] == 'all' and c['threshold'] == 'fixed_0.5']
    for c in shown:
        v = ('**established**' if c['detectable_conservative'] else
             'suggestive' if c['detectable_at_n'] else 'NULL')
        L.append('| {} | {} | {} | {} | {} | {} | {} | {} | {} | **{:+.4f}** | {} | {} | {} |'
                 .format(c['family'], c['architecture'], c['technique'],
                         c['level'] if c['level'] is not None else '—', c['source'], c['kind'],
                         c['direction'], c['threshold'], c['n_seeds'], c['mean_d_margin'],
                         fmt(c['mde_cell']), fmt(c['mde_conservative']), v))
    n_est = sum(1 for c in pcells if c['detectable_conservative'])
    n_sug = sum(1 for c in pcells if c['detectable_at_n'] and not c['detectable_conservative'])
    L += ['', '**Across all directions and thresholds: {} of {} paired cells are established '
          'under the conservative floor, {} are suggestive only, {} are NULL.**'.format(
              n_est, len(pcells), n_sug, len(pcells) - n_est - n_sug), '']

    L += ['## 4. The project question — `d_margin_gap`', '',
          '`d_margin_gap = d_margin(cross) − d_margin(same)`. **Negative means compression made '
          'evasion disproportionately cheaper on the network the model has never seen** — the '
          'security analogue of this project\'s headline question.', '',
          '| Family | Arch | Technique | Level | Source → cross pool | Dir | d_same | d_cross | '
          '**gap** | conservative floor | established |',
          '|---|---|---|---|---|---|---|---|---|---|---|']
    for c in gaps:
        if c['direction'] != 'all' or c['threshold'] != 'fixed_0.5':
            continue
        L.append('| {} | {} | {} | {} | {} → {} | {} | {:+.4f} | {:+.4f} | **{:+.4f}** | {} | {} |'
                 .format(c['family'], c['architecture'], c['technique'],
                         c['level'] if c['level'] is not None else '—', c['source'],
                         c['cross_pool'], c['direction'], c['d_margin_same'],
                         c['d_margin_cross'], c['d_margin_gap'],
                         fmt(c['mde_conservative_combined']),
                         '**yes**' if c['detectable_conservative'] else 'no'))

    L += ['', '## 4b. The project question on reachability — `d_unreach_gap`', '',
          '`d_unreach_gap = d_unreach(cross) − d_unreach(same)`. **Negative means compression made '
          'disproportionately more flows evadable on the unseen network.**', '',
          '| Family | Arch | Technique | Level | Source → cross | d_same | d_cross | **gap** | '
          'conservative floor | established |',
          '|---|---|---|---|---|---|---|---|---|---|']
    for c in rgaps:
        if c['direction'] != 'all' or c['threshold'] != 'fixed_0.5':
            continue
        L.append('| {} | {} | {} | {} | {} → {} | {:+.3f} | {:+.3f} | **{:+.3f}** | {} | {} |'
                 .format(c['family'], c['architecture'], c['technique'],
                         c['level'] if c['level'] is not None else '—', c['source'],
                         c['cross_pool'], c['d_unreach_same'], c['d_unreach_cross'],
                         c['d_unreach_gap'], fmt(c['mde_conservative_combined']),
                         '**yes**' if c['detectable_conservative'] else 'no'))
    L += ['']

    if excluded:
        by_reason = defaultdict(int)
        for e in excluded:
            by_reason[e['reason'].split(':')[0].split('--')[0].strip()] += 1
        L += ['', '## 5. Pairs excluded as non-comparable (spec §5.4)', '',
              'A `d_margin` between two cells whose `frac_unreachable` differs materially would '
              'difference two medians taken over **different sub-populations**. Those pairs are '
              'excluded rather than averaged.', '',
              '| Reason | Pairs |', '|---|---|']
        for k, v in sorted(by_reason.items(), key=lambda kv: -kv[1]):
            L.append('| {} | {} |'.format(k, v))
        L += ['', '**{} pairs excluded in total.** This is a result, not a gap: it says the '
              'compressed and uncompressed models are not merely shifted but are reachable on '
              'different sets of flows.'.format(len(excluded)), '']
    return '\n'.join(L) + '\n'


def main():
    if not IN.exists():
        raise SystemExit('missing {} -- run margin_driver.py first'.format(IN.name))
    payload = json.loads(IN.read_text())
    recs = payload['records']
    rows = build_percell(recs)
    cells = aggregate(rows)
    paired, excluded = pair(rows)
    pcells = paired_cells(paired)
    gaps = gap(pcells)
    rpaired = pair_reach(rows)
    rcells = paired_reach_cells(rpaired)
    rgaps = gap_reach(rcells)
    grid = derive_grid_full(recs)

    OUT_JSON.write_text(json.dumps({
        'generated_from': IN.name,
        'spec': 'DOCUMENTATION/Security/02_MARGIN_SPEC.md',
        'n_variants_complete': payload.get('n_variants_complete'),
        'n_variants_selected': payload.get('n_variants_selected'),
        'run_complete': payload.get('complete'),
        'n_records': payload.get('n_records'),
        'cone': payload['cone'],
        'policy': {
            'suppress_median_if_unreachable_above': SUPPRESS_IF_UNREACHABLE_ABOVE,
            'reach_comparable_tol': REACH_COMPARABLE_TOL,
            'cheap_eps': CHEAP_EPS, 'Z': Z, 'sd_upper_factors': SD_UPPER,
        },
        'evasion_budget_grid': grid,
        'n_cells': len(cells), 'n_paired_cells': len(pcells), 'n_gap_cells': len(gaps),
        'n_excluded_pairs': len(excluded),
        'cells': cells, 'paired_cells': pcells, 'gap_cells': gaps,
        'reach_paired_cells': rcells, 'reach_gap_cells': rgaps,
        'n_reach_paired_cells': len(rcells),
        'excluded_pairs': excluded, 'per_cell_seed_rows': rows,
    }, indent=1))
    with open(OUT_MD, 'w', encoding='utf-8', newline='\n') as f:
        f.write(md(payload, cells, pcells, gaps, grid, excluded, rcells, rgaps))

    print('{} cells, {} paired cells, {} gap cells, {} excluded pairs'.format(
        len(cells), len(pcells), len(gaps), len(excluded)))
    print('pooled frac_unreachable (fp32/all/0.5): {:.1%}'.format(
        grid['pooled_frac_unreachable']))
    print('derived evasion grid: {}'.format(grid['grid']))
    print('d_margin  established (conservative): {} of {}'.format(
        sum(1 for c in pcells if c['detectable_conservative']), len(pcells)))
    print('d_unreach established (conservative): {} of {}'.format(
        sum(1 for c in rcells if c['detectable_conservative']), len(rcells)))
    if rcells:
        w = min(rcells, key=lambda c: c['mean_d_unreach'])
        print('largest weakening: {} {} {} {} {} -> d_unreach {:+.3f} '
              '(unreach {:.1%} -> {:.1%})'.format(
                  w['family'], w['technique'], w['level'], w['source'], w['kind'],
                  w['mean_d_unreach'], w['mean_frac_unreachable_fp32'],
                  w['mean_frac_unreachable']))
    print('wrote {} and {}'.format(OUT_JSON.name, OUT_MD.name))


if __name__ == '__main__':
    main()
