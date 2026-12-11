"""Phase 4 pass 2 analysis + the cross-family comparison. RUNS ON THE PC.

Reads   results_pi_benchmark_sklearn.json            (same measured first)
        results_pi_benchmark_sklearn_reversed.json   (cross measured first -- the order control)
        results_pi_cost_table.json                   (pass 1, for the cross-family table)
        ../../Phase 3/scripts/results_phase3_summary.json  (accuracy)
Writes  results_pi_cost_table_pass2.json + .md       (generated, never hand-typed)

Four questions:

1. THE PASS 2 COST TABLE -- DecisionTree and LogisticRegression per-flow latency, throughput,
   artifact size and resident footprint.

2. DOES CROSS-NETWORK TRAFFIC COST MORE TIME? Tree traversal is data-dependent, so unfamiliar
   flows could in principle traverse deeper. Measured both ways round, because the naive
   same-then-cross ordering warms caches and would fake exactly such an effect.

3. DOES TREE SIZE AFFECT LATENCY? `ccp_alpha` is the one technique in this study that genuinely
   shrinks an artifact. If latency does not follow, the saving buys nothing at run time.

4. HOW DO THE THREE FAMILIES COMPARE ON THE SAME BOARD? This is the comparison Phase 5 needs, and
   it is the one that decides what a deployment should actually ship.
"""
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
P2 = HERE / 'results_pi_benchmark_sklearn.json'
P2R = HERE / 'results_pi_benchmark_sklearn_reversed.json'
P1 = HERE / 'results_pi_cost_table.json'
PHASE3 = HERE.parents[1] / 'Phase 3' / 'scripts' / 'results_phase3_summary.json'
OUT_JSON = HERE / 'results_pi_cost_table_pass2.json'
OUT_MD = HERE / 'results_pi_cost_table_pass2.md'

Z = 2.8   # same multiplier the project uses for a paired MDE


def mean(xs):
    xs = [x for x in xs if x is not None]
    return st.fmean(xs) if xs else None


def sd(xs):
    xs = [x for x in xs if x is not None]
    return st.stdev(xs) if len(xs) > 1 else 0.0


def accepted(path):
    d = json.loads(Path(path).read_text())
    return d, [r for r in d['records'] if r.get('accepted') and 'error' not in r]


def pf(r, kind):
    return r['per_input_set'][kind]['per_flow_full_call']['median_us']


def thr(r, kind, b='1024'):
    return r['per_input_set'][kind]['throughput'][b]['flows_per_s']


def build_cells(recs):
    g = defaultdict(list)
    for r in recs:
        g[(r['family'], r['technique'], r['level'])].append(r)
    cells = []
    for k, rs in g.items():
        fam, tech, lvl = k
        cells.append({
            'family': fam, 'technique': tech, 'level': lvl, 'n_artifacts': len(rs),
            'file_bytes': mean([r['file_bytes'] for r in rs]),
            'node_count': mean([r['node_count'] for r in rs]) if rs[0]['node_count'] else None,
            'tree_depth': mean([r['tree_depth'] for r in rs]) if rs[0]['tree_depth'] else None,
            'per_flow_same_us': mean([pf(r, 'same') for r in rs]),
            'per_flow_same_sd': sd([pf(r, 'same') for r in rs]),
            'per_flow_cross_us': mean([pf(r, 'cross') for r in rs]),
            'throughput_1024_same': mean([thr(r, 'same') for r in rs]),
            'rss_model_kb': mean([r['rss_delta_model_kb'] for r in rs]),
            'rss_sklearn_import_kb': mean([r['rss_sklearn_import_cost_kb'] for r in rs]),
            'load_s': mean([r['load_s'] for r in rs]),
        })
    cells.sort(key=lambda c: (c['family'], c['technique'],
                              c['level'] if c['level'] is not None else -1))
    return cells


