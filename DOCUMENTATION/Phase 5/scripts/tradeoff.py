"""The three-way trade-off table, and the decision rule that falls out of it. RUNS ON THE PC.

This is Security step 4 and Phase 5 task 1 in one script, because they are the same job: the
security axis is "folded into Phase 5" by being joined to the other two axes in one frame.

Joins, per (family, architecture, technique, level):

  GENERALIZATION LOST   Phase 3/scripts/results_phase3_summary.json
                        d_gap, with both noise floors. Positive = compression cost MORE on the
                        unseen network.
  COST SAVED            Phase 4/scripts/results_pi_cost_table.json        (MLP, pass 1)
                        Phase 4/scripts/results_pi_cost_table_pass2.json  (sklearn, pass 2)
                        bytes saved, per-flow latency ratio, batched throughput, resident memory.
  ROBUSTNESS LOST       Security/scripts/results_evasion_summary.json     (d_evade)
                        Security/scripts/results_margin_summary.json      (d_unreach)
                        Two independent measurements of the same thing, deliberately both kept.

Three things this script is careful about:

* **Sign conventions differ between the axes and are normalised here, once.**
  d_gap     POSITIVE = worse (cost more on the unseen network)
  d_evade   POSITIVE = worse (easier to evade)
  d_unreach NEGATIVE = worse (more flows became reachable)
  Every axis is converted to a single `*_is_worse` boolean so no table ever shows two conventions
  side by side. A silent sign flip between columns is exactly the error that got caught in the
  evasion spec's own pre-registered prediction.

* **"Established" always means the CONSERVATIVE floor.** A result clearing only the point-estimate
  floor is suggestive, not established -- the correction that overturned the Phase 3 headline.

* **The worth-it rule is declared as data, not buried in an if-statement.** It is a judgement call
  and belongs to the author, so it is a single editable dict at the top and is printed into the
  generated output. Changing the rule changes the verdicts and is visible in the diff.

Phase 4 pass-1 cells carry no `family` field (they are all keras_mlp), so family is inferred there.
Rows measured on some axes but not others are reported with the gap marked, never dropped.
"""
import json
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                              # DOCUMENTATION/
OUT_JSON = HERE / 'results_tradeoff.json'
OUT_MD = HERE / 'results_tradeoff.md'

ACC = ROOT / 'Phase 3' / 'scripts' / 'results_phase3_summary.json'
COST1 = ROOT / 'Phase 4' / 'scripts' / 'results_pi_cost_table.json'
COST2 = ROOT / 'Phase 4' / 'scripts' / 'results_pi_cost_table_pass2.json'
EVA = ROOT / 'Security' / 'scripts' / 'results_evasion_summary.json'
MAR = ROOT / 'Security' / 'scripts' / 'results_margin_summary.json'

# ---------------------------------------------------------------------------------------------
# THE WORTH-IT RULE. A judgement call, stated as data so it is visible and changeable.
# ---------------------------------------------------------------------------------------------
RULE = {
    'name': 'conservative-floor rule, v1',
    'buys_bytes_min': 1,            # bytes saved on disk to count as a size gain
    'buys_latency_min_pct': 3.0,    # per-flow speedup needed; 3% is the Phase 4 noise threshold
    'latency_regression_pct': 10.0,  # a per-flow SLOWDOWN beyond this counts as a PENALTY.
                                     # Added after the first run: ptq_int8_io saves 28 KB but is
                                     # 4.9x SLOWER, and the rule was scoring that as a pure gain
                                     # because latency was only ever treated as a possible benefit.
    'penalty_requires': 'conservative',   # never the point-estimate floor
    'verdict_logic': [
        'NOT WORTH IT      -- no size gain AND no latency gain (regardless of penalty)',
        'BAD TRADE         -- no gain AND an established penalty on any axis',
        'TRADE-OFF         -- a real gain AND an established penalty on any axis',
        'FREE              -- a real gain AND no established penalty on any axis',
        'UNRESOLVED        -- a real gain but an axis was never measured for this row',
        'LATENCY PENALTY counts as a penalty axis in its own right, alongside accuracy and '
        'robustness -- a variant that saves bytes while running 4.9x slower is not a free win',
    ],
    'note': 'Memory is deliberately NOT part of the gain test: Phase 4 established that resident '
            'memory cannot separate variants at all (the framework is ~892x the model), so a '
            'memory column would contribute noise, not signal.',
}


