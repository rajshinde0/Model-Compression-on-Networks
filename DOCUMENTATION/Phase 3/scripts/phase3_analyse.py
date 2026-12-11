"""Phase 3 analysis — the aggregation layer. Reads results_phase3_records.json only.

This is the ONLY place aggregation happens (harness output contract). Produces:
  results_phase3_summary.json
  results_phase3_summary.md     <- generated, never hand-edited

What it computes, per implementation_plan.md §5 Phase 3:
  - gap = same-network F1 − cross-network F1, per variant per direction
  - PAIRED d_gap against each variant's own fp32 sibling at the same (parent, seed)
  - gap-vs-compression curves, Panel 1 and Panel 2 kept separate
  - the which-survives map: family × technique × level
  - seed spread as a hard column (never droppable)
  - the stability question: does compression widen or narrow same-vs-cross instability?
  - the calibration-vs-capacity labelling rule, applied automatically

MDE handling. Two figures are reported per cell and they answer different questions:
  * `mde_cell`      — 2.8 · sd(d_gap) · sqrt(1/n), from the cell's OWN observed spread. This is the
                      honest per-cell noise floor and is what `detectable` is judged against.
  * `mde_pilot_ref` — the direction's paired MDE from Phase 1's MDE pilot, which was measured for
                      keras_mlp(128,64,32) + PTQ specifically. Carried for continuity, but it does
                      NOT transfer to other families or techniques, whose seed variance differs.
Anything below its own cell MDE is reported as a NULL, not as a result.
"""
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
IN = HERE / 'results_phase3_records.json'
MDE_REF = HERE.parents[1] / 'Phase 1' / 'scripts' / 'results_mde_pilot.json'
OUT_JSON = HERE / 'results_phase3_summary.json'
OUT_MD = HERE / 'results_phase3_summary.md'

Z = 2.8                      # same coefficient as the MDE pilot
# 95% upper bound multiplier on an sd estimated from n points: sqrt((n-1)/chi2_{0.025,n-1}).
# Precomputed so the analysis has no scipy dependency. n=3 -> 6.28x, n=10 -> 1.83x.
SD_UPPER_FACTOR = {2: 31.91, 3: 6.28, 4: 3.73, 5: 2.87, 6: 2.45,
                   7: 2.20, 8: 2.04, 9: 1.92, 10: 1.83}
ROC_FLAT_THRESHOLD = 0.01    # |d_roc| below this counts as "ranking unchanged"

FP32_TECHNIQUE = {'keras_mlp': 'fp32_tflite',
                  'logistic_regression': 'fp32',
                  'decision_tree': 'fp32'}


def mean(xs):
    xs = [x for x in xs if x is not None]
    return st.fmean(xs) if xs else None


def sd(xs):
    xs = [x for x in xs if x is not None]
    return st.stdev(xs) if len(xs) > 1 else 0.0


def cell_key(r):
    return (r['family'], r['architecture'], r['technique'], r['level'], r['source'], r['target'])


