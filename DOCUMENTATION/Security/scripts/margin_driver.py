"""Margin measurement driver. RUNS ON THE PC. Emits UNAGGREGATED per-flow records.

Implements `02_MARGIN_SPEC.md`. Answers: how far into the feasible cone must a flow travel before
the model calls it benign, and does compression shorten that distance?

Design notes that are not obvious from the code:

* **`harness.py` is used UNCHANGED.** The only adaptation is an `lru_cache` wrapped around
  `h.load_pool` *in this file*, exactly as Phases 2 and 3 did, so the 250k-row target parquets are
  not re-read once per variant. The file on disk stays byte-identical (acceptance criterion 3).

* **The bisection is BATCHED, with a per-flow epsilon vector.** `mde_pilot.TFLiteAdapter` builds a
  fresh `tf.lite.Interpreter` on every `predict` call, so a per-flow loop would cost ~25,000
  interpreter constructions per variant. Instead every flow carries its own current epsilon and one
  `predict` call scores all of them. Total: len(EXPANSION) + BISECT_ROUNDS batched calls per cell.

* **Monotonicity of the flip in epsilon is NOT assumed.** A quantized or tree model can be
  non-monotonic in its score. `eps_star` is therefore defined as the FIRST flip found by this
  procedure, and that definition travels with every reported number.

* **Measuring geometry is not the same as adversary capability.** This search queries the model,
  which would contradict `01_THREAT_MODEL.md` section 3.2 if it were an attack. It is not: it is us
  measuring a property of the model. The no-feedback constraint binds the *evasion* experiment.

Usage:
    python margin_driver.py --smoke          # the eps=0 reproduction gate only, 1 cell
    python margin_driver.py                  # the full grid per 02_MARGIN_SPEC.md section 5.1
"""
import argparse
import functools
import json
import os
import sys
import time
from pathlib import Path

os.environ['TF_USE_LEGACY_KERAS'] = '1'          # TFMOT needs Keras 2. Before importing TF.

import numpy as np                                                          # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                                      # DOCUMENTATION/
sys.path.insert(0, str(ROOT / 'Phase 1' / 'scripts'))
sys.path.insert(0, str(ROOT / 'Phase 2' / 'scripts'))

import harness as h                                                         # noqa: E402
import compression_sweep as cs                                              # noqa: E402
from mde_pilot import TFLiteAdapter                                         # noqa: E402
import perturb as P                                                         # noqa: E402

# Don't re-read 250k-row parquets once per variant. harness.py itself is untouched.
h.load_pool = functools.lru_cache(maxsize=16)(h.load_pool)


class CachedTFLiteAdapter:
    """TFLiteAdapter, but the Interpreter is built ONCE instead of per predict() call.

    `mde_pilot.TFLiteAdapter` constructs a fresh `tf.lite.Interpreter` every call, which is correct
    and harmless for Phase 1/3 usage (one call per evaluation). The margin search makes ~500 calls
    per variant, so that construction becomes the dominant cost.

    This is a DRIVER-LOCAL adaptation, exactly like the `lru_cache` above: `mde_pilot.py` and
    `harness.py` stay byte-identical. Numerical behaviour is unchanged -- same model content, same
    `set_tensor`/`invoke`/`get_tensor` sequence -- and `verify_margin.py` checks that this adapter
    and the original agree to float64 exactness before any result is trusted.
    """

    def __init__(self, tflite_bytes):
        import tensorflow as tf
        self.tf = tf
        self.tflite_bytes = tflite_bytes
        self._interp = tf.lite.Interpreter(model_content=tflite_bytes)
        self._n = None

    def _ensure(self, n, n_feat):
        if self._n == n:
            return
        inp = self._interp.get_input_details()[0]
        self._interp.resize_tensor_input(inp['index'], [n, n_feat])
        self._interp.allocate_tensors()
        self._n = n

    def predict(self, X, verbose=0):
        X = np.asarray(X, dtype=np.float32)
        self._ensure(X.shape[0], X.shape[1])
        inp = self._interp.get_input_details()[0]
        out = self._interp.get_output_details()[0]
        self._interp.set_tensor(inp['index'], X)
        self._interp.invoke()
        return self._interp.get_tensor(out['index']).reshape(-1, 1)

ZOO = ROOT / 'Phase 2' / 'models'
ACC = ROOT / 'Phase 2' / 'scripts'

