"""Phase 4 analysis: the Pi cost table, and the cost-vs-accuracy join. RUNS ON THE PC.

Reads   results_pi_benchmark_mlp.json   (hardware, measured on the Pi)
        ../../Phase 3/scripts/results_phase3_summary.json   (accuracy, measured in Phase 3)
Writes  results_pi_cost_table.json  +  results_pi_cost_table.md   (generated, never hand-typed)

Three things this answers:

1. THE COST TABLE -- size, latency, throughput and memory per (architecture, technique, level),
   aggregated over the seeds and sources benchmarked.

2. DOES PRUNING MEASURE IDENTICALLY TO ITS PARENT? Phase 2 found pruned artifacts are the same
   SIZE as fp32 (different hashes -- the weights really are zeroed, but sparse weights are stored
   densely). The prediction is therefore that pruning costs nothing and buys nothing on hardware.
   That prediction is TESTED here rather than assumed: if a pruned variant times differently from
   its fp32 parent beyond measurement noise, the dense-kernel assumption is wrong.

3. IS COMPRESSION WORTH IT? Joins each hardware cell to Phase 3's accuracy result for the same
   architecture/technique/level. A technique that saves bytes while widening the cross-network gap
   is a bad trade; one that saves bytes for free is the deployable one. Phase 3's `d_gap` is
   positive when compression cost MORE on the unseen network.
"""
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHASE3 = HERE.parents[1] / 'Phase 3' / 'scripts' / 'results_phase3_summary.json'
BENCH = HERE / 'results_pi_benchmark_mlp.json'
OUT_JSON = HERE / 'results_pi_cost_table.json'
OUT_MD = HERE / 'results_pi_cost_table.md'
OVERHEAD = HERE / 'results_int8io_overhead.json'

# A latency difference below this is measurement noise on a shared-kernel board, not a model
# difference. Set from the observed seed-to-seed spread of identical-architecture fp32 variants.
NOISE_REL = 0.03


def mean(xs):
    xs = [x for x in xs if x is not None]
    return st.fmean(xs) if xs else None


def sd(xs):
    xs = [x for x in xs if x is not None]
    return st.stdev(xs) if len(xs) > 1 else 0.0


def fmt(v, nd=2):
    return '—' if v is None else '{:.{}f}'.format(v, nd)


def load():
    if not BENCH.exists():
        raise SystemExit('missing {} -- run pi_benchmark.py on the Pi first'.format(BENCH.name))
    b = json.loads(BENCH.read_text())
    accepted = [r for r in b['records'] if r.get('accepted') and 'error' not in r]
    rejected = [r for r in b['records'] if not r.get('accepted') or 'error' in r]
    return b, accepted, rejected


def build_cells(accepted):
    g = defaultdict(list)
    for r in accepted:
        g[(r['architecture'], r['technique'], r['level'])].append(r)
    cells = []
    for k, rs in g.items():
        arch, tech, lvl = k
        cells.append({
            'architecture': arch, 'technique': tech, 'level': lvl,
            'n_artifacts': len(rs),
            'sources': sorted({r['source'] for r in rs}),
            'file_bytes': mean([r['file_bytes'] for r in rs]),
            'per_flow_us': mean([r['per_flow_full_call']['median_us'] for r in rs]),
            'per_flow_us_sd': sd([r['per_flow_full_call']['median_us'] for r in rs]),
            'per_flow_p95_us': mean([r['per_flow_full_call']['p95_us'] for r in rs]),
            'invoke_us': mean([r['invoke_only']['median_us'] for r in rs]),
            'invoke_us_sd': sd([r['invoke_only']['median_us'] for r in rs]),
            'throughput_1024': mean([r['throughput']['1024']['flows_per_s'] for r in rs]),
            'throughput_1': mean([r['throughput']['1']['flows_per_s'] for r in rs]),
            'peak_rss_kb': mean([r['peak_rss_kb'] for r in rs]),
            'load_s': mean([r['load_s'] for r in rs]),
            'input_dtype': sorted({r['input_dtype'] for r in rs})[0],
        })
    cells.sort(key=lambda c: (c['architecture'], c['technique'],
                              c['level'] if c['level'] is not None else -1))
    return cells