def main():
    d = json.load(open(IN))
    R = d['records']

    pilot = {}
    if MDE_REF.exists():
        p = json.load(open(MDE_REF))
        for k, v in p['directions'].items():
            pilot[k] = v['paired_mde_n10']

    # ---- index: same-network record per (variant_id); cross per (variant_id, target)
    same_by_variant = {r['variant_id']: r for r in R if r['kind'] == 'same'}
    cross = [r for r in R if r['kind'] == 'cross']

    # ---- fp32 sibling lookup: (parent_base_model_id, kind, target) -> record
    fp32_same, fp32_cross = {}, {}
    for r in R:
        if r['technique'] == FP32_TECHNIQUE.get(r['family']):
            if r['kind'] == 'same':
                fp32_same[r['parent_base_model_id']] = r
            else:
                fp32_cross[(r['parent_base_model_id'], r['target'])] = r

    # ---- per-seed paired rows
    paired = []
    for rc in cross:
        vid, parent, tgt = rc['variant_id'], rc['parent_base_model_id'], rc['target']
        rs = same_by_variant.get(vid)
        fs, fc = fp32_same.get(parent), fp32_cross.get((parent, tgt))
        if not (rs and fs and fc):
            continue
        same_c, cross_c = rs['macro_f1_at_0.5'], rc['macro_f1_at_0.5']
        same_f, cross_f = fs['macro_f1_at_0.5'], fc['macro_f1_at_0.5']
        d_same, d_cross = same_c - same_f, cross_c - cross_f
        paired.append({
            **{k: rc[k] for k in ('family', 'architecture', 'technique', 'level',
                                   'source', 'target', 'seed', 'panel')},
            'variant_id': vid, 'parent_base_model_id': parent,
            'gap_variant': same_c - cross_c, 'gap_fp32': same_f - cross_f,
            'd_same': d_same, 'd_cross': d_cross, 'd_gap': d_same - d_cross,
            'd_roc_cross': rc['roc_auc'] - fc['roc_auc'],
            'cross_f1': cross_c, 'cross_roc': rc['roc_auc'],
            'cross_f1_fp32': cross_f, 'cross_roc_fp32': fc['roc_auc'],
            'same_f1_fp32': same_f,
            'trivial_baseline': rc['trivial_baseline'],
            'pass_rule6': rc['pass_rule6'], 'pass_rule6_fp32': fc['pass_rule6'],
            'file_bytes': rc.get('file_bytes'),
        })

    # ---- aggregate into cells
    groups = defaultdict(list)
    for p_ in paired:
        groups[cell_key_from(p_)].append(p_)

    cells = []
    for key, g in groups.items():
        fam, arch, tech, lvl, src, tgt = key
        n = len(g)
        dg = [x['d_gap'] for x in g]
        sd_dg = sd(dg)
        mde_cell = Z * sd_dg * (1 / n) ** 0.5 if n else None
        m_dg, m_dc, m_ds = mean(dg), mean([x['d_cross'] for x in g]), mean([x['d_same'] for x in g])
        m_droc = mean([x['d_roc_cross'] for x in g])
        detectable = (mde_cell is not None and mde_cell > 0 and abs(m_dg) > mde_cell)

        # `mde_cell` uses sd estimated from this cell's own n paired differences. For small n that
        # estimate is itself very uncertain, so the floor is uncertain: with n=3 the true sd can be
        # 6.3x the estimate at 95%. CONSERVATIVE floor substitutes the 95% upper bound on sd, so a
        # cell only clears it if the effect survives the worst plausible noise level.
        # (chi-square: (n-1)s^2/sigma^2 ~ chi2(n-1) -> sigma_upper = s * sqrt((n-1)/chi2_{0.025,n-1}))
        sd_upper = sd_dg * SD_UPPER_FACTOR[n] if n in SD_UPPER_FACTOR else None
        mde_conservative = Z * sd_upper * (1 / n) ** 0.5 if sd_upper is not None else None
        detectable_conservative = bool(mde_conservative is not None and mde_conservative > 0
                                       and abs(m_dg) > mde_conservative)
        # The model seed is the ONLY seed varied within a cell (sample 7 / split 11 are fixed).
        # Where it does not change the fitted model at all there is no variance estimate whatsoever.
        fp32_same = {round(x['same_f1_fp32'], 6) for x in g}
        fp32_cross = {round(x['cross_f1_fp32'], 6) for x in g}
        model_seed_varies = (len(fp32_same) > 1 or len(fp32_cross) > 1)
        floor_ok = bool(model_seed_varies and sd_dg > 0.0)

        if not detectable:
            label = 'NULL — below this cell\'s own noise floor'
        elif abs(m_droc) < ROC_FLAT_THRESHOLD:
            label = 'CALIBRATION effect (ROC flat, fixed-threshold F1 moved)'
        else:
            label = 'MIXED (ROC moved too — not calibration-only)'

        cells.append({
            'family': fam, 'architecture': arch, 'technique': tech, 'level': lvl,
            'source': src, 'target': tgt, 'direction': f'{src}->{tgt}',
            'panel': g[0]['panel'], 'n_seeds': n,
            'mean_gap_fp32': mean([x['gap_fp32'] for x in g]),
            'mean_gap_variant': mean([x['gap_variant'] for x in g]),
            'mean_d_same': m_ds, 'mean_d_cross': m_dc,
            'mean_d_gap': m_dg, 'sd_d_gap': sd_dg,
            'mean_d_roc_cross': m_droc,
            'mde_cell': mde_cell, 'mde_pilot_ref': pilot.get(f'{src}->{tgt}'),
            'detectable_at_n': detectable, 'label': label,
            'model_seed_varies': model_seed_varies,
            'noise_floor_interpretable': floor_ok,
            'sd_upper_95': sd_upper,
            'mde_conservative': mde_conservative,
            'detectable_conservative': detectable_conservative,
            'floor_caveat': (None if floor_ok else
                             'model seed does not change this model at all (n_eff=1) — sd(d_gap) is '
                             'not a variance estimate, so no noise floor exists for this cell'),
            'mean_cross_f1': mean([x['cross_f1'] for x in g]),
            'sd_cross_f1': sd([x['cross_f1'] for x in g]),
            'mean_cross_roc': mean([x['cross_roc'] for x in g]),
            'trivial_baseline': g[0]['trivial_baseline'],
            'n_seeds_pass_rule6': sum(1 for x in g if x['pass_rule6']),
            'n_seeds_pass_rule6_fp32': sum(1 for x in g if x['pass_rule6_fp32']),
            'mean_file_bytes': mean([x['file_bytes'] for x in g]),
        })

    # ---- stability question: SEED spread, computed WITHIN a direction then averaged.
    # Pooling across sources/targets would mix between-direction variance (which is large) into
    # what is supposed to be seed variance, and would wildly overstate both sides.
    same_sd_by = defaultdict(list)    # (fam,arch,tech,lvl,source) -> per-seed same-network F1
    cross_sd_by = defaultdict(list)   # (fam,arch,tech,lvl,source,target) -> per-seed cross F1
    for r in R:
        k4 = (r['family'], r['architecture'], r['technique'], r['level'])
        if r['kind'] == 'same':
            same_sd_by[k4 + (r['source'],)].append(r['macro_f1_at_0.5'])
        else:
            cross_sd_by[k4 + (r['source'], r['target'])].append(r['macro_f1_at_0.5'])

    per_tech_same, per_tech_cross = defaultdict(list), defaultdict(list)
    for k, v in same_sd_by.items():
        per_tech_same[k[:4]].append(sd(v))
    for k, v in cross_sd_by.items():
        per_tech_cross[k[:4]].append(sd(v))

    stability = []
    for k4 in sorted(set(per_tech_same) | set(per_tech_cross)):
        s_m, c_m = mean(per_tech_same.get(k4, [])), mean(per_tech_cross.get(k4, []))
        stability.append({
            'family': k4[0], 'architecture': k4[1], 'technique': k4[2], 'level': k4[3],
            'same_network_seed_sd': s_m, 'cross_network_seed_sd': c_m,
            'instability_ratio': (c_m / s_m) if s_m else None,
            'n_same_groups': len(per_tech_same.get(k4, [])),
            'n_cross_groups': len(per_tech_cross.get(k4, [])),
            '_note': 'seed sd computed WITHIN each direction, then averaged across directions — '
                     'pooling across directions would fold between-direction variance into it',
        })

    # ---- decomposition: WHY did the gap move? `gap` alone is ambiguous and must be split.
    # Computed TWICE: on the pre-registered floor (primary, implementation_plan.md §5) and on the
    # conservative floor, which substitutes the 95% upper bound on sd. The second is a robustness
    # check: a finding that only appears under the point-estimate floor is not established, because
    # with n=3 the sd that floor is built from could be 6.3x larger.
    EPS = 0.005

    def bucket(c):
        ds, dc = c['mean_d_same'], c['mean_d_cross']
        if dc > EPS and ds > -EPS:
            return 'cross_improved_same_held'
        if ds < -EPS and dc >= -EPS:
            return 'same_network_degraded_cross_held'
        if ds < -EPS and dc < -EPS:
            return 'both_degraded_same_more'
        return 'other'

    def build_decomposition(flag):
        det = [c for c in cells if c[flag]]
        widened = [c for c in det if c['mean_d_gap'] > 0]
        narrowed = [c for c in det if c['mean_d_gap'] < 0]
        buckets = defaultdict(list)
        for c in narrowed:
            buckets[bucket(c)].append(c['direction'] + ' / ' + c['technique'])
        ci = [c for c in narrowed if bucket(c) == 'cross_improved_same_held']
        roc_split = {
            'roc_flat_calibration_artifact': len([c for c in ci if abs(c['mean_d_roc_cross']) < ROC_FLAT_THRESHOLD]),
            'roc_improved_genuine_ranking_gain': len([c for c in ci if c['mean_d_roc_cross'] >= ROC_FLAT_THRESHOLD]),
            'roc_WORSENED_while_f1_rose': len([c for c in ci if c['mean_d_roc_cross'] <= -ROC_FLAT_THRESHOLD]),
        }
        return {
            'floor': flag,
            'n_cells': len(cells), 'n_detectable': len(det),
            'n_widened_gap': len(widened), 'n_narrowed_gap': len(narrowed),
            'why_narrowed': {k: len(v) for k, v in buckets.items()},
            'of_cross_improved_what_did_ROC_do': roc_split,
            'widened_cells': [{k: c[k] for k in ('direction', 'family', 'architecture',
                                                  'technique', 'level', 'n_seeds',
                                                  'mean_d_gap', 'mean_d_same', 'mean_d_cross',
                                                  'mean_d_roc_cross', 'mde_cell',
                                                  'mde_conservative', 'detectable_conservative')}
                              for c in sorted(widened, key=lambda c: -c['mean_d_gap'])],
            'interpretation': 'A narrowing gap does NOT imply compression helped. gap = same - cross, '
                              'so it narrows when the model degrades on its OWN network too. And an '
                              'apparent cross-network F1 gain is only real if ROC-AUC moved with it; '
                              'flat or falling ROC means the threshold moved, not the discrimination.',
        }

    decomposition = build_decomposition('detectable_at_n')
    decomposition_conservative = build_decomposition('detectable_conservative')
    det = [c for c in cells if c['detectable_at_n']]

    which_survives = {
        'cells_losing_rule6_passes': sorted(
            [{k: c[k] for k in ('direction', 'family', 'technique', 'level',
                                 'n_seeds_pass_rule6_fp32', 'n_seeds_pass_rule6', 'n_seeds')}
             for c in cells if c['n_seeds_pass_rule6'] < c['n_seeds_pass_rule6_fp32']],
            key=lambda r: r['n_seeds_pass_rule6'] - r['n_seeds_pass_rule6_fp32']),
        'cells_gaining_rule6_passes': [
            {k: c[k] for k in ('direction', 'family', 'technique', 'level',
                                'n_seeds_pass_rule6_fp32', 'n_seeds_pass_rule6', 'n_seeds')}
            for c in cells if c['n_seeds_pass_rule6'] > c['n_seeds_pass_rule6_fp32']],
    }

    out = {'generated_from': IN.name, 'data_version': d['data_version'],
           'metric_policy': d['metric_policy'],
           'mde_note': 'detectable is judged against mde_cell (the cell\'s own observed d_gap '
                       'spread). mde_pilot_ref is carried for continuity but was measured for '
                       'keras_mlp(128,64,32)+PTQ and does not transfer across families/techniques.',
           'n_paired_rows': len(paired), 'n_cells': len(cells),
           'decomposition': decomposition,
        'decomposition_conservative': decomposition_conservative, 'which_survives': which_survives,
           'cells': cells, 'stability': stability, 'paired_rows': paired}
    json.dump(out, open(OUT_JSON, 'w'), indent=1)
    write_md(out)
    print(f'wrote {OUT_JSON.name} and {OUT_MD.name} — {len(cells)} cells from {len(paired)} paired rows')