SAMPLE_SEED = 7
N_SUBSAMPLE = 2048
# Expansion bracket, then bisection inside the bracket that first flips. Spec section 4.2.
EXPANSION = (0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0, 25.0, 50.0, 100.0)
BISECT_ROUNDS = 10

DIRECTIONS = {
    'Bot-IoT': ['IoT-23', 'TON_IoT'],
    'NF-BoT-IoT': ['NF-ToN-IoT'],
    'NF-ToN-IoT': ['NF-CIC2018'],
}
ARCH_TO_CFGKEY = {'128,64,32': 'mlp', '32,16': 'mlp_reference'}

# Spec section 5.1. ptq_int8_io excluded: Phase 4 deployment artifact, shown accuracy-identical to
# its float-I/O sibling by Phase 3/scripts/verify_int8io_equivalence.py.
WANT = {
    ('keras_mlp', '128,64,32'): [('fp32_tflite', None), ('ptq_int8', None), ('qat_int8', None),
                                 ('prune', 0.8), ('prune_then_int8', 0.8)],
    ('keras_mlp', '32,16'): [('fp32_tflite', None), ('ptq_int8', None), ('qat_int8', None),
                             ('prune', 0.8), ('prune_then_int8', 0.8)],
    ('decision_tree', 'default'): [('fp32', None), ('ccp', 0.4), ('ccp', 0.6), ('ccp', 0.8)],
    ('logistic_regression', 'default'): [('fp32', None), ('wq_int8', None)],
}
MAX_SEEDS = {'keras_mlp': 10, 'decision_tree': 3, 'logistic_regression': 3}

_ctx = {}


def mlp_ctx(source, seed, cfg_key):
    k = (source, seed, cfg_key)
    if k not in _ctx:
        _ctx[k] = cs.load_mlp_context(source, seed, cfg_key)
    return _ctx[k]


def load_accounting():
    out = []
    for f in ('results_compression_accounting.json',
              'results_compression_accounting_mlp32.json'):
        p = ACC / f
        if p.exists():
            out += json.loads(p.read_text())['variants']
    return out


def select_variants(accounting, limit_seeds=None):
    sel = []
    for v in accounting:
        key = (v['family'], v.get('architecture', 'default'))
        if key not in WANT:
            continue
        if (v['technique'], v['level']) not in WANT[key]:
            continue
        cap = limit_seeds or MAX_SEEDS[v['family']]
        if v['seeds']['model'] >= cap:
            continue
        sel.append(v)
    sel.sort(key=lambda v: (v['family'], v.get('architecture', 'default'), v['technique'],
                            v['level'] if v['level'] is not None else -1,
                            v['source'], v['seeds']['model']))
    return sel


def artifact_path(v):
    name = v['artifact']
    if '(Phase 1' in name:
        return h.MODELS_DIR / name.split(' ')[0]
    return ZOO / name


def load_variant(v):
    """A harness.TrainedModel for this variant, mirroring Phase 3's loader."""
    fam, src, seeds = v['family'], v['source'], v['seeds']
    path = artifact_path(v)
    if not path.exists():
        return None, 'artifact missing: {}'.format(path.name)
    if fam == 'keras_mlp':
        cfg = ARCH_TO_CFGKEY.get(v['architecture'])
        if cfg is None:
            return None, 'unknown architecture {}'.format(v['architecture'])
        model = CachedTFLiteAdapter(path.read_bytes())
        prep, scaler = h.smoothfeat, mlp_ctx(src, seeds['model'], cfg)['scaler']
    elif fam == 'logistic_regression':
        import joblib
        blob = joblib.load(path)
        model, prep, scaler = blob['model'], h.smoothfeat, blob.get('scaler')
    elif fam == 'decision_tree':
        import joblib
        blob = joblib.load(path)
        model, prep, scaler = blob['model'], h.treeprep, None
    else:
        return None, 'unknown family {}'.format(fam)
    thr = v.get('source_calibrated_threshold')
    if thr is None or (isinstance(thr, float) and np.isnan(thr)):
        thr = 0.5
    tm = h.TrainedModel(family=fam, source=src, architecture=v['architecture'], seeds=seeds,
                        base_model_id=v['variant_id'], n_params=v.get('params_total') or 0,
                        model=model, prep_fn=prep, scaler=scaler,
                        calib_threshold=float(thr), data_version=v['data_version'])
    return tm, None


