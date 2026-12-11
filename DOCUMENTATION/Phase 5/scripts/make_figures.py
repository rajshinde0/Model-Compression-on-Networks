"""Generate every figure for the paper and the demo dashboard from the results_*.json that owns it.

No figure is drawn by hand and no number is retyped. Each figure writes its own provenance into
results_figures.json, so a reviewer can trace a plotted point back to the JSON record it came from.

Figures produced, into ../figures/:
  F1   gap vs compression level, one subplot per direction (never averaged across directions --
       Bot-IoT feeds two of them and averaging would double-weight it on the seen side)
  F1b  the point techniques (int8 PTQ / QAT / weight-quant) as grouped bars, since they have no level
  F2   evasion rate vs budget, with non-monotonic curves highlighted and the per-flow UNION shown
       as the attacker-optimal metric the per-budget curve understates
  F3   the three-way trade-off -- bytes saved vs per-flow latency, coloured by verdict

Run:  python make_figures.py
"""
import io
import json
import os
from collections import defaultdict

import matplotlib
matplotlib.use('Agg')          # no display on this machine; must precede pyplot
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.abspath(os.path.join(HERE, '..', '..'))
FIGS = os.path.abspath(os.path.join(HERE, '..', 'figures'))
if not os.path.isdir(FIGS):
    os.makedirs(FIGS)


def load(rel):
    with io.open(os.path.join(DOCS, rel), encoding='utf-8') as f:
        return json.load(f)


P3 = load('Phase 3/scripts/results_phase3_summary.json')
EVR = load('Security/scripts/results_evasion_records.json')
EV = load('Security/scripts/results_evasion_summary.json')
TR = load('Phase 5/scripts/results_tradeoff.json')

PROV = {'generated_by': 'make_figures.py', 'figures': {}}

# a colour per model family/arm, held constant across every figure so the demo reads consistently
COLOUR = {
    ('decision_tree', 'default'): '#c44e52',
    ('keras_mlp', '128,64,32'): '#4c72b0',
    ('keras_mlp', '32,16'): '#55a868',
    ('logistic_regression', 'default'): '#8172b2',
}
NICE = {
    ('decision_tree', 'default'): 'DecisionTree',
    ('keras_mlp', '128,64,32'): 'MLP(128,64,32)',
    ('keras_mlp', '32,16'): 'MLP(32,16)',
    ('logistic_regression', 'default'): 'LogisticRegression',
}
STYLE = {'ccp': '-', 'prune': '-', 'prune_then_int8': '--'}
LEVEL_TECHS = ('ccp', 'prune', 'prune_then_int8')
PARENT_TECHS = ('fp32', 'fp32_tflite')
POINT_TECHS = ('ptq_int8', 'qat_int8', 'wq_int8')

DIRECTIONS = ['Bot-IoT->IoT-23', 'Bot-IoT->TON_IoT',
              'NF-BoT-IoT->NF-ToN-IoT', 'NF-ToN-IoT->NF-CIC2018']


def arm(c):
    return (c['family'], c['architecture'])