def baselines(cells):
    return {c['architecture']: c for c in cells if c['technique'] == 'fp32_tflite'}


def add_relatives(cells, base):
    for c in cells:
        b = base.get(c['architecture'])
        if not b:
            continue
        c['size_vs_fp32'] = (c['file_bytes'] / b['file_bytes']) if b['file_bytes'] else None
        c['per_flow_vs_fp32'] = (c['per_flow_us'] / b['per_flow_us']) if b['per_flow_us'] else None
        c['invoke_vs_fp32'] = (c['invoke_us'] / b['invoke_us']) if b['invoke_us'] else None
        c['rss_vs_fp32'] = (c['peak_rss_kb'] / b['peak_rss_kb']) if b['peak_rss_kb'] else None
        c['size_saved_bytes'] = (b['file_bytes'] - c['file_bytes']) if b['file_bytes'] else None


def prune_identity_test(cells, base):
    """Phase 2 predicts pruning changes nothing measurable on hardware. Test it."""
    out = []
    for c in cells:
        if c['technique'] != 'prune':
            continue
        b = base.get(c['architecture'])
        if not b:
            continue
        d_size = c['file_bytes'] - b['file_bytes']
        rel_lat = abs(c['per_flow_us'] - b['per_flow_us']) / b['per_flow_us']
        rel_inv = abs(c['invoke_us'] - b['invoke_us']) / b['invoke_us']
        out.append({
            'architecture': c['architecture'], 'level': c['level'],
            'd_file_bytes': d_size,
            'fp32_per_flow_us': b['per_flow_us'], 'prune_per_flow_us': c['per_flow_us'],
            'rel_diff_per_flow': rel_lat,
            'fp32_invoke_us': b['invoke_us'], 'prune_invoke_us': c['invoke_us'],
            'rel_diff_invoke': rel_inv,
            'size_identical': d_size == 0,
            'latency_within_noise': rel_lat < NOISE_REL and rel_inv < NOISE_REL,
            'prediction_held': d_size == 0 and rel_lat < NOISE_REL and rel_inv < NOISE_REL,
        })
    return out


def join_accuracy(cells):
    """Attach Phase 3's accuracy result for the same architecture/technique/level.

    ptq_int8_io has no Phase 3 row of its own by design -- it was excluded from accuracy
    evaluation and its accuracy is represented by its float-I/O sibling ptq_int8, which
    verify_int8io_equivalence.py showed to be identical. The join follows that substitution and
    labels it.
    """
    if not PHASE3.exists():
        return cells, None
    p3 = json.loads(PHASE3.read_text())
    by = defaultdict(list)
    for c in p3['cells']:
        if c['family'] != 'keras_mlp':
            continue
        by[(c['architecture'], c['technique'], c['level'])].append(c)

    for c in cells:
        key = (c['architecture'], c['technique'], c['level'])
        substituted = False
        if key not in by and c['technique'] == 'ptq_int8_io':
            key = (c['architecture'], 'ptq_int8', c['level'])
            substituted = True
        rows = by.get(key, [])
        if not rows:
            c['accuracy'] = None
            continue
        c['accuracy'] = {
            'from_phase3_technique': key[1],
            'substituted_sibling': substituted,
            'n_direction_cells': len(rows),
            'mean_d_gap': mean([r['mean_d_gap'] for r in rows]),
            'worst_d_gap': max(r['mean_d_gap'] for r in rows),
            'mean_d_cross': mean([r['mean_d_cross'] for r in rows]),
            'mean_d_roc_cross': mean([r['mean_d_roc_cross'] for r in rows]),
            'n_detectable': sum(1 for r in rows if r['detectable_at_n']),
            'n_detectable_conservative': sum(1 for r in rows
                                             if r.get('detectable_conservative')),
            'rule6_passes': sum(r['n_seeds_pass_rule6'] for r in rows),
            'rule6_passes_fp32': sum(r['n_seeds_pass_rule6_fp32'] for r in rows),
        }
    return cells, p3.get('data_version')