def score(tm, df):
    """Preprocess and score a raw dataframe, exactly as harness.evaluate does internally."""
    X = tm.prep_fn(df)
    if tm.scaler is not None:
        X = tm.scaler.transform(X)
    return np.asarray(h.predict_proba(tm.model, tm.family, X), dtype=np.float64)


def eval_pool(tm, pool_name, same_network):
    """Return (raw dataframe, labels) for the evaluation pool, matching harness.evaluate."""
    if same_network:
        from sklearn.model_selection import train_test_split
        df = h.load_pool('source', pool_name)
        y_all = df.y.values.astype(int)
        idx = np.arange(len(df))
        _, idx_test = train_test_split(idx, test_size=h.CALIB_FRACTION,
                                       random_state=tm.seeds['split'], stratify=y_all)
        return df.iloc[idx_test], y_all[idx_test]
    df = h.load_pool('target', pool_name)       # Rule 3b: as-is, never deduplicated
    return df, df.y.values.astype(int)


def find_margins(tm, df_elig, direction, tau):
    """Batched search for eps* on every eligible row. Returns (eps_star, n_calls).

    eps_star is np.inf where no eps in EXPANSION flipped the row.
    """
    n = len(df_elig)
    lo = np.zeros(n)                     # highest eps known NOT to flip
    hi = np.full(n, np.inf)              # lowest eps known TO flip
    calls = 0
    for e in EXPANSION:
        todo = ~np.isfinite(hi)
        if not todo.any():
            break
        sub = df_elig[todo]
        pr = score(tm, P.perturb(sub, direction, float(e)))
        calls += 1
        flipped = pr < tau
        idx = np.where(todo)[0]
        hi[idx[flipped]] = e
        lo[idx[~flipped]] = e
    # bisect only rows that flipped somewhere
    br = np.isfinite(hi)
    for _ in range(BISECT_ROUNDS):
        if not br.any():
            break
        mid = np.where(br, (lo + np.where(br, hi, 0.0)) / 2.0, 0.0)
        sub = df_elig[br]
        pr = score(tm, P.perturb(sub, direction, mid[br]))
        calls += 1
        flipped = pr < tau
        idx = np.where(br)[0]
        hi[idx[flipped]] = mid[idx[flipped]]
        lo[idx[~flipped]] = mid[idx[~flipped]]
    return hi, calls


def run_cell(tm, v, pool_name, same_network, rng, thresholds):
    """One (variant, pool) cell. Emits per-flow records for every direction x threshold."""
    df, y = eval_pool(tm, pool_name, same_network)
    proba0 = score(tm, df)

    # Rule 6 at eps=0, for the reproduction gate and for spec section 5.5
    from sklearn.metrics import f1_score, roc_auc_score
    bl = float(h.trivial_baseline(y))
    roc = float(roc_auc_score(y, proba0)) if len(np.unique(y)) > 1 else float('nan')
    f1_05 = float(f1_score(y, (proba0 >= 0.5).astype(int), average='macro', zero_division=0))
    f1_cal = float(f1_score(y, (proba0 >= tm.calib_threshold).astype(int),
                            average='macro', zero_division=0))
    base = {
        'variant_id': v['variant_id'], 'family': v['family'],
        'architecture': v.get('architecture', 'default'),
        'technique': v['technique'], 'level': v['level'],
        'source': v['source'], 'pool': pool_name,
        'kind': 'same' if same_network else 'cross',
        'seeds': v['seeds'], 'seed': v['seeds']['model'],
        'data_version': v['data_version'],
        'n_pool_rows': int(len(df)), 'n_attack_rows': int((y == 1).sum()),
        'macro_f1_at_0.5': round(f1_05, 4), 'macro_f1_at_source_threshold': round(f1_cal, 4),
        'roc_auc': round(roc, 4), 'trivial_baseline': round(bl, 4),
        'pass_rule6': bool(f1_05 > bl + 0.02 and roc > 0.55),
        'source_calibrated_threshold': float(tm.calib_threshold),
    }

    out = []
    for thr_name, tau in thresholds:
        # eligible: attack rows the UNPERTURBED model already catches (spec section 4.1).
        elig_mask = (y == 1) & (proba0 >= tau)
        n_elig_all = int(elig_mask.sum())
        if n_elig_all == 0:
            out.append(dict(base, threshold=thr_name, tau=float(tau),
                            n_eligible=0, _note='no correctly-detected attack rows at this '
                                                'threshold; nothing to measure'))
            continue
        idx = np.where(elig_mask)[0]
        if len(idx) > N_SUBSAMPLE:
            idx = np.sort(rng.choice(idx, size=N_SUBSAMPLE, replace=False))
        df_elig = df.iloc[idx]
        for dname in ('all', 'dur', 'byt', 'pkt'):
            eps, calls = find_margins(tm, df_elig, dname, tau)
            reach = np.isfinite(eps)
            rec = dict(base, threshold=thr_name, tau=float(tau), direction=dname,
                       n_eligible_pool=n_elig_all, n_eligible=int(len(idx)),
                       n_reachable=int(reach.sum()),
                       frac_unreachable=float(1.0 - reach.mean()),
                       model_calls=int(calls),
                       eps_star=[None if not np.isfinite(e) else round(float(e), 6) for e in eps])
            out.append(rec)
    return out