# ------------------------------------------------------------------ F1
def fig1():
    """Gap vs compression level, per direction. fp32 parent anchors each curve at level 0."""
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 8.2), sharey=False)
    drawn = []
    for ax, d in zip(axes.ravel(), DIRECTIONS):
        cells = [c for c in P3['cells'] if c['direction'] == d]
        panel = cells[0]['panel']

        # the fp32 parent gap for each arm -- the anchor at level 0
        parent = {}
        for c in cells:
            if c['technique'] in PARENT_TECHS:
                parent[arm(c)] = c['mean_gap_fp32']

        for tech in LEVEL_TECHS:
            by_arm = defaultdict(list)
            for c in cells:
                if c['technique'] == tech:
                    by_arm[arm(c)].append((c['level'], c['mean_gap_variant'],
                                           c['detectable_conservative']))
            for a, pts in sorted(by_arm.items()):
                pts.sort()
                xs = [0.0] + [p[0] for p in pts]
                ys = [parent.get(a, pts[0][1])] + [p[1] for p in pts]
                ax.plot(xs, ys, STYLE[tech], color=COLOUR[a], lw=1.9,
                        marker='o', ms=4.5, alpha=0.92, zorder=3)
                # ring the cells that survive the CONSERVATIVE floor -- the only established ones
                est = [(p[0], p[1]) for p in pts if p[2]]
                if est:
                    ax.scatter([e[0] for e in est], [e[1] for e in est], s=190,
                               facecolors='none', edgecolors='#111', lw=2.0, zorder=5)
                drawn.append({'direction': d, 'arm': list(a), 'technique': tech,
                              'levels': xs, 'gaps': ys, 'n_established': len(est)})

        ax.axhline(0, color='#999', lw=0.8, ls=':', zorder=1)
        ttl = '{}\nPanel {}'.format(d.replace('->', ' → '), panel)
        ax.set_title(ttl, fontsize=10.5,
                     fontweight='bold' if panel == 2 else 'normal',
                     color='#b8860b' if panel == 2 else '#222')
        ax.set_xlabel('compression level  (0 = fp32 parent)', fontsize=9)
        ax.set_ylabel('gap  =  same-network − cross-network  macro-F1', fontsize=9)
        ax.tick_params(labelsize=8.5)
        ax.grid(alpha=0.22, lw=0.6)

    handles = [Line2D([], [], color=COLOUR[a], lw=2, label=NICE[a])
               for a in sorted(COLOUR) if a != ('logistic_regression', 'default')]
    handles += [Line2D([], [], color='#555', lw=2, ls='-', label='prune / ccp_alpha'),
                Line2D([], [], color='#555', lw=2, ls='--', label='prune_then_int8'),
                Line2D([], [], color='none', marker='o', ms=11, markerfacecolor='none',
                       markeredgecolor='#111', markeredgewidth=2,
                       label='established at the CONSERVATIVE floor')]
    fig.legend(handles=handles, loc='lower center', ncol=3, fontsize=9,
               frameon=False, bbox_to_anchor=(0.5, -0.015))
    fig.suptitle('F1 — the generalization gap against compression level, per direction\n'
                 'Never averaged across directions: Bot-IoT feeds two of them, so averaging would '
                 'double-weight it on the same-network side',
                 fontsize=11.5, y=0.985)
    fig.tight_layout(rect=(0, 0.055, 1, 0.93))
    out = os.path.join(FIGS, 'F1_gap_vs_level.png')
    fig.savefig(out, dpi=160)
    plt.close(fig)
    PROV['figures']['F1'] = {
        'file': 'F1_gap_vs_level.png',
        'source': 'Phase 3/scripts/results_phase3_summary.json',
        'n_series': len(drawn),
        'note': 'rings mark cells detectable at the conservative floor',
        'series': drawn,
    }
    return out