def md(bench, cells, prune_tests, rejected, data_version):
    env = bench['environment']
    L = ['# Phase 4 — Pi cost table',
         '',
         '**Generated by `pi_cost_table.py` from `results_pi_benchmark_mlp.json` — do not hand-edit.**',
         '',
         '| | |', '|---|---|',
         '| Board | {} |'.format(env['board']),
         '| OS / arch / kernel | {} · {} |'.format(env['arch'], env['kernel']),
         '| Boot target | `{}` |'.format(env['boot_target']),
         '| Runtime | `ai-edge-litert` {} · {} |'.format(env['ai_edge_litert'], env['delegate']),
         '| Python / numpy | {} / {} |'.format(env['python'], env['numpy']),
         '| Pinned core / threads | core {} · `num_threads={}` |'.format(
             env['pinned_core'], env['num_threads']),
         '| Reps / warmup | {} / {} |'.format(env['reps'], env['warmup']),
         '| Accepted / discarded | **{}** / {} |'.format(
             bench['n_records'] - bench['n_discarded'], bench['n_discarded']),
         '| Accuracy source | Phase 3, data `{}` |'.format(data_version or 'n/a'),
         '',
         'Protocol: {}'.format(env['protocol']),
         '',
         '**Latency is reported as the median of {} reps.** A mean over a shared-kernel board is '
         'dragged by scheduler preemption; p95 is shown to expose the tail. '
         '**The full per-flow call is primary** and includes whatever conversion the deployment '
         'path requires — for int8-I/O artifacts that means the client-side quantize and '
         'dequantize, because a deployment must pay for those.'.format(env['reps']),
         '',
         '---',
         '',
         '## 1. The cost table',
         '',
         '| Arch | Technique | Level | n | bytes | vs fp32 | per-flow µs | p95 | vs fp32 | '
         'invoke µs | 1024-batch flows/s | peak RSS kB | in dtype |',
         '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for c in cells:
        L.append('| {} | {} | {} | {} | {:.0f} | {} | **{}** | {} | {} | {} | {:.0f} | {:.0f} | `{}` |'
                 .format(c['architecture'], c['technique'],
                         c['level'] if c['level'] is not None else '—', c['n_artifacts'],
                         c['file_bytes'],
                         fmt(c.get('size_vs_fp32'), 3) + '×',
                         fmt(c['per_flow_us']), fmt(c['per_flow_p95_us']),
                         fmt(c.get('per_flow_vs_fp32'), 3) + '×',
                         fmt(c['invoke_us']),
                         c['throughput_1024'], c['peak_rss_kb'], c['input_dtype']))
    L += ['', '## 2. Does pruning measure identically on hardware?', '',
          'Phase 2 found pruned artifacts are the **same size** as their fp32 parent with '
          '**different hashes** — sparse weights stored densely. The prediction is that pruning '
          'costs nothing and buys nothing on this hardware. Tested, not assumed '
          '(noise threshold {:.0%} relative):'.format(NOISE_REL), '',
          '| Arch | Level | Δbytes | fp32 per-flow µs | pruned per-flow µs | rel diff | '
          'size identical | latency within noise | prediction held |',
          '|---|---|---|---|---|---|---|---|---|']
    for t in prune_tests:
        L.append('| {} | {} | {:+.0f} | {} | {} | {:.2%} | {} | {} | {} |'.format(
            t['architecture'], t['level'], t['d_file_bytes'],
            fmt(t['fp32_per_flow_us']), fmt(t['prune_per_flow_us']), t['rel_diff_per_flow'],
            'yes' if t['size_identical'] else '**NO**',
            'yes' if t['latency_within_noise'] else '**NO**',
            '**yes**' if t['prediction_held'] else '**NO**'))
    held = sum(1 for t in prune_tests if t['prediction_held'])
    L += ['', '**{} of {} pruning cells behave exactly as Phase 2 predicted.** {}'.format(
        held, len(prune_tests),
        'Pruning is confirmed to be an accuracy intervention only on this pipeline: it buys nothing '
        'on size, latency or memory, while Phase 3 measured it costing 32 cells their Rule 6 '
        'passes. **On this pipeline pruning is strictly a bad trade.**' if held == len(prune_tests)
        else 'Cells where the prediction failed contradict the dense-kernel assumption and must be '
             'investigated before Phase 2 conclusions are quoted.'), '']

    L += ['## 3. Is the compression worth it? — hardware saving against accuracy cost', '',
          '`d_gap` is **positive when compression cost MORE on the unseen network** — the project '
          'research question. `d_gap` here is averaged over the Phase 3 direction cells for this '
          'architecture/technique/level; `detectable` counts are from Phase 3 and carry its '
          'primary and conservative noise floors.', '',
          '| Arch | Technique | Level | bytes saved | per-flow vs fp32 | mean d_gap | worst d_gap | '
          'ΔROC | detectable (prim/cons) | Rule 6 fp32→variant | verdict |',
          '|---|---|---|---|---|---|---|---|---|---|---|']
    for c in cells:
        a = c.get('accuracy')
        if c['technique'] == 'fp32_tflite':
            continue
        if not a:
            L.append('| {} | {} | {} | {:+.0f} | {} | — | — | — | — | — | *no Phase 3 row* |'.format(
                c['architecture'], c['technique'],
                c['level'] if c['level'] is not None else '—',
                c.get('size_saved_bytes') or 0, fmt(c.get('per_flow_vs_fp32'), 3) + '×'))
            continue
        saved = c.get('size_saved_bytes') or 0
        lat = c.get('per_flow_vs_fp32') or 1.0
        helps_hw = saved > 0 or lat < (1 - NOISE_REL)
        hurts_acc = a['n_detectable_conservative'] > 0 and a['worst_d_gap'] > 0
        if not helps_hw and hurts_acc:
            verdict = '**bad trade** — no hardware gain, real accuracy cost'
        elif not helps_hw:
            verdict = 'no hardware gain'
        elif hurts_acc:
            verdict = '**trade-off** — saves bytes, costs cross-network'
        else:
            verdict = '**free** — saves bytes, no established accuracy cost'
        note = ' *(via `{}`)*'.format(a['from_phase3_technique']) if a['substituted_sibling'] else ''
        L.append('| {} | {}{} | {} | {:+.0f} | {} | {:+.4f} | {:+.4f} | {:+.4f} | {}/{} of {} | {}→{} | {} |'
                 .format(c['architecture'], c['technique'], note,
                         c['level'] if c['level'] is not None else '—',
                         saved, fmt(lat, 3) + '×',
                         a['mean_d_gap'], a['worst_d_gap'], a['mean_d_roc_cross'],
                         a['n_detectable'], a['n_detectable_conservative'],
                         a['n_direction_cells'],
                         a['rule6_passes_fp32'], a['rule6_passes'], verdict))
    rss = [c['peak_rss_kb'] for c in cells]
    big = max(c['file_bytes'] for c in cells)
    small_f = next((c for c in cells if c['architecture'] == '32,16'
                    and c['technique'] == 'fp32_tflite'), None)
    small_q = next((c for c in cells if c['architecture'] == '32,16'
                    and c['technique'] == 'ptq_int8'), None)
    L += ['## 4. Memory does not separate the variants — and the as-built prediction is refuted',
          '',
          '`01_PI_AS_BUILT.md` §5 predicted that **model size and memory** would be the resource '
          'metrics most likely to separate variants. Size does. **Memory does not.**',
          '',
          '| | |', '|---|---|',
          '| Peak RSS across all {} cells | **{:,.0f} – {:,.0f} kB** |'.format(
              len(cells), min(rss), max(rss)),
          '| Spread | {:,.0f} kB = **{:.2f}%** of the total |'.format(
              max(rss) - min(rss), (max(rss) - min(rss)) / min(rss) * 100),
          '| Largest model in the study | {:.1f} kB |'.format(big / 1024),
          '| Runtime baseline vs largest model | **~{:.0f}×** |'.format(min(rss) / (big / 1024)),
          '',
          'The Python + numpy + LiteRT runtime costs ~{:.0f} MB resident. Every model in this study '
          'is between 4 and 48 kB. **The interpreter is roughly {:.0f}× the thing it interprets**, so '
          'no amount of weight compression moves the resident footprint in a way a deployment would '
          'notice.'.format(min(rss) / 1024, min(rss) / (big / 1024)),
          '',
          '⚠️ **And the small differences that do appear are not model-attributable — this '
          'measurement is confounded.** Two reasons, both verified in the data:',
          '']
    if small_f and small_q:
        L += ['1. They do not track model size. `32,16 ptq_int8` is **{:.1f} kB smaller** on disk '
              'than `32,16 fp32_tflite` yet shows **{:,.0f} kB MORE** peak RSS. A real size effect '
              'cannot have that sign.'.format(
                  (small_f['file_bytes'] - small_q['file_bytes']) / 1024,
                  small_q['peak_rss_kb'] - small_f['peak_rss_kb'])]
    L += ['2. Each artifact is measured in a child forked from a parent whose own footprint grows '
          'as it accumulates records, so the child’s `VmHWM` inherits the parent state at fork '
          'time. RSS therefore drifts upward with run order independently of the model.',
          '',
          '**So the honest claim is the baseline-dominance one, which the confound does not touch: '
          'resident memory is ~{:.0f} MB regardless of compression.** Per-variant RSS figures in '
          'the table above should be read as "all about {:.0f} MB", not as precise per-model values. '
          'A clean measurement needs RSS sampled across interpreter construction in a fresh '
          'process; that is a refinement for pass 2, not a reason to re-run pass 1, because it '
          'cannot change the {:.0f}× conclusion.'.format(
              min(rss) / 1024, min(rss) / 1024, min(rss) / (big / 1024)),
          '']

    ov = OVERHEAD if OVERHEAD.exists() else None
    if ov:
        o = json.loads(ov.read_text())
        L += ['## 5. Why `ptq_int8_io` is slow per flow — and why that is NOT a property of int8',
              '',
              'The table above shows `ptq_int8_io` at several times the per-flow latency of its '
              'float-I/O sibling, while its `invoke()` is *faster* and its batched throughput is '
              'the **best** of any variant. Those cannot all be true of the model, so the cost is '
              'elsewhere. `probe_int8io_overhead.py` isolates it '
              '(`results_int8io_overhead.json`, {} reps):'.format(o['reps']),
              '',
              '| Step | µs |', '|---|---|',
              '| client-side quantize, **numpy** (as the benchmark implements it) | {:.2f} |'.format(
                  o['numpy_quantize_us']),
              '| client-side quantize, **scalar Python** | {:.2f} |'.format(o['scalar_quantize_us']),
              '| client-side quantize, buffered numpy (no temporaries) | {:.2f} |'.format(
                  o['buffered_numpy_quantize_us']),
              '| client-side dequantize of the output | {:.2f} |'.format(o['dequantize_us']),
              '| **the inference itself** (`set_tensor`+`invoke`+`get_tensor`) | **{:.2f}** |'.format(
                  o['pure_inference_us']),
              '| **float-I/O sibling, whole per-flow call** | **{:.2f}** |'.format(
                  o['float_io_per_flow_us']),
              '',
              '**The conversion costs {:.1f}× the inference as implemented, and still {:.1f}× with '
              'the cheapest version tried.** Meanwhile the float-I/O graph performs the *same* '
              'quantization internally for **{:.2f} µs** — the difference between its full per-flow '
              'call and raw inference. Doing it in Python costs **{:.0f}× more** than letting the '
              'graph do it.'.format(
                  o['conversion_over_inference_as_implemented'],
                  o['conversion_over_inference_best'],
                  o['float_io_overhead_vs_pure_inference_us'],
                  o['conversion_as_implemented_us'] / max(o['float_io_overhead_vs_pure_inference_us'],
                                                          1e-9)),
              '',
              '**Two conclusions, and the first is a deployment recommendation:**',
              '',
              '1. **For per-flow inference, deploy the float-I/O int8 artifact, not int8-I/O.** It '
              'is the same int8 arithmetic in the same size class, with the conversion inside the '
              'graph at effectively zero cost. int8-I/O only pays off **batched**, where the '
              'conversion amortises — and there it is the fastest variant measured.',
              '2. **numpy is {:.1f}× SLOWER than plain Python arithmetic here.** At 6 features, '
              'numpy per-call overhead (~20 µs on this board) dominates completely. This is a '
              'property of tiny tensors on a slow CPU, and it is the same scale effect that makes '
              'compression unmeasurable on the small architecture.'.format(o['numpy_vs_scalar_ratio']),
              '',
              '⚠️ **The `{:.3f}×` figure in the cost table is therefore implementation-attributable, '
              'not intrinsic.** It is reported as measured because a deployment written the obvious '
              'way would pay it, but it must never be quoted as "int8 is slower".'.format(
                  next((c.get('per_flow_vs_fp32') or 0 for c in cells
                        if c['technique'] == 'ptq_int8_io' and c['architecture'] == '128,64,32'), 0)),
              '']
    if rejected:
        L += ['## 6. Discarded runs', '',
              '| Artifact | why |', '|---|---|']
        for r in rejected:
            why = r.get('error') or 'board not in a clean state (live throttle or sub-nominal clock)'
            L.append('| `{}` | {} |'.format(r.get('artifact', '?'), why))
    else:
        L += ['## 6. Discarded runs', '',
              '**None.** All {} artifacts were measured with live throttle bits clear and the ARM '
              'clock at nominal at both ends of every run.'.format(
                  bench['n_records'] - bench['n_discarded']), '']
    return '\n'.join(L) + '\n'


def main():
    bench, accepted, rejected = load()
    cells = build_cells(accepted)
    base = baselines(cells)
    add_relatives(cells, base)
    prune_tests = prune_identity_test(cells, base)
    cells, data_version = join_accuracy(cells)
    OUT_JSON.write_text(json.dumps({
        'generated_from': BENCH.name,
        'accuracy_from': str(PHASE3.relative_to(HERE.parents[1])) if PHASE3.exists() else None,
        'phase3_data_version': data_version,
        'noise_rel': NOISE_REL,
        'n_accepted': len(accepted), 'n_rejected': len(rejected),
        'cells': cells, 'prune_identity_test': prune_tests,
    }, indent=1))
    with open(OUT_MD, 'w', encoding='utf-8', newline='\n') as f:
        f.write(md(bench, cells, prune_tests, rejected, data_version))
    held = sum(1 for t in prune_tests if t['prediction_held'])
    print('{} cells from {} accepted artifacts ({} rejected)'.format(
        len(cells), len(accepted), len(rejected)))
    print('pruning prediction held in {} of {} cells'.format(held, len(prune_tests)))
    print('wrote {} and {}'.format(OUT_JSON.name, OUT_MD.name))


if __name__ == '__main__':
    main()