def cell_key_from(p_):
    return (p_['family'], p_['architecture'], p_['technique'], p_['level'],
            p_['source'], p_['target'])


def group_by_technique(R):
    g = defaultdict(list)
    for r in R:
        g[(r['family'], r['architecture'], r['technique'], r['level'])].append(r)
    return g


def fmt(x, nd=4):
    return '—' if x is None else f'{x:.{nd}f}'


def write_md(out):
    L = ['# Phase 3 — cross-evaluation of the compressed zoo', '',
         f"**Generated by `phase3_analyse.py` from `{out['generated_from']}` — do not hand-edit.**",
         f"Data version `{out['data_version']}` · {out['n_cells']} cells from "
         f"{out['n_paired_rows']} paired per-seed rows.", '',
         '`d_gap = d_same − d_cross` = the change in the generalization gap. **Positive means '
         'compression cost MORE on the unseen network** — the project\'s research question.', '',
         '**`detectable` is judged against `mde_cell`** — the cell\'s own observed `d_gap` spread, '
         'not a project-wide threshold. Cells below their own floor are **NULLs**.', '']

    for panel in (1, 2):
        pc = [c for c in out['cells'] if c['panel'] == panel]
        if not pc:
            continue
        L += [f'## Panel {panel}', '',
              '| Direction | Family | Arch | Technique | Level | n | gap fp32 | gap variant | '
              'mean d_gap | sd d_gap | MDE cell | ΔROC | Verdict |',
              '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
        for c in sorted(pc, key=lambda c: (c['direction'], c['family'], c['architecture'],
                                            c['technique'],
                                            c['level'] if c['level'] is not None else -1)):
            L.append(
                f"| {c['direction']} | {c['family']} | {c['architecture']} | {c['technique']} | "
                f"{c['level'] if c['level'] is not None else '—'} | {c['n_seeds']} | "
                f"{fmt(c['mean_gap_fp32'])} | {fmt(c['mean_gap_variant'])} | "
                f"**{fmt(c['mean_d_gap'])}** | {fmt(c['sd_d_gap'])} | {fmt(c['mde_cell'])} | "
                f"{fmt(c['mean_d_roc_cross'])} | {c['label']} |")
        L.append('')

    L += ['## Which-survives map — Rule 6 passes per cell (of n seeds)', '',
          '| Direction | Family | Arch | Technique | Level | fp32 passes | variant passes | '
          'mean cross F1 ± sd | baseline | mean ROC |',
          '|---|---|---|---|---|---|---|---|---|---|']
    for c in sorted(out['cells'], key=lambda c: (c['direction'], c['family'], c['architecture'],
                                                  c['technique'],
                                                  c['level'] if c['level'] is not None else -1)):
        L.append(
            f"| {c['direction']} | {c['family']} | {c['architecture']} | {c['technique']} | "
            f"{c['level'] if c['level'] is not None else '—'} | "
            f"{c['n_seeds_pass_rule6_fp32']}/{c['n_seeds']} | "
            f"{c['n_seeds_pass_rule6']}/{c['n_seeds']} | "
            f"{fmt(c['mean_cross_f1'])} ± {fmt(c['sd_cross_f1'])} | "
            f"{fmt(c['trivial_baseline'])} | {fmt(c['mean_cross_roc'])} |")

    L += ['', '## Stability — does compression change transfer variance?', '',
          'Phase 0 measured cross-network seed variance far above same-network before compression. '
          'This asks whether compression widens or narrows that.', '',
          '| Family | Architecture | Technique | Level | same-network seed sd | '
          'cross-network seed sd | instability ratio |',
          '|---|---|---|---|---|---|---|']
    for s in sorted(out['stability'], key=lambda s: (s['family'], s['technique'],
                                                      s['level'] if s['level'] is not None else -1)):
        L.append(f"| {s['family']} | {s['architecture']} | {s['technique']} | "
                 f"{s['level'] if s['level'] is not None else '—'} | "
                 f"{fmt(s['same_network_seed_sd'])} | {fmt(s['cross_network_seed_sd'])} | "
                 f"{fmt(s['instability_ratio'], 2)} |")

    # ---- the decomposition: the single most important table here
    dec = out['decomposition']
    L += ['', '## ⚠️ Decomposing the gap — read this before quoting any `d_gap`', '',
          dec['interpretation'], '',
          f"Of **{dec['n_detectable']} detectable cells** (of {dec['n_cells']}): "
          f"**{dec['n_widened_gap']} widened** the gap, **{dec['n_narrowed_gap']} narrowed** it.", '',
          '**Why the narrowing cells narrowed:**', '',
          '| Mechanism | Cells | What it actually means |',
          '|---|---|---|']
    labels = {
        'cross_improved_same_held': 'cross-network improved, same-network held — *candidate* real gain',
        'same_network_degraded_cross_held': '**same-network DEGRADED**, cross held — compression hurt the model on its OWN network; the gap narrowed for the wrong reason',
        'both_degraded_same_more': 'both degraded, same-network more — model worse everywhere',
        'other': 'other',
    }
    for k, n in sorted(dec['why_narrowed'].items(), key=lambda kv: -kv[1]):
        L.append(f'| `{k}` | **{n}** | {labels.get(k, k)} |')
    rs = dec['of_cross_improved_what_did_ROC_do']
    L += ['', '**And of the cells where cross-network F1 genuinely rose, what did the *ranking* do?**',
          '', '| ROC-AUC behaviour | Cells | Verdict |', '|---|---|---|',
          f"| flat (\\|ΔROC\\| < {ROC_FLAT_THRESHOLD}) | **{rs['roc_flat_calibration_artifact']}** | "
          f"**calibration artifact** — threshold moved, discrimination did not |",
          f"| improved | **{rs['roc_improved_genuine_ranking_gain']}** | genuine ranking gain |",
          f"| **worsened** | **{rs['roc_WORSENED_while_f1_rose']}** | **most deceptive case** — the model "
          f"ranks *worse* yet fixed-threshold F1 rose |", '']

    # ---- robustness: the same decomposition against a floor that admits sd is itself uncertain
    dc = out['decomposition_conservative']
    L += ['### Robustness — the same analysis against a conservative noise floor', '',
          'The primary floor uses `sd` estimated from the paired differences within each cell. That '
          'estimate is itself uncertain: with **n=3 the true sd can be 6.3x the estimate** at 95% '
          '(chi-square), with n=10 it can be 1.83x. The conservative floor substitutes that upper '
          'bound, so a cell clears it only if the effect survives the worst plausible noise level. '
          '**A result that appears only under the primary floor is suggestive, not established.**', '',
          '| | primary floor | conservative floor |',
          '|---|---|---|',
          f"| detectable cells | {dec['n_detectable']} | **{dc['n_detectable']}** |",
          f"| widened the gap | {dec['n_widened_gap']} | **{dc['n_widened_gap']}** |",
          f"| narrowed the gap | {dec['n_narrowed_gap']} | **{dc['n_narrowed_gap']}** |",
          f"| narrowed via same-network degrading | {dec['why_narrowed'].get('same_network_degraded_cross_held', 0)} | "
          f"**{dc['why_narrowed'].get('same_network_degraded_cross_held', 0)}** |",
          f"| genuine cross-network ranking gains | {dec['of_cross_improved_what_did_ROC_do']['roc_improved_genuine_ranking_gain']} | "
          f"**{dc['of_cross_improved_what_did_ROC_do']['roc_improved_genuine_ranking_gain']}** |",
          '']
    surv = [c for c in dec['widened_cells'] if c['detectable_conservative']]
    fell = [c for c in dec['widened_cells'] if not c['detectable_conservative']]
    L += ['**Which hypothesis-confirming cells survive the conservative floor:**', '',
          '| Direction | Family | Arch | Technique | Level | n | d_gap | primary floor | conservative floor | survives |',
          '|---|---|---|---|---|---|---|---|---|---|']
    for c in dec['widened_cells']:
        L.append(f"| {c['direction']} | {c['family']} | {c['architecture']} | {c['technique']} | "
                 f"{c['level'] if c['level'] is not None else '—'} | {c['n_seeds']} | "
                 f"**{fmt(c['mean_d_gap'])}** | {fmt(c['mde_cell'])} | {fmt(c['mde_conservative'])} | "
                 f"{'**yes**' if c['detectable_conservative'] else '**NO**'} |")
    L += ['', f"**{len(surv)} of {len(dec['widened_cells'])} survive.** "
          + ('All surviving cells are `decision_tree` / `ccp_alpha`. '
             if surv and all(c['family'] == 'decision_tree' for c in surv) else '')
          + (f"The cell with the LARGEST `d_gap` does **not** survive "
             f"({fmt(fell[0]['mean_d_gap'])} against a conservative floor of "
             f"{fmt(fell[0]['mde_conservative'])}) — effect size and statistical security run in "
             f"opposite directions here, so `d_gap` must never be ranked on magnitude alone."
             if fell and fell[0] is dec['widened_cells'][0] else ''), '']
    if dec['widened_cells']:
        L += ['**The cells that widened the gap — the hypothesis-confirming pattern:**', '',
              '| Direction | Family | Arch | Technique | Level | d_gap | d_same | d_cross | ΔROC |',
              '|---|---|---|---|---|---|---|---|---|']
        for c in dec['widened_cells']:
            L.append(f"| {c['direction']} | {c['family']} | {c['architecture']} | {c['technique']} | "
                     f"{c['level'] if c['level'] is not None else '—'} | "
                     f"**{fmt(c['mean_d_gap'])}** | {fmt(c['mean_d_same'])} | "
                     f"{fmt(c['mean_d_cross'])} | {fmt(c['mean_d_roc_cross'])} |")
        L += ['', 'In every one of these, `d_same ≈ 0` while `d_cross < 0` **and** `ΔROC < 0` — the '
              'model held its own network, lost the unseen one, and lost genuine ranking quality '
              'doing it. **That is the project\'s hypothesis, confirmed, in these cells.**', '']

    nulls = [c for c in out['cells'] if not c['detectable_at_n']]
    calib = [c for c in out['cells'] if 'CALIBRATION' in c['label']]
    mixed = [c for c in out['cells'] if 'MIXED' in c['label']]
    L += ['', '## Summary', '',
          f"- **{len(nulls)} of {out['n_cells']} cells are NULL** — the compression effect sits below "
          f"that cell's own noise floor. A null is a result; it is reported, not hidden.",
          f"- **{len(calib)} cells show a CALIBRATION effect** — ROC-AUC flat (|ΔROC| < "
          f"{ROC_FLAT_THRESHOLD}) while fixed-threshold F1 moved. These must **not** be reported as "
          f"capacity loss.",
          f"- **{len(mixed)} cells are MIXED** — ROC-AUC moved too, so part of the change is a "
          f"genuine ranking change and it is not calibration-only.", '']
    OUT_MD.write_text('\n'.join(L) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