# ------------------------------------------------------------------ F1b
def fig1b():
    """The point techniques have no level, so they get bars rather than a sweep."""
    fig, ax = plt.subplots(figsize=(11.5, 4.3))
    groups, labels, colours, hatches = [], [], [], []
    HATCH = {'ptq_int8': '', 'qat_int8': '//', 'wq_int8': 'xx'}
    rows = []
    for d in DIRECTIONS:
        for tech in POINT_TECHS:
            for c in sorted([c for c in P3['cells']
                             if c['direction'] == d and c['technique'] == tech],
                            key=lambda c: arm(c)):
                groups.append(c['mean_d_gap'])
                labels.append((d, NICE[arm(c)], tech))
                colours.append(COLOUR[arm(c)])
                hatches.append(HATCH[tech])
                rows.append({'direction': d, 'arm': list(arm(c)), 'technique': tech,
                             'mean_d_gap': c['mean_d_gap'],
                             'established': bool(c['detectable_conservative'])})

    xs = list(range(len(groups)))
    bars = ax.bar(xs, groups, color=colours, edgecolor='#333', lw=0.6, width=0.78)
    for b, h in zip(bars, hatches):
        b.set_hatch(h)
    ax.axhline(0, color='#333', lw=1.0)

    # ring the bars established at the CONSERVATIVE floor. Every one of them is NEGATIVE:
    # established does NOT mean "established as a penalty", and conflating the two would
    # misreport the headline. See Phase 3's decomposition -- most apparent narrowing is the
    # same-network side degrading or the fixed threshold moving.
    for i, r in enumerate(rows):
        if r['established']:
            ax.scatter([i], [r['mean_d_gap']], s=120, facecolors='none',
                       edgecolors='#111', lw=1.8, zorder=6)

    # direction separators and labels
    per = len(groups) // len(DIRECTIONS)
    for i, d in enumerate(DIRECTIONS):
        if i:
            ax.axvline(i * per - 0.5, color='#bbb', lw=1.0, ls='--')
        ax.text(i * per + per / 2.0 - 0.5, ax.get_ylim()[1] * 0.93,
                d.replace('->', ' → '), ha='center', fontsize=8.6, color='#444')
    ax.set_xticks(xs)
    ax.set_xticklabels([l[1].replace('LogisticRegression', 'LR')
                        .replace('MLP(128,64,32)', 'MLP-big')
                        .replace('MLP(32,16)', 'MLP-small')
                        .replace('DecisionTree', 'DT') for l in labels],
                       rotation=55, ha='right', fontsize=7.6)
    ax.set_ylabel('d_gap   (positive = compression WIDENED the gap)', fontsize=9)
    ax.grid(axis='y', alpha=0.22, lw=0.6)
    n_est = sum(1 for r in rows if r['established'])
    n_pos = sum(1 for r in rows if r['established'] and r['mean_d_gap'] > 0)
    ax.set_title('F1b — the point techniques, which have no compression level\n'
                 '{} of {} are established at the conservative floor (ringed) — and every one of '
                 'them is NEGATIVE.\nNot one widened the gap: there is no surviving '
                 'neural-network evidence for the compression penalty.'.format(n_est, len(rows)),
                 fontsize=10.2, pad=12)
    legend = [Line2D([], [], color='#555', lw=8, label='int8 PTQ'),
              Line2D([], [], color='#555', lw=8, label='int8 QAT  (hatched //)'),
              Line2D([], [], color='#555', lw=8, label='weight-quant int8  (hatched xx)'),
              Line2D([], [], color='none', marker='o', ms=10, markerfacecolor='none',
                     markeredgecolor='#111', markeredgewidth=1.8,
                     label='established at the conservative floor')]
    ax.legend(handles=legend, fontsize=8.0, frameon=False, loc='lower right')
    fig.tight_layout()
    out = os.path.join(FIGS, 'F1b_point_techniques.png')
    fig.savefig(out, dpi=160)
    plt.close(fig)
    # The claim the caption makes is that no point technique widened the gap -- NOT that none is
    # established. Seven of them ARE established; all seven narrowed. Asserting the stronger
    # (and false) claim is what caught this: the first version of this script said "not one is
    # established" and the assertion failed. Logged as mistake #13.
    assert n_pos == 0, \
        'a point technique WIDENED the gap and is established -- the caption is now wrong'
    PROV['figures']['F1b'] = {
        'file': 'F1b_point_techniques.png',
        'source': 'Phase 3/scripts/results_phase3_summary.json',
        'n_bars': len(rows), 'rows': rows,
        'n_established': n_est,
        'n_established_widened': n_pos,
        'caption_claim_checked': 'no point technique is established as having WIDENED the gap; '
                                 '{} are established and all narrowed'.format(n_est),
    }
    return out