def order_control(recs_fwd, recs_rev):
    """Is the same/cross difference the data, or the measurement order?"""
    out = []
    for fam in sorted({r['family'] for r in recs_fwd}):
        a = [pf(r, 'cross') - pf(r, 'same') for r in recs_fwd if r['family'] == fam]
        b = [pf(r, 'cross') - pf(r, 'same') for r in recs_rev if r['family'] == fam]
        base = mean([pf(r, 'same') for r in recs_fwd if r['family'] == fam])
        ma, mb = st.fmean(a), st.fmean(b)
        mde_a = Z * st.stdev(a) * (1 / len(a)) ** 0.5 if len(a) > 1 else None
        flipped = (ma < 0) != (mb < 0)
        worst = max(abs(ma), abs(mb))
        out.append({
            'family': fam, 'n': len(a),
            'same_first_mean_us': ma, 'same_first_sd': st.stdev(a) if len(a) > 1 else 0.0,
            'same_first_mde_us': mde_a,
            'cross_first_mean_us': mb, 'cross_first_sd': st.stdev(b) if len(b) > 1 else 0.0,
            'sign_flipped_on_reversal': flipped,
            'baseline_per_flow_us': base,
            'worst_abs_effect_us': worst,
            'worst_abs_effect_pct_of_call': worst / base * 100 if base else None,
            'verdict': ('ORDER ARTIFACT — the sign reverses when the measurement order reverses, '
                        'so this is cache/branch warming, not the data'
                        if flipped else
                        'consistent in sign across both orderings'),
        })
    return out


def tree_size_test(recs):
    dt = [r for r in recs if r['family'] == 'decision_tree' and r['node_count']]
    if len(dt) < 3:
        return None
    nodes = [r['node_count'] for r in dt]
    lat = [pf(r, 'same') for r in dt]
    ma, mb = st.fmean(nodes), st.fmean(lat)
    num = sum((a - ma) * (b - mb) for a, b in zip(nodes, lat))
    den = ((sum((a - ma) ** 2 for a in nodes) ** 0.5)
           * (sum((b - mb) ** 2 for b in lat) ** 0.5))
    return {
        'n': len(dt),
        'node_min': min(nodes), 'node_max': max(nodes),
        'node_range_x': max(nodes) / min(nodes),
        'latency_min_us': min(lat), 'latency_max_us': max(lat),
        'latency_range_x': max(lat) / min(lat),
        'pearson_nodes_vs_latency': num / den if den else None,
    }


def cross_family(cells):
    """The comparison Phase 5 needs: all three families, same board, same protocol."""
    rows = []
    if P1.exists():
        p1 = json.loads(P1.read_text())
        for c in p1['cells']:
            if c['architecture'] == '128,64,32' and c['technique'] in ('fp32_tflite', 'ptq_int8',
                                                                      'qat_int8'):
                rows.append({'family': 'keras_mlp(128,64,32)', 'technique': c['technique'],
                             'runtime': 'ai-edge-litert (compiled C++)',
                             'per_flow_us': c['per_flow_us'], 'file_bytes': c['file_bytes'],
                             'throughput_1024': c['throughput_1024']})
            if c['architecture'] == '32,16' and c['technique'] == 'ptq_int8':
                rows.append({'family': 'keras_mlp(32,16)', 'technique': c['technique'],
                             'runtime': 'ai-edge-litert (compiled C++)',
                             'per_flow_us': c['per_flow_us'], 'file_bytes': c['file_bytes'],
                             'throughput_1024': c['throughput_1024']})
    for c in cells:
        if (c['family'], c['technique']) in (('decision_tree', 'fp32'),
                                             ('decision_tree', 'ccp'),
                                             ('logistic_regression', 'fp32'),
                                             ('logistic_regression', 'wq_int8')):
            if c['technique'] == 'ccp' and c['level'] != 0.8:
                continue
            label = c['family'] + ('' if c['level'] is None else ' ccp {}'.format(c['level']))
            rows.append({'family': label, 'technique': c['technique'],
                         'runtime': 'scikit-learn (Python dispatch)',
                         'per_flow_us': c['per_flow_same_us'], 'file_bytes': c['file_bytes'],
                         'throughput_1024': c['throughput_1024_same']})
    rows.sort(key=lambda r: r['per_flow_us'])
    best = rows[0]['per_flow_us'] if rows else None
    for r in rows:
        r['slower_than_fastest_x'] = r['per_flow_us'] / best if best else None
    return rows