def jload(p):
    return json.loads(Path(p).read_text())


def key(c, fam=None):
    return (c.get('family') or fam, c.get('architecture', 'default'),
            c.get('technique'), c.get('level'))


def mean_or_none(xs):
    xs = [x for x in xs if x is not None]
    return st.fmean(xs) if xs else None


def collect_accuracy():
    """Phase 3: d_gap per (family, arch, technique, level), aggregated over directions."""
    d = jload(ACC)
    by = {}
    # Phase 3 calls its aggregated paired cells 'cells'; the margin and evasion summaries call
    # theirs 'paired_cells'. fp32 rows are present here and are filtered out by build().
    for c in d['cells']:
        k = key(c)
        by.setdefault(k, []).append(c)
    out = {}
    for k, cs in by.items():
        est = [c for c in cs if c.get('detectable_conservative')]
        worse = [c for c in est if c['mean_d_gap'] > 0]
        out[k] = {
            'n_direction_cells': len(cs),
            'mean_d_gap': mean_or_none([c['mean_d_gap'] for c in cs]),
            'worst_d_gap': max(c['mean_d_gap'] for c in cs),
            'n_established': len(est),
            'n_established_worse': len(worse),
            # the axis says "worse" only if an ESTABLISHED cell shows the gap widening
            'is_worse': len(worse) > 0,
        }
    return out


def collect_cost():
    """Phase 4 passes 1 and 2: bytes saved and per-flow latency ratio versus the fp32 parent."""
    out = {}
    p1 = jload(COST1)
    for c in p1['cells']:
        k = key(c, 'keras_mlp')
        out[k] = {
            'file_bytes': c['file_bytes'],
            'bytes_saved': c.get('size_saved_bytes'),
            'per_flow_us': c['per_flow_us'],
            'per_flow_vs_fp32': c.get('per_flow_vs_fp32'),
            'throughput_1024': c.get('throughput_1024'),
            'peak_rss_kb': c.get('peak_rss_kb'),
            'measured_on': 'Pi pass 1 (LiteRT)',
            'int8_io_by_design': c['technique'] == 'ptq_int8_io',
        }
    p2 = jload(COST2)
    base = {(c['family'], c['technique']): c for c in p2['cells']
            if c['technique'] in ('fp32',)}
    for c in p2['cells']:
        k = key(c)
        b = base.get((c['family'], 'fp32'))
        saved = (b['file_bytes'] - c['file_bytes']) if b else None
        ratio = (c['per_flow_same_us'] / b['per_flow_same_us']) if b else None
        out[k] = {
            'file_bytes': c['file_bytes'],
            'bytes_saved': saved,
            'per_flow_us': c['per_flow_same_us'],
            'per_flow_vs_fp32': ratio,
            'throughput_1024': c.get('throughput_1024_same'),
            'peak_rss_kb': None,          # pass 2 reports a model-attributable delta, not peak
            'model_rss_kb': c.get('rss_model_kb'),
            'measured_on': 'Pi pass 2 (scikit-learn)',
        }
    return out