def main():
    global N_SUBSAMPLE
    ap = argparse.ArgumentParser()
    ap.add_argument('--smoke', action='store_true',
                    help='eps=0 reproduction gate on one cell, no margin search')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--seeds', type=int, default=0, help='cap seeds per family (default: spec)')
    ap.add_argument('--subsample', type=int, default=N_SUBSAMPLE)
    ap.add_argument('--out', default='results_margin_records.json')
    ap.add_argument('--fresh', action='store_true',
                    help='ignore any existing output and start over')
    a = ap.parse_args()

    N_SUBSAMPLE = a.subsample

    acc = load_accounting()
    variants = select_variants(acc, a.seeds or None)

    if a.smoke:
        # Acceptance criterion 1: with no perturbation, reproduce Phase 3 exactly.
        tgt = json.loads((ROOT / 'Phase 3' / 'scripts'
                          / 'results_phase3_summary.json').read_text())
        want = [v for v in variants
                if v['family'] == 'keras_mlp' and v['architecture'] == '128,64,32'
                and v['technique'] == 'fp32_tflite' and v['source'] == 'Bot-IoT'
                and v['seeds']['model'] == 0][:1]
        if not want:
            sys.exit('smoke: could not find the reference variant')
        v = want[0]
        tm, err = load_variant(v)
        if err:
            sys.exit('smoke: ' + err)
        df, y = eval_pool(tm, 'IoT-23', False)
        pr = score(tm, df)
        from sklearn.metrics import f1_score, roc_auc_score
        f1 = round(float(f1_score(y, (pr >= 0.5).astype(int), average='macro', zero_division=0)), 4)
        roc = round(float(roc_auc_score(y, pr)), 4)
        ref = [r for r in tgt['paired_rows']
               if r['variant_id'] == v['variant_id'] and r.get('target') == 'IoT-23']
        print('eps=0 GATE  Bot-IoT -> IoT-23  {}'.format(v['variant_id']))
        print('  this driver      : macro-F1 {:.4f}  ROC-AUC {:.4f}'.format(f1, roc))
        if ref:
            r = ref[0]
            print('  Phase 3 reference: macro-F1 {:.4f}  ROC-AUC {:.4f}'
                  .format(r['cross_f1'], r['cross_roc']))
            print('  difference       : {:+.6f} / {:+.6f}'
                  .format(f1 - r['cross_f1'], roc - r['cross_roc']))
            print('  GATE:', 'PASS' if abs(f1 - r['cross_f1']) < 1e-4
                  and abs(roc - r['cross_roc']) < 1e-4 else 'FAIL')
        else:
            print('  (no Phase 3 paired row matched; comparing against the cells table instead)')
            cells = [c for c in tgt['cells']
                     if c['family'] == 'keras_mlp' and c['architecture'] == '128,64,32'
                     and c['technique'] == 'fp32_tflite' and c['target'] == 'IoT-23']
            for c in cells:
                print('  cell mean_cross_f1 {:.4f}  mean_cross_roc {:.4f}  n={}'
                      .format(c['mean_cross_f1'], c['mean_cross_roc'], c['n_seeds']))
        return

    if a.limit:
        variants = variants[:a.limit]
    rng = np.random.default_rng(SAMPLE_SEED)
    records, t0 = [], time.time()

    outp = Path(a.out)
    if not outp.is_absolute():
        outp = HERE / outp

    # RESUME. The first attempt at this run was killed at variant 28 of 354 and lost everything,
    # because results were written only at the end. The payload is now flushed after every variant
    # and completed variants are skipped on restart, so a kill costs at most one variant.
    done = set()
    if outp.exists() and not a.fresh:
        try:
            prev = json.loads(outp.read_text())
            records = prev.get('records', [])
            done = {r['variant_id'] for r in records}
            print('resuming: {} records on disk, {} variants already complete'
                  .format(len(records), len(done)))
        except Exception as e:
            print('could not resume ({}); starting fresh'.format(e))
            records, done = [], set()

    def flush():
        payload = {
            'generated_by': 'margin_driver.py',
            'spec': 'DOCUMENTATION/Security/02_MARGIN_SPEC.md',
            'threat_model': 'DOCUMENTATION/Security/01_THREAT_MODEL.md',
            'cone': P.cone_summary(),
            'sample_seed': SAMPLE_SEED, 'n_subsample': N_SUBSAMPLE,
            'expansion_grid': list(EXPANSION), 'bisect_rounds': BISECT_ROUNDS,
            'eps_star_definition': 'the FIRST flip found by the expansion+bisection of spec '
                                   'section 4.2; monotonicity of the flip in eps is not assumed',
            'geometry_not_capability': 'this search queries the model. That is us measuring a '
                                       'property of the model, NOT the adversary acting -- the '
                                       'no-feedback constraint of 01_THREAT_MODEL.md s3.2 binds '
                                       'the evasion experiment, not this measurement.',
            'adapter_note': 'keras_mlp variants use a driver-local CachedTFLiteAdapter, verified '
                            'bit-identical to mde_pilot.TFLiteAdapter; harness.py and '
                            'mde_pilot.py are byte-identical on disk.',
            'n_variants_selected': len(variants),
            'n_variants_complete': len({r['variant_id'] for r in records}),
            'complete': len({r['variant_id'] for r in records}) >= len(variants),
            'elapsed_s': time.time() - t0,
            'n_records': len(records), 'records': records,
        }
        # Atomic write, but os.replace raises PermissionError (WinError 5) on Windows if the
        # target is open by ANY process -- an editor, a status check, the indexer. That killed a
        # run at variant 175. Retry with backoff; if it still fails, leave the .tmp in place
        # rather than crash, because a valid .tmp is recoverable and a dead run is not.
        tmp = outp.with_suffix('.tmp')
        tmp.write_text(json.dumps(payload, indent=1))
        for attempt in range(6):
            try:
                tmp.replace(outp)
                break
            except PermissionError:
                if attempt == 5:
                    print('  WARNING: could not replace {} after 6 tries; the newer data is in '
                          '{} and will be promoted on the next successful flush'
                          .format(outp.name, tmp.name))
                    break
                time.sleep(0.5 * (attempt + 1))
        return payload

    print('{} variants selected ({} to do); subsample {} flows/cell'
          .format(len(variants), len(variants) - len(done), N_SUBSAMPLE))
    for i, v in enumerate(variants, 1):
        if v['variant_id'] in done:
            continue
        tm, err = load_variant(v)
        if err:
            print('  [{}/{}] SKIP {}'.format(i, len(variants), err))
            continue
        # same-network reports fixed-0.5 only; the calibrated threshold would be fitted and tested
        # on identical rows (spec section 4.3, following Phase 3's restriction).
        for pool_name, same in [(v['source'], True)] + [(t, False) for t in
                                                        DIRECTIONS[v['source']]]:
            thr = [('fixed_0.5', 0.5)] if same else [('fixed_0.5', 0.5),
                                                     ('source_calibrated', tm.calib_threshold)]
            recs = run_cell(tm, v, pool_name, same, rng, thr)
            records += recs
            r0 = next((r for r in recs if r.get('direction') == 'all'
                       and r['threshold'] == 'fixed_0.5'), None)
            if r0:
                print('  [{}/{}] {:17} {:16} {:4} {:11} {:5}->{:11} | elig {:5} | '
                      'unreach {:5.1f}% | calls {}'.format(
                          i, len(variants), v['family'], v['technique'], str(v['level']),
                          v.get('architecture', 'default'), r0['kind'], pool_name,
                          r0['n_eligible'], r0['frac_unreachable'] * 100, r0['model_calls']))
        flush()
    payload = flush()
    print('\n{} records in {:.0f} s -> {}'.format(len(records), payload['elapsed_s'], a.out))


if __name__ == '__main__':
    main()