# ------------------------------------------------------------------ F2
def fig2():
    """Evasion vs budget. The point of this figure is that the curves are not monotonic."""
    grid = EVR['budget_grid']
    # CURVE DEFINITION MUST MATCH evasion_analyse.py's build_seed_rows() EXACTLY, or this figure
    # will disagree with the published frac_curves_non_monotonic. The published statistic counts
    # one curve per (cell, seed) on the COMBINED 'all' axis only -- not per perturbation axis.
    # Grouping by every axis instead gives 0.435, not 0.399: a different population, and the
    # first version of this script did exactly that. The cross-check at the bottom caught it.
    curves = defaultdict(dict)
    per_axis = defaultdict(dict)
    for r in EVR['records']:
        d = r.get('direction')
        if d is None or r.get('eps') is None or r['eps'] <= 0:
            continue
        cell = (r['family'], r['architecture'], r['technique'], r['level'],
                r['source'], r['pool'], r['kind'], r['threshold'], r['seed'])
        if d == 'all':
            curves[cell][r['eps']] = r['evasion_rate']
        if d in ('dur', 'byt', 'pkt', 'all'):
            per_axis[cell + (d,)][r['eps']] = r['evasion_rate']

    full = {k: v for k, v in curves.items()
            if all(v.get(e) is not None for e in grid)}

    def non_mono(v):
        # same tolerance and direction as build_seed_rows(): monotonic means non-decreasing
        ys = [v[e] for e in grid]
        return not all(ys[i] <= ys[i + 1] + 1e-12 for i in range(len(ys) - 1))

    nm = [k for k in full if non_mono(full[k])]
    mono = [k for k in full if k not in set(nm)]

    # the broader per-axis statistic, kept as clearly-labelled context, never as the headline
    axis_full = {k: v for k, v in per_axis.items()
                 if all(v.get(e) is not None for e in grid)}
    axis_nm = [k for k in axis_full if non_mono(axis_full[k])]

    fig, (axL, axR) = plt.subplots(1, 2, figsize=(12.0, 4.9))

    # LEFT: every curve, faint, non-monotonic ones picked out
    for k in mono:
        axL.plot(grid, [full[k][e] for e in grid], color='#bbbbbb', lw=0.5, alpha=0.30, zorder=1)
    for k in nm:
        axL.plot(grid, [full[k][e] for e in grid], color='#c44e52', lw=0.7, alpha=0.40, zorder=2)
    axL.set_xscale('log')
    axL.set_xticks(grid)
    axL.set_xticklabels([str(g) for g in grid], fontsize=8.5)
    axL.set_xlabel('perturbation budget  ε   (frozen grid, log scale)', fontsize=9)
    axL.set_ylabel('evasion rate', fontsize=9)
    axL.grid(alpha=0.2, lw=0.6)
    axL.set_title('all {:,} complete (cell, seed) curves on the combined axis\n'
                  '{:.1f}% are NON-MONOTONIC (red)'.format(
                      len(full), 100.0 * len(nm) / len(full)), fontsize=10)
    axL.legend(handles=[Line2D([], [], color='#c44e52', lw=1.6, label='non-monotonic'),
                        Line2D([], [], color='#bbbbbb', lw=1.6, label='monotonic')],
               fontsize=8.4, frameon=False, loc='upper left')

    # RIGHT: a handful of the starkest non-monotonic curves, named
    worst = sorted(nm, key=lambda k: -max(
        full[k][grid[i]] - full[k][grid[i + 1]] for i in range(len(grid) - 1)))[:6]
    picked = []
    for i, k in enumerate(worst):
        fam, archi, tech, lvl, src, pool, kind, seed, pdir = k
        ys = [full[k][e] for e in grid]
        lbl = '{} {} {} · {} · {}'.format(
            NICE[(fam, archi)].replace('MLP(128,64,32)', 'MLP-big')
            .replace('MLP(32,16)', 'MLP-small'), tech, lvl or '', kind, pdir)
        axR.plot(grid, ys, marker='o', ms=4.5, lw=1.7, alpha=0.9, label=lbl)
        drop = max(ys[j] - ys[j + 1] for j in range(len(ys) - 1))
        picked.append({'key': [str(x) for x in k], 'rates': ys, 'largest_drop': drop})
    axR.set_xscale('log')
    axR.set_xticks(grid)
    axR.set_xticklabels([str(g) for g in grid], fontsize=8.5)
    axR.set_xlabel('perturbation budget  ε', fontsize=9)
    axR.set_ylabel('evasion rate', fontsize=9)
    axR.grid(alpha=0.2, lw=0.6)
    axR.set_title('the six starkest reversals\nmore perturbation makes the attacker WORSE off',
                  fontsize=10)
    axR.legend(fontsize=6.9, frameon=False, loc='best')

    fig.suptitle('F2 — evasion is not monotonic in the budget, so every per-budget rate is a '
                 'grid-dependent LOWER BOUND\n'
                 'The attacker-optimal metric is the per-flow UNION across budgets; a published '
                 'evasion number without its grid is not reproducible',
                 fontsize=10.8, y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.90))
    out = os.path.join(FIGS, 'F2_evasion_vs_budget.png')
    fig.savefig(out, dpi=160)
    plt.close(fig)

    frac = len(nm) / float(len(full))
    PROV['figures']['F2'] = {
        'file': 'F2_evasion_vs_budget.png',
        'source': 'Security/scripts/results_evasion_records.json',
        'curve_definition': "one curve per (family, architecture, technique, level, source, pool, "
                            "kind, threshold, seed) on direction == 'all' -- matches "
                            "evasion_analyse.py build_seed_rows()",
        'grid': grid, 'n_curves_complete': len(full), 'n_non_monotonic': len(nm),
        'frac_non_monotonic_recomputed': frac,
        'frac_non_monotonic_in_summary': EV['frac_curves_non_monotonic'],
        'context_per_axis': {
            'note': 'the SAME test applied per perturbation axis (dur/byt/pkt/all) rather than '
                    'to the combined axis only. A different population, reported here as '
                    'context and never as the headline.',
            'n_curves': len(axis_full), 'n_non_monotonic': len(axis_nm),
            'frac_non_monotonic': (len(axis_nm) / float(len(axis_full))) if axis_full else None,
        },
        'highlighted': picked,
    }
    return out, frac