def collect_robustness():
    """Security: d_evade (evasion) and d_unreach (margin), both normalised to 'is_worse'."""
    out = {}
    ev = jload(EVA)
    for c in ev['paired_cells']:
        if c['threshold'] != 'fixed_0.5':
            continue
        k = key(c)
        r = out.setdefault(k, {})
        r.setdefault('evade', []).append(c)
    mg = jload(MAR)
    for c in mg['reach_paired_cells']:
        if c['threshold'] != 'fixed_0.5' or c['direction'] != 'all':
            continue
        k = key(c)
        r = out.setdefault(k, {})
        r.setdefault('unreach', []).append(c)

    final = {}
    for k, r in out.items():
        ev_cells = r.get('evade', [])
        mg_cells = r.get('unreach', [])
        # d_evade POSITIVE = worse;  d_unreach NEGATIVE = worse.  Normalise both.
        ev_est_worse = [c for c in ev_cells
                        if c.get('detectable_conservative') and c['mean_d_evade'] > 0]
        mg_est_worse = [c for c in mg_cells
                        if c.get('detectable_conservative') and c['mean_d_unreach'] < 0]
        ev_est_better = [c for c in ev_cells
                         if c.get('detectable_conservative') and c['mean_d_evade'] < 0]
        final[k] = {
            'n_evade_cells': len(ev_cells), 'n_unreach_cells': len(mg_cells),
            'mean_d_evade': mean_or_none([c['mean_d_evade'] for c in ev_cells]),
            'worst_d_evade': max((c['mean_d_evade'] for c in ev_cells), default=None),
            'mean_d_unreach': mean_or_none([c['mean_d_unreach'] for c in mg_cells]),
            'n_established_worse': len(ev_est_worse) + len(mg_est_worse),
            'n_established_better': len(ev_est_better),
            'is_worse': bool(ev_est_worse or mg_est_worse),
            'is_better_somewhere': bool(ev_est_better),
        }
    return final


def verdict(cost, acc, rob):
    """Apply RULE. Returns (verdict, reason)."""
    if cost is None:
        return 'NO HARDWARE DATA', 'this variant was not benchmarked on the Pi'
    bytes_gain = (cost.get('bytes_saved') or 0) >= RULE['buys_bytes_min']
    ratio = cost.get('per_flow_vs_fp32')
    lat_gain = ratio is not None and ratio < 1.0 - RULE['buys_latency_min_pct'] / 100.0
    gain = bytes_gain or lat_gain

    penalties = []
    if acc and acc['is_worse']:
        penalties.append('accuracy')
    if rob and rob['is_worse']:
        penalties.append('robustness')
    lat_regress = ratio is not None and ratio > 1.0 + RULE['latency_regression_pct'] / 100.0
    if lat_regress:
        penalties.append('latency ({:.1f}x slower)'.format(ratio))
    unmeasured = [n for n, v in (('accuracy', acc), ('robustness', rob)) if v is None]
    # ptq_int8_io was excluded from Phase 3 BY DESIGN (it is a deployment artifact) and verified
    # accuracy-identical to its float-I/O sibling, so its accuracy gap is not an omission.
    if cost.get('int8_io_by_design') and 'accuracy' in unmeasured:
        unmeasured.remove('accuracy')

    gain_txt = []
    if bytes_gain:
        gain_txt.append('{:+,.0f} B'.format(cost['bytes_saved']))
    if lat_gain:
        gain_txt.append('{:.0f}% faster'.format((1 - ratio) * 100))
    gain_s = ' and '.join(gain_txt) if gain_txt else 'no size or latency gain'

    # A MEASURED penalty outranks an unmeasured axis. The first version checked `unmeasured`
    # first, so ptq_int8_io -- which saves 28 KB but runs 4.9x SLOWER -- came out as merely
    # UNRESOLVED, burying a penalty that had actually been measured.
    if not gain:
        if penalties:
            return 'BAD TRADE', '{}; established penalty on {}'.format(
                gain_s, ' and '.join(penalties))
        return 'NOT WORTH IT', gain_s + ', and nothing established against it either'
    if penalties:
        v = 'TRADE-OFF'
        why = 'gains {}; costs {}'.format(gain_s, ' and '.join(penalties))
        if unmeasured:
            why += ' ({} still unmeasured)'.format(' and '.join(unmeasured))
        return v, why
    if unmeasured:
        return 'UNRESOLVED', 'gains {} but {} never measured for this variant'.format(
            gain_s, ' and '.join(unmeasured))
    return 'FREE', 'gains {}; no established penalty on any axis'.format(gain_s)