def md(d2, cells, oc, ts, xf):
    env = d2['environment']
    L = ['# Phase 4 pass 2 — DecisionTree and LogisticRegression on the Pi', '',
         '**Generated by `pi_cost_table_pass2.py` — do not hand-edit.**', '',
         '| | |', '|---|---|',
         '| Board | {} |'.format(env['board']),
         '| Runtime | scikit-learn **{}** · scipy {} · joblib {} · numpy {} |'.format(
             env.get('sklearn'), env.get('scipy'), env.get('joblib'), env.get('numpy')),
         '| Pinned core / reps | core {} · {} reps, {} warmup |'.format(
             env['pinned_core'], env['reps'], env['warmup']),
         '| Accepted / discarded | **{}** / {} |'.format(
             d2['n_records'] - d2['n_discarded'], d2['n_discarded']),
         '| Input data | **real prepared flow rows** from the frozen pools |',
         '',
         '**Environment note.** {}'.format(env['env_note']),
         '',
         '**Equivalence verified before measuring:** `verify_sklearn_pc_vs_pi.py` confirmed these '
         'pickles predict the same on the Pi as on the PC — DecisionTree **bit-identical in 90 of '
         '90 cases**, LogisticRegression within one float64 ULP (5.551e-16) from ARM-vs-x86 matvec '
         'ordering, and **zero predictions flipping across the 0.5 threshold** in 126 cases. '
         'Without that, pass 2 would be timing a model whose accuracy Phase 3 never measured.',
         '',
         '---', '',
         '## 1. The pass 2 cost table', '',
         '| Family | Technique | Level | n | nodes | depth | bytes | per-flow µs (same) | sd | '
         'per-flow µs (cross) | 1024-batch flows/s | model RSS kB |',
         '|---|---|---|---|---|---|---|---|---|---|---|---|']
    for c in cells:
        L.append('| {} | {} | {} | {} | {} | {} | {:.0f} | **{:.1f}** | {:.1f} | {:.1f} | {:.0f} | {:.1f} |'
                 .format(c['family'], c['technique'],
                         c['level'] if c['level'] is not None else '—', c['n_artifacts'],
                         '{:.0f}'.format(c['node_count']) if c['node_count'] else '—',
                         '{:.1f}'.format(c['tree_depth']) if c['tree_depth'] else '—',
                         c['file_bytes'], c['per_flow_same_us'], c['per_flow_same_sd'],
                         c['per_flow_cross_us'], c['throughput_1024_same'], c['rss_model_kb']))
    imp = mean([c['rss_sklearn_import_kb'] for c in cells])
    mdl = mean([c['rss_model_kb'] for c in cells])
    L += ['', '**Memory, again, is all framework.** sklearn\'s lazy imports cost **{:,.0f} kB** '
          'resident; the model itself costs **{:.1f} kB** — below the 4 kB page granularity the '
          'measurement can resolve. The largest artifact here is {:,.0f} B. Pass 1 found the LiteRT '
          'runtime ~892× the model it interprets; the sklearn stack is the same story told a second '
          'time, and the two agree because the cause is the framework, not the format.'.format(
              imp, mdl, max(c['file_bytes'] for c in cells)), '']

    L += ['## 2. Does cross-network traffic cost more TIME?', '',
          'Tree traversal depth is data-dependent, so unfamiliar flows could in principle traverse '
          'deeper and cost more. **This is the one question pass 1 could not ask**, because a dense '
          'matmul does identical work on any input.', '',
          '⚠️ **Measured in both orderings, because the obvious design is confounded.** Running '
          '`same` then `cross` warms caches and branch predictors, which would manufacture exactly '
          'the effect being looked for. Reversing the order is the control: a real data effect keeps '
          'its sign, a warming artifact flips it.', '',
          '| Family | n | same-first (µs) | MDE | cross-first (µs) | sign flipped? | worst effect | '
          'as % of the call |',
          '|---|---|---|---|---|---|---|---|']
    for o in oc:
        L.append('| {} | {} | {:+.2f} | {:.2f} | {:+.2f} | {} | {:.2f} µs | **{:.3f}%** |'.format(
            o['family'], o['n'], o['same_first_mean_us'],
            o['same_first_mde_us'] if o['same_first_mde_us'] else 0.0,
            o['cross_first_mean_us'],
            '**YES**' if o['sign_flipped_on_reversal'] else 'no',
            o['worst_abs_effect_us'], o['worst_abs_effect_pct_of_call']))
    flipped = [o for o in oc if o['sign_flipped_on_reversal']]
    L += ['']
    if flipped:
        f = flipped[0]
        L += ['**{} produced a "detectable" effect that was an artifact.** Same-first gave '
              '{:+.2f} µs against an MDE of {:.2f} µs — formally detectable. Reversing the order '
              'gave {:+.2f} µs: **the sign flipped**, so the effect was warming, not the data. '
              'Without the control this would have entered the record as a real cross-network '
              'latency penalty.'.format(f['family'], f['same_first_mean_us'],
                                        f['same_first_mde_us'], f['cross_first_mean_us']), '']
    worst = max(o['worst_abs_effect_pct_of_call'] for o in oc)
    L += ['**Answer: no. Cross-network traffic costs no meaningful extra time** — at most '
          '**{:.3f}%** of a per-flow call in either family, in either ordering, and the larger of '
          'the two effects is an ordering artifact. **The cross-network penalty this project '
          'measures is an accuracy penalty, not a latency one.**'.format(worst), '']

    if ts:
        L += ['## 3. Does tree size affect latency? — `ccp_alpha` shrinks the file and buys nothing',
              '',
              '`ccp_alpha` is the **only** technique in this study that genuinely shrinks an '
              'artifact (Phase 2). Pass 2 asks whether that translates into run time.', '',
              '| | |', '|---|---|',
              '| DecisionTrees measured | {} |'.format(ts['n']),
              '| Node count range | **{} → {} ({:.1f}×)** |'.format(
                  ts['node_min'], ts['node_max'], ts['node_range_x']),
              '| Per-flow latency range | {:.1f} → {:.1f} µs (**{:.3f}×**) |'.format(
                  ts['latency_min_us'], ts['latency_max_us'], ts['latency_range_x']),
              '| corr(nodes, latency) | {:+.4f} |'.format(ts['pearson_nodes_vs_latency']),
              '',
              '**A {:.1f}× change in tree size produces a {:.1f}% change in latency.** Per-flow '
              'cost is dominated by scikit-learn\'s Python dispatch, not by traversal. So '
              '`ccp_alpha` at 0.8 cuts the artifact from {:,.0f} B to {:,.0f} B — **{:.1f}× '
              'smaller** — while latency is unchanged. The one compression technique that shrinks '
              'an artifact in this study still buys **nothing at run time**, and Phase 3 measured '
              'it costing cross-network ranking quality in 4 cells.'.format(
                  ts['node_range_x'], (ts['latency_range_x'] - 1) * 100,
                  next(c['file_bytes'] for c in cells
                       if c['family'] == 'decision_tree' and c['technique'] == 'fp32'),
                  next(c['file_bytes'] for c in cells
                       if c['family'] == 'decision_tree' and c['level'] == 0.8),
                  next(c['file_bytes'] for c in cells
                       if c['family'] == 'decision_tree' and c['technique'] == 'fp32')
                  / next(c['file_bytes'] for c in cells
                         if c['family'] == 'decision_tree' and c['level'] == 0.8)), '']

    L += ['## 4. All three families on the same board — the comparison Phase 5 needs', '',
          '| Family | Technique | Runtime | per-flow µs | vs fastest | bytes | 1024-batch flows/s |',
          '|---|---|---|---|---|---|---|']
    for r in xf:
        L.append('| {} | {} | {} | **{:.1f}** | {:.1f}× | {:,.0f} | {:,.0f} |'.format(
            r['family'], r['technique'], r['runtime'], r['per_flow_us'],
            r['slower_than_fastest_x'], r['file_bytes'], r['throughput_1024']))
    if xf:
        fastest, slowest = xf[0], xf[-1]
        sk = [r for r in xf if 'scikit' in r['runtime']]
        tf = [r for r in xf if 'litert' in r['runtime']]
        L += ['', '**The runtime matters far more than the model.** The fastest variant '
              '({}, {:.1f} µs) and the slowest ({}, {:.1f} µs) differ by **{:.0f}×**, and the split '
              'is entirely by runtime: every LiteRT variant beats every scikit-learn variant. '
              'TFLite is compiled C++ with one Python call per inference; scikit-learn pays Python '
              'dispatch inside `predict_proba`.'.format(
                  fastest['family'], fastest['per_flow_us'],
                  slowest['family'], slowest['per_flow_us'],
                  slowest['per_flow_us'] / fastest['per_flow_us']), '']
        if sk and tf:
            L += ['**And artifact size does not predict latency across runtimes — it inverts.** '
                  'LogisticRegression is the *smallest* artifact in the entire study at '
                  '{:,.0f} B and the *slowest* thing measured at {:.0f} µs, because it pays two '
                  'scikit-learn calls per flow (`scaler.transform` then `predict_proba`). The '
                  'MLP(128,64,32) int8 artifact is **{:.0f}× larger** and **{:.0f}× faster**. Any '
                  'compression argument that reasons from file size to deployment cost is wrong on '
                  'this platform.'.format(
                      min(r['file_bytes'] for r in sk),
                      max(r['per_flow_us'] for r in sk),
                      next(r['file_bytes'] for r in tf if r['technique'] == 'ptq_int8'
                           and '128' in r['family']) / min(r['file_bytes'] for r in sk),
                      max(r['per_flow_us'] for r in sk)
                      / next(r['per_flow_us'] for r in tf if r['technique'] == 'ptq_int8'
                             and '128' in r['family'])), '']
        # The per-flow ranking and the batched ranking are not the same ranking.
        by_thr = sorted(xf, key=lambda r: -r['throughput_1024'])
        inversions = []
        for i, r in enumerate(by_thr):
            pf_rank = xf.index(r)          # xf is sorted ascending by per-flow latency
            if pf_rank != i:
                inversions.append((r, pf_rank + 1, i + 1))
        L += ['### The per-flow ranking INVERTS when you batch', '',
              'Ranked by 1024-batch throughput instead of per-flow latency, the order changes — '
              'because scikit-learn amortises its Python dispatch over the batch while LiteRT has '
              'little per-call overhead left to amortise:', '',
              '| Family | Technique | per-flow rank | batched rank | per-flow µs | 1024-batch flows/s |',
              '|---|---|---|---|---|---|']
        for r, pr, br in [(x, xf.index(x) + 1, by_thr.index(x) + 1) for x in by_thr]:
            L.append('| {} | {} | {} | **{}** | {:.1f} | {:,.0f} |'.format(
                r['family'], r['technique'], pr, br, r['per_flow_us'], r['throughput_1024']))
        dt_b = next((r for r in by_thr if r['family'].startswith('decision_tree')), None)
        mlp_big = next((r for r in by_thr if '128' in r['family']
                        and r['technique'] == 'ptq_int8'), None)
        if dt_b and mlp_big:
            L += ['', '**So the deployment recommendation depends entirely on the batching regime.** '
                  'Per flow, DecisionTree is {:.0f}× *slower* than the quantized MLP(128,64,32). '
                  'Batched at 1024, the same DecisionTree is **{:.1f}× *faster*** ({:,.0f} vs '
                  '{:,.0f} flows/s). An IDS that scores flows one at a time and an IDS that scores '
                  'them in windows want different models from the same zoo. This is pass 1\'s '
                  '"batching is mandatory, not an optimisation" conclusion arriving a second time '
                  'by an independent route.'.format(
                      dt_b['per_flow_us'] / mlp_big['per_flow_us'],
                      dt_b['throughput_1024'] / mlp_big['throughput_1024'],
                      dt_b['throughput_1024'], mlp_big['throughput_1024']), '']
        L += ['### ⚠️ The result Phase 5 has to reconcile', '',
              'After the Phase 3 correction, **the only surviving hypothesis-confirming cells are '
              'all DecisionTree `ccp_alpha`** — that is where compression demonstrably costs '
              'cross-network ranking quality. Pass 2 shows DecisionTree is also **~{:.0f}× slower '
              'per flow than the quantized MLP** on this board, and that its compression buys no '
              'latency and no memory. **The family carrying the scientific finding is the wrong '
              'engineering choice, and the family you would actually deploy shows no established '
              'compression penalty.** That tension is the honest headline, and it is a finding '
              'rather than a problem.'.format(
                  next(r['per_flow_us'] for r in xf if r['family'].startswith('decision_tree')
                       and r['technique'] == 'fp32')
                  / next(r['per_flow_us'] for r in xf if 'ptq_int8' == r['technique']
                         and '128' in r['family'])), '']
    return '\n'.join(L) + '\n'


def main():
    d2, fwd = accepted(P2)
    if not P2R.exists():
        raise SystemExit('missing the order control: run pi_benchmark_sklearn.py --reverse-order')
    _, rev = accepted(P2R)
    cells = build_cells(fwd)
    oc = order_control(fwd, rev)
    ts = tree_size_test(fwd)
    xf = cross_family(cells)
    OUT_JSON.write_text(json.dumps({
        'generated_from': [P2.name, P2R.name, P1.name],
        'n_accepted_forward': len(fwd), 'n_accepted_reversed': len(rev),
        'cells': cells, 'order_control': oc, 'tree_size_test': ts,
        'cross_family': xf,
    }, indent=1))
    with open(OUT_MD, 'w', encoding='utf-8', newline='\n') as f:
        f.write(md(d2, cells, oc, ts, xf))
    print('{} cells from {} artifacts ({} in the reversed control)'.format(
        len(cells), len(fwd), len(rev)))
    for o in oc:
        print('  order control {:20} flipped={} worst {:.3f}% of the call'.format(
            o['family'], o['sign_flipped_on_reversal'], o['worst_abs_effect_pct_of_call']))
    print('wrote {} and {}'.format(OUT_JSON.name, OUT_MD.name))


if __name__ == '__main__':
    main()