# ------------------------------------------------------------------ F3
def fig3():
    """The trade-off: what compression buys on disk against what it costs per flow.

    Log y-axis, deliberately: per-flow ratios run 0.83x to 7.1x, and on a linear axis the single
    7.1x outlier flattens every other point onto the y=1 line. Log also puts "half the latency"
    and "twice the latency" the same distance from 1.0, which is what a ratio deserves.
    """
    VC = {'FREE': '#55a868', 'TRADE-OFF': '#dd8452', 'UNRESOLVED': '#937860',
          'NOT WORTH IT': '#999999', 'BAD TRADE': '#c44e52'}
    fig, ax = plt.subplots(figsize=(10.8, 6.4))
    rows = []
    pts = []
    for r in TR['rows']:
        b = r['cost'].get('bytes_saved')
        lat = r['cost'].get('per_flow_vs_fp32')
        if b is None or lat is None:
            continue
        pts.append((b, lat, r))
        rows.append({'family': r['family'], 'architecture': r['architecture'],
                     'technique': r['technique'], 'level': r['level'],
                     'bytes_saved': b, 'per_flow_vs_fp32': lat, 'verdict': r['verdict']})

    for b, lat, r in pts:
        ax.scatter(b, lat, s=135, color=VC.get(r['verdict'], '#333'),
                   edgecolor='#222', lw=0.9, alpha=0.92, zorder=4)

    ax.set_yscale('log')
    ax.set_xlim(-3500, 38000)
    ax.set_ylim(0.72, 9.5)
    ax.set_yticks([0.8, 1.0, 1.25, 2.0, 3.0, 5.0, 7.0])
    ax.set_yticklabels(['0.8×', '1.0× (fp32)', '1.25×', '2×', '3×', '5×', '7×'], fontsize=9)
    # a log axis draws its own minor ticks (2x10^0, 4x10^0 ...) which collide with the labels above
    ax.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())

    # the only two reference lines that mean anything: no change in size, no change in latency
    ax.axhline(1.0, color='#333', lw=1.1, zorder=2)
    ax.axvline(0.0, color='#333', lw=1.1, zorder=2)
    ax.axhspan(1.10, 9.0, color='#c44e52', alpha=0.07, zorder=0)
    ax.axhspan(0.72, 1.0, color='#55a868', alpha=0.06, zorder=0)

    # Label only points that stand alone. Two dense clusters -- the pruning pile on the origin and
    # the small-model int8s just right of it -- get ONE group annotation each with a leader line,
    # because eight overlapping labels communicate less than one sentence.
    def big(r):
        return r['architecture'] == '128,64,32'

    for b, lat, r in pts:
        named = (r['technique'] in ('ptq_int8', 'qat_int8') and big(r)) \
            or r['technique'] in ('ptq_int8_io', 'ccp')
        if not named:
            continue
        tag = r['technique'] + ('' if r['level'] is None else ' {}'.format(r['level']))
        if r['technique'] == 'ptq_int8_io':
            tag += '  [{}]'.format('big' if big(r) else 'small')
        above = lat < 1.02
        ax.annotate(tag, (b, lat), fontsize=7.8, ha='center',
                    xytext=(0, 12 if above else -18), textcoords='offset points',
                    color='#222', zorder=7)

    # ONLY plain 'prune' sits on the origin. prune_then_int8 saves whatever the int8 step saves,
    # which is the point: it saves EXACTLY what ptq_int8 alone saves, so the pruning contributes
    # nothing. Lumping the two together (an earlier version of this script did) both miscounts
    # the cluster and anchors the arrow at a meaningless average.
    prune_pts = [(b, lat) for b, lat, r in pts if r['technique'] == 'prune']
    assert all(abs(b) < 1e-9 for b, _ in prune_pts), \
        'a plain-prune variant saved bytes -- the annotation is now wrong'
    if prune_pts:
        ax.annotate('all {} plain-pruning variants sit here —\n'
                    'exactly 0 bytes saved, latency within noise'.format(len(prune_pts)),
                    xy=(0.0, 1.0), xytext=(2600, 2.6), fontsize=8.6, color='#555', ha='left',
                    arrowprops=dict(arrowstyle='->', color='#999', lw=1.0,
                                    connectionstyle='arc3,rad=0.15'), zorder=7)

    # and the sharper point: prune_then_int8 saves identically to ptq_int8 alone
    pti = {(r['architecture']): b for b, lat, r in pts if r['technique'] == 'prune_then_int8'}
    pq = {(r['architecture']): b for b, lat, r in pts if r['technique'] == 'ptq_int8'}
    same = [a for a in pq if a in pti and abs(pti[a] - pq[a]) < 1e-9]
    if len(same) == len(pq):
        ax.annotate('prune_then_int8 saves EXACTLY what int8 alone saves\n'
                    'on both architectures — the pruning step adds nothing',
                    xy=(pq.get('128,64,32', 28105), 0.836), xytext=(15200, 1.42),
                    fontsize=8.6, color='#555', ha='left',
                    arrowprops=dict(arrowstyle='->', color='#999', lw=1.0,
                                    connectionstyle='arc3,rad=0.2'), zorder=7)

    small = [(b, lat) for b, lat, r in pts
             if r['technique'] in ('ptq_int8', 'qat_int8', 'ptq_int8_io', 'wq_int8') and not big(r)]
    if small:
        lo, hi = min(x for x, _ in small), max(x for x, _ in small)
        ax.annotate('int8 on the small model and on LogisticRegression —\n'
                    '{:,.0f} to {:,.0f} B, and LR\'s file gets BIGGER'.format(lo, hi),
                    xy=(600, 0.985), xytext=(3000, 0.762), fontsize=8.6, color='#555', ha='left',
                    arrowprops=dict(arrowstyle='->', color='#999', lw=1.0,
                                    connectionstyle='arc3,rad=-0.25'), zorder=7)

    ax.text(-3100, 4.2, 'slower', fontsize=10, color='#8b2b30', style='italic', rotation=90)
    ax.text(-3100, 0.80, 'faster', fontsize=10, color='#2f6b43', style='italic', rotation=90)
    ax.set_xlabel('bytes saved on disk vs the fp32 parent   '
                  '(negative = the file got BIGGER)', fontsize=9.5)
    ax.set_ylabel('per-flow latency ÷ fp32   (log scale)', fontsize=9.5)
    ax.grid(alpha=0.2, lw=0.6, which='major')
    ax.set_title('F3 — what compression buys against what it costs\n'
                 'Pruning sits on the origin and changes nothing. The largest byte saving '
                 '(int8-I/O) carries the worst latency.', fontsize=11, pad=12)
    present = [v for v in ['FREE', 'TRADE-OFF', 'UNRESOLVED', 'NOT WORTH IT', 'BAD TRADE']
               if any(r['verdict'] == v for r in rows)]
    ax.legend(handles=[Line2D([], [], marker='o', ms=9, color='none',
                              markerfacecolor=VC[v], markeredgecolor='#222', label=v)
                       for v in present], fontsize=8.8, frameon=True, framealpha=0.95,
              loc='upper center', bbox_to_anchor=(0.62, 0.99), ncol=2)
    fig.tight_layout()
    out = os.path.join(FIGS, 'F3_tradeoff_scatter.png')
    fig.savefig(out, dpi=160)
    plt.close(fig)
    PROV['figures']['F3'] = {
        'file': 'F3_tradeoff_scatter.png',
        'source': 'Phase 5/scripts/results_tradeoff.json',
        'y_scale': 'log -- a single 7.1x outlier flattens a linear axis',
        'n_points': len(rows), 'points': rows,
    }
    return out


# ------------------------------------------------------------------ main
if __name__ == '__main__':
    print('writing figures into {}'.format(FIGS))
    print('  ' + fig1())
    print('  ' + fig1b())
    f2, frac = fig2()
    print('  ' + f2)
    print('  ' + fig3())

    # the non-monotonic fraction is the one figure recomputed from records rather than reused:
    # it must agree with the published summary, or one of the two is wrong
    pub = EV['frac_curves_non_monotonic']
    delta = abs(frac - pub)
    print('\nnon-monotonic fraction  recomputed {:.6f}  vs published {:.6f}  delta {:.2e}'.format(
        frac, pub, delta))
    PROV['non_monotonic_crosscheck'] = {
        'recomputed': frac, 'published': pub, 'delta': delta, 'agrees': delta < 0.005}
    if delta >= 0.005:
        print('  WARNING: disagrees with results_evasion_summary.json by more than 0.005 -- '
              'investigate before using this figure')

    with io.open(os.path.join(HERE, 'results_figures.json'), 'w', encoding='utf-8') as f:
        f.write(json.dumps(PROV, indent=1, ensure_ascii=False))
    print('provenance -> results_figures.json')