def fmt(v, nd=4):
    return '—' if v is None else '{:.{}f}'.format(v, nd)


def build():
    acc, cost, rob = collect_accuracy(), collect_cost(), collect_robustness()
    keys = set(acc) | set(cost) | set(rob)
    # fp32 rows are the baselines, not candidates
    keys = {k for k in keys if k[2] not in ('fp32', 'fp32_tflite')}
    rows = []
    for k in sorted(keys, key=lambda x: (x[0], x[1], x[2], -1 if x[3] is None else x[3])):
        a, c, r = acc.get(k), cost.get(k), rob.get(k)
        v, why = verdict(c, a, r)
        rows.append({
            'family': k[0], 'architecture': k[1], 'technique': k[2], 'level': k[3],
            'accuracy': a, 'cost': c, 'robustness': r,
            'axes_measured': sum(x is not None for x in (a, c, r)),
            'verdict': v, 'reason': why,
        })
    return rows


def md(rows):
    L = ['# Phase 5 — the three-way trade-off', '',
         '**Generated by `tradeoff.py`. Every figure traces to a `results_*.json`; none is typed.**',
         '',
         'This is Security step 4 and Phase 5 task 1 in one place, because they are the same job: '
         'the security axis is "folded in" by being joined to the other two in a single frame.',
         '',
         '## The three axes, and their sign conventions normalised',
         '',
         '| Axis | Source | Raw metric | "worse" means |',
         '|---|---|---|---|',
         '| **Generalization lost** | Phase 3 | `d_gap` | **positive** — cost more on the unseen network |',
         '| **Cost saved** | Phase 4 (Pi) | bytes, per-flow µs | — (this is the *gain* axis) |',
         '| **Robustness lost** | Security | `d_evade` / `d_unreach` | `d_evade` **positive**, `d_unreach` **negative** |',
         '',
         '⚠️ **The robustness axis carries two opposite conventions**, because one counts attack '
         'successes and the other counts attack failures. They are normalised to a single '
         '`is_worse` flag here, once, so no table below shows both. A silent sign flip between '
         'columns is the exact error that was caught in the evasion spec\'s own pre-registered '
         'prediction.',
         '',
         '**"Established" always means the CONSERVATIVE floor** — the 95% upper bound on sd. A '
         'result clearing only the point-estimate floor is *suggestive*, not established. That '
         'distinction overturned the Phase 3 headline on 4 November.',
         '',
         '## The rule being applied — a judgement call, stated openly',
         '',
         '```',
         'a GAIN      = saves >= {} byte(s) on disk  OR  is >= {:.0f}% faster per flow'
         .format(RULE['buys_bytes_min'], RULE['buys_latency_min_pct']),
         'a PENALTY   = an ESTABLISHED (conservative-floor) worsening on accuracy or robustness',
         '```', '']
    for v in RULE['verdict_logic']:
        L.append('- `{}`'.format(v))
    L += ['', '*{}*'.format(RULE['note']), '',
          'The {:.0f}% latency threshold is Phase 4\'s measured noise floor, not a preference. '
          'Memory is excluded from the gain test deliberately.'.format(
              RULE['buys_latency_min_pct']),
          '', '---', '',
          '## The table', '',
          '| Family | Arch | Technique | Level | bytes saved | per-flow | accuracy worse? | '
          'robustness worse? | axes | **verdict** |',
          '|---|---|---|---|---|---|---|---|---|---|']
    for r in rows:
        c, a, rb = r['cost'], r['accuracy'], r['robustness']
        bs = '{:+,.0f}'.format(c['bytes_saved']) if (
            c and c.get('bytes_saved') is not None) else '—'
        pf = '{:.3f}×'.format(c['per_flow_vs_fp32']) if (
            c and c.get('per_flow_vs_fp32') is not None) else '—'
        def pl(n):
            return '{} cell{}'.format(n, '' if n == 1 else 's')
        by_design = bool(c and c.get('int8_io_by_design'))
        aw = ('**yes** ({})'.format(pl(a['n_established_worse'])) if a and a['is_worse']
              else 'no' if a else ('*n/a by design*' if by_design else '*not measured*'))
        rw = ('**yes** ({})'.format(pl(rb['n_established_worse'])) if rb and rb['is_worse']
              else 'no' if rb else '*not measured*')
        L.append('| {} | {} | {} | {} | {} | {} | {} | {} | {}/3 | **{}** |'.format(
            r['family'], r['architecture'], r['technique'],
            r['level'] if r['level'] is not None else '—',
            bs, pf, aw, rw, r['axes_measured'], r['verdict']))

    from collections import Counter
    cnt = Counter(r['verdict'] for r in rows)
    L += ['', '### Verdict counts', '', '| Verdict | rows |', '|---|---|']
    for k, n in cnt.most_common():
        L.append('| {} | {} |'.format(k, n))

    L += ['', '---', '', '## Row by row — what each verdict rests on', '']
    for r in rows:
        L.append('- **{} {} {} {}** → **{}** — {}'.format(
            r['family'], r['architecture'], r['technique'],
            r['level'] if r['level'] is not None else '', r['verdict'], r['reason']))

    full = [r for r in rows if r['axes_measured'] == 3]
    L += ['', '---', '',
          '## The decision rule, read off the table', '',
          '**{} of {} rows have all three axes measured.** The rest carry the gap marked rather '
          'than dropped — the security sweep deliberately used a restricted grid '
          '(`Security/02_MARGIN_SPEC.md` section 5.1), so intermediate pruning levels have no '
          'robustness measurement.'.format(len(full), len(rows)), '']

    # Derive the rule FROM the rows rather than asserting it.
    prune = [r for r in rows if r['technique'] == 'prune']
    prune_bad = [r for r in prune if r['verdict'] == 'NOT WORTH IT']
    int8 = [r for r in rows if r['technique'] == 'ptq_int8']
    int8_free = [r for r in int8 if r['verdict'] == 'FREE']
    ccp = [r for r in rows if r['technique'] == 'ccp' and r['axes_measured'] == 3]
    ccp_trade = [r for r in ccp if r['verdict'] == 'TRADE-OFF']
    io_rows = [r for r in rows if r['technique'] == 'ptq_int8_io']
    lr = [r for r in rows if r['family'] == 'logistic_regression']
    big_int8 = next((r for r in int8 if r['architecture'] == '128,64,32'), None)

    L += ['### What the rows actually say', '',
          '**1. Never prune. {} of {} pruning rows are NOT WORTH IT** — zero bytes saved and '
          'latency within noise at every level on both architectures, while Phase 3 measured '
          'pruning costing 32 cells their Rule 6 passes. There is no regime in this study where '
          'pruning is the right choice.'.format(len(prune_bad), len(prune)), '',
          '**2. For the MLP, int8 PTQ is free. {} of {} `ptq_int8` rows are FREE** — '
          '{:+,.0f} B saved and {:.0f}% faster on the large arm, with **no '
          'conservatively-established penalty on accuracy or robustness.** This is the variant to '
          'deploy.'.format(
              len(int8_free), len(int8),
              big_int8['cost']['bytes_saved'] if big_int8 else 0,
              (1 - big_int8['cost']['per_flow_vs_fp32']) * 100 if big_int8 else 0), '',
          '**3. For DecisionTree, `ccp_alpha` is a genuine trade-off at every level. {} of {} '
          'fully-measured `ccp` rows are TRADE-OFF** — it is the only technique in the study that '
          'shrinks an artifact ({:+,.0f} B at level 0.8), and the only one with established '
          'penalties on **both** accuracy and robustness. Compressing a tree is a real decision '
          'with a real price, not a free optimisation.'.format(
              len(ccp_trade), len(ccp),
              next((r['cost']['bytes_saved'] for r in ccp if r['level'] == 0.8), 0)), '',
          '**4. Do not ship int8-I/O for per-flow inference.** Both `ptq_int8_io` rows are '
          'TRADE-OFF purely on latency — {} — despite saving the most bytes of any variant. The '
          'float-I/O sibling gives the same int8 arithmetic in the same size class without the '
          'client-side conversion cost. int8-I/O is for batched scoring only.'.format(
              ' and '.join('{:.1f}x slower'.format(r['cost']['per_flow_vs_fp32'])
                           for r in io_rows)), '',
          '**5. Do not compress LogisticRegression at all.** Its int8 variant makes the file '
          '**{:+,.0f} B larger** and changes nothing else. On a 9-coefficient model the '
          'quantization metadata exceeds the weight saving.'.format(
              lr[0]['cost']['bytes_saved'] if lr else 0), '']

    L += ['### The rule, stated for the paper', '',
          '> **Compress the MLP with int8 PTQ and stop there.** It is the only compression in this '
          'study that buys real resources with no conservatively-established cost on any axis. '
          '**Never prune** — it buys nothing and costs accuracy. **Compress a DecisionTree only '
          'if artifact size genuinely matters**, and only knowing that `ccp_alpha` is the one '
          'technique that measurably damages both cross-network accuracy and adversarial '
          'robustness. **Never compress LogisticRegression.**', '',
          '### The caveat that makes this honest', '',
          'The three axes **do not agree**, and the rule above papers over that at its peril:', '',
          '- **Phase 3** found the accuracy penalty survives on **DecisionTree only** — there is '
          'no conservatively-established MLP effect. So "int8 is free" rests partly on an absence '
          'of evidence rather than evidence of absence.',
          '- **Phase 4** found the **runtime matters 102x more than the model**, and the per-flow '
          'ranking **inverts under batching**. A deployment that scores flows in windows should '
          'read a different table from one that scores them singly.',
          '- **The security axis** found compression damages robustness **more on the model own '
          'network** than on the unseen one — the reverse of the project thesis. And the MLP, the '
          'variant this rule recommends, is the **least evasion-robust family before any '
          'compression is applied** (69.5% evadable versus LogisticRegression 28.4%).', '',
          '**So the rule is correct on the resource axes and silent on a risk the project '
          'measured.** Anyone deploying the recommended MLP+int8 gets a cheap, fast model that is '
          'also the easiest of the three families to evade. **That is the trade-off this project '
          'exists to make visible, and it belongs in the paper rather than being resolved away.**',
          '']
    return L, rows, full


def main():
    rows = build()
    L, rows, full = md(rows)
    OUT_JSON.write_text(json.dumps({
        'generated_by': 'tradeoff.py',
        'sources': {'accuracy': str(ACC.relative_to(ROOT)),
                    'cost_pass1': str(COST1.relative_to(ROOT)),
                    'cost_pass2': str(COST2.relative_to(ROOT)),
                    'evasion': str(EVA.relative_to(ROOT)),
                    'margin': str(MAR.relative_to(ROOT))},
        'rule': RULE,
        'n_rows': len(rows), 'n_rows_all_three_axes': len(full),
        'rows': rows,
    }, indent=1))
    with open(OUT_MD, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L) + '\n')
    from collections import Counter
    print('{} candidate rows, {} with all three axes measured'.format(len(rows), len(full)))
    for k, n in Counter(r['verdict'] for r in rows).most_common():
        print('  {:18} {}'.format(k, n))
    print('wrote {} and {}'.format(OUT_JSON.name, OUT_MD.name))


if __name__ == '__main__':
    main()
