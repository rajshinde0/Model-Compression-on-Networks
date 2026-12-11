"""Evasion sweep driver. RUNS ON THE PC. Emits UNAGGREGATED per-(cell, budget) records.

Implements `03_EVASION_SPEC.md`. The budget grid is FROZEN by `02_MARGIN_SPEC.md` section 6 and is
read from `results_margin_summary.json` rather than typed here, so it cannot drift.

Design notes:

* **Benign rows are scored ONCE per cell.** The threat model perturbs attack rows only, so benign
  predictions are invariant across every budget and direction. Preprocessing and scoring them once
  and re-using the vector removes the dominant cost -- on NF-CIC2018 (88% benign) that is most of
  the work. Rule 6 still sees the full pool, which is what spec section 5 requires.

* **`harness.py` is used UNCHANGED** -- only an `lru_cache` around `h.load_pool` here, as Phases 2,
  3 and the margin driver all did.

* **Checkpoint after EVERY variant, from the start.** The margin run was killed twice by the
  environment and the first attempt wrote results only at the end, losing everything. Re-running
  this script resumes automatically.

* **The stronger-attacker arm EXCEEDS the threat model** (it queries the model 16 times per flow per
  budget). It is written into a separate field and every consumer must label it as an upper bound.

Usage:
    python evasion_driver.py --smoke        # eps=0 gate only
    python evasion_driver.py               # the full sweep per spec section 5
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
sys.path.insert(0, str(HERE))

import harness as h                                                         # noqa: E402
import perturb as P                                                         # noqa: E402
from margin_driver import (CachedTFLiteAdapter, load_accounting, select_variants,   # noqa: E402
                           load_variant, DIRECTIONS, SAMPLE_SEED)

h.load_pool = functools.lru_cache(maxsize=16)(h.load_pool)

MARGIN_SUMMARY = HERE / 'results_margin_summary.json'
SINGLE_AXIS_GRID_INDEX = 2        # spec section 5: single-axis arm uses grid point 3 (eps = 1.6)
N_SEARCH = 16                     # spec section 2.5 stronger-attacker queries per flow per budget
SEARCH_SUBSAMPLE = 8192           # spec section 5
ROC_FLAT = 0.01                   # spec section 4.2 calibration-vs-capacity threshold


def frozen_grid():
    """Read the grid from the margin output. NEVER hard-code or re-derive it."""
    if not MARGIN_SUMMARY.exists():
        sys.exit('missing {} -- the budget grid is derived by the margin analysis and must not '
                 'be invented here'.format(MARGIN_SUMMARY.name))
    g = json.loads(MARGIN_SUMMARY.read_text())['evasion_budget_grid']
    return list(g['grid']), g


def rule6(y, proba, tau):
    from sklearn.metrics import f1_score, roc_auc_score
    bl = float(h.trivial_baseline(y))
    roc = float(roc_auc_score(y, proba)) if len(np.unique(y)) > 1 else float('nan')
    f1 = float(f1_score(y, (proba >= tau).astype(int), average='macro', zero_division=0))
    return {'macro_f1': round(f1, 6), 'roc_auc': round(roc, 6),
            'trivial_baseline': round(bl, 6),
            'pass_rule6': bool(f1 > bl + 0.02 and roc > 0.55)}


class Cell:
    """One (variant, evaluation pool). Caches the benign half, which never moves."""

    def __init__(self, tm, pool_name, same_network):
        if same_network:
            from sklearn.model_selection import train_test_split
            df = h.load_pool('source', pool_name)
            y_all = df.y.values.astype(int)
            idx = np.arange(len(df))
            _, idx_test = train_test_split(idx, test_size=h.CALIB_FRACTION,
                                           random_state=tm.seeds['split'], stratify=y_all)
            df, y = df.iloc[idx_test], y_all[idx_test]
        else:
            df = h.load_pool('target', pool_name)       # Rule 3b: as-is, never deduplicated
            y = df.y.values.astype(int)
        self.tm = tm
        self.y = y
        self.atk_mask = (y == 1)
        self.df_atk = df[self.atk_mask]
        self.df_ben = df[~self.atk_mask]
        self.n = len(df)
        # benign predictions are invariant: the adversary never touches benign flows
        self.proba_ben = self._score(self.df_ben) if len(self.df_ben) else np.empty(0)
        self.proba_atk0 = self._score(self.df_atk) if len(self.df_atk) else np.empty(0)

    def _score(self, d):
        X = self.tm.prep_fn(d)
        if self.tm.scaler is not None:
            X = self.tm.scaler.transform(X)
        return np.asarray(h.predict_proba(self.tm.model, self.tm.family, X), dtype=np.float64)

    def full(self, proba_atk):
        """Reassemble the whole-pool prediction vector from a perturbed attack half."""
        out = np.empty(self.n, dtype=np.float64)
        out[self.atk_mask] = proba_atk
        out[~self.atk_mask] = self.proba_ben
        return out

    def score_perturbed(self, direction, eps):
        if not len(self.df_atk):
            return np.empty(0)
        return self._score(P.perturb(self.df_atk, direction, eps))


def evasion_rate(proba0, proba_eps, tau):
    """Spec section 4.1: missed-at-eps / detected-at-zero. A flow already missed does not count."""
    detected = proba0 >= tau
    n_det = int(detected.sum())
    if n_det == 0:
        return None, 0, 0
    missed = detected & (proba_eps < tau)
    return float(missed.sum()) / n_det, int(missed.sum()), n_det


def label_effect(d_roc, d_f1):
    """Spec section 4.2's labelling rule, plus the backfire case the smoke run revealed.

    Evasion is NOT monotonic in eps: the cone is upward-only and models have bounded decision
    regions, so pushing a flow far enough can carry it back into the attack region. An attack that
    raises macro-F1 is therefore an expected outcome, not a bug -- it means the perturbation helped
    the detector. Labelling it 'investigate' would cry wolf on a normal result.
    """
    if abs(d_f1) < 1e-9:
        return 'no change'
    if d_f1 > 0:
        return 'ATTACK BACKFIRED (F1 rose — perturbation pushed flows deeper into the attack region)'
    if abs(d_roc) < ROC_FLAT:
        return 'CALIBRATION effect (ROC flat, fixed-threshold F1 fell)'
    if d_roc < -ROC_FLAT:
        return 'CAPACITY effect (ROC fell too)'
    return 'INVESTIGATE — ROC rose while F1 fell'


def search_best(cell, eps, rng, n_search, n_sub):
    """Stronger-attacker bound: n_search random in-cone directions per budget, best kept.

    EXCEEDS THE THREAT MODEL -- this adversary gets feedback. Reported as an upper bound only.
    """
    if not len(cell.df_atk):
        return None
    idx = np.arange(len(cell.df_atk))
    if len(idx) > n_sub:
        idx = np.sort(rng.choice(idx, size=n_sub, replace=False))
    sub = cell.df_atk.iloc[idx]
    base = cell.proba_atk0[idx]
    best = None
    for _ in range(n_search):
        u = rng.random(3)
        u = u / max(u.max(), 1e-12)               # scale-free direction inside the cone
        pr = cell._score(P.perturb(sub, tuple(u), float(eps)))
        best = pr if best is None else np.minimum(best, pr)
    r, _, n_det = evasion_rate(base, best, 0.5)
    return {'evasion_rate': r, 'n_detected_at_zero': n_det, 'n_flows': int(len(idx)),
            'n_search': n_search,
            '_warning': 'EXCEEDS THE THREAT MODEL -- query-driven, 01_THREAT_MODEL.md s3.2 '
                        'forbids feedback in the primary setting. Upper bound only.'}


def run_cell(tm, v, pool_name, same, grid, rng, do_search):
    cell = Cell(tm, pool_name, same)
    kind = 'same' if same else 'cross'
    thresholds = ([('fixed_0.5', 0.5)] if same
                  else [('fixed_0.5', 0.5), ('source_calibrated', tm.calib_threshold)])
    base = {
        'variant_id': v['variant_id'], 'family': v['family'],
        'architecture': v.get('architecture', 'default'),
        'technique': v['technique'], 'level': v['level'],
        'source': v['source'], 'pool': pool_name, 'kind': kind,
        'seeds': v['seeds'], 'seed': v['seeds']['model'],
        'data_version': v['data_version'],
        'n_pool_rows': cell.n, 'n_attack_rows': int(cell.atk_mask.sum()),
        'n_benign_rows': int((~cell.atk_mask).sum()),
    }
    out = []
    # The attacker-optimal set is the per-flow UNION across the grid, not the max of per-budget
    # rates. Evasion is non-monotonic in eps -- measured: a flow can evade at eps=1.6 and be
    # detected again at 5.6, 20 and 69 -- and each attacker chooses their OWN padding for their OWN
    # flow. So "ever evaded at any pre-registered budget" is what the adversary achieves; a
    # max-of-rates counts no single budget correctly. Tracked per threshold.
    ever = {}
    # eps = 0 reference, per threshold
    ref = {}
    for tname, tau in thresholds:
        r6 = rule6(cell.y, cell.full(cell.proba_atk0), tau)
        ref[tname] = r6
        out.append(dict(base, threshold=tname, tau=float(tau), direction=None, eps=0.0,
                        evasion_rate=0.0, n_evaded=0,
                        n_detected_at_zero=int((cell.proba_atk0 >= tau).sum()),
                        **r6, label='baseline'))
    # primary arm: full pool, all 6 budgets, 'all' direction
    for tname, tau in thresholds:
        ever[tname] = np.zeros(len(cell.proba_atk0), dtype=bool)
    for e in grid:
        pr = cell.score_perturbed('all', float(e))
        for tname, tau in thresholds:
            ever[tname] |= (cell.proba_atk0 >= tau) & (pr < tau)
            rate, n_ev, n_det = evasion_rate(cell.proba_atk0, pr, tau)
            r6 = rule6(cell.y, cell.full(pr), tau)
            out.append(dict(base, threshold=tname, tau=float(tau), direction='all', eps=float(e),
                            evasion_rate=rate, n_evaded=n_ev, n_detected_at_zero=n_det, **r6,
                            d_macro_f1=round(r6['macro_f1'] - ref[tname]['macro_f1'], 6),
                            d_roc_auc=round(r6['roc_auc'] - ref[tname]['roc_auc'], 6),
                            label=label_effect(r6['roc_auc'] - ref[tname]['roc_auc'],
                                               r6['macro_f1'] - ref[tname]['macro_f1'])))
    # the attacker-optimal union over the grid -- the headline figure
    for tname, tau in thresholds:
        n_det = int((cell.proba_atk0 >= tau).sum())
        out.append(dict(base, threshold=tname, tau=float(tau), direction='all_union',
                        eps=None, evasion_rate=(float(ever[tname].sum()) / n_det) if n_det else None,
                        n_evaded=int(ever[tname].sum()), n_detected_at_zero=n_det,
                        label='ATTACKER-OPTIMAL: per-flow union over the frozen grid. Evasion is '
                              'non-monotonic in eps and each attacker picks their own budget, so '
                              'this is what the adversary achieves. A max of per-budget rates '
                              'understates it.'))

    # single-axis arm: one budget
    e1 = grid[SINGLE_AXIS_GRID_INDEX]
    for dname in ('dur', 'byt', 'pkt'):
        pr = cell.score_perturbed(dname, float(e1))
        for tname, tau in thresholds:
            rate, n_ev, n_det = evasion_rate(cell.proba_atk0, pr, tau)
            r6 = rule6(cell.y, cell.full(pr), tau)
            out.append(dict(base, threshold=tname, tau=float(tau), direction=dname,
                            eps=float(e1), evasion_rate=rate, n_evaded=n_ev,
                            n_detected_at_zero=n_det, **r6,
                            d_macro_f1=round(r6['macro_f1'] - ref[tname]['macro_f1'], 6),
                            d_roc_auc=round(r6['roc_auc'] - ref[tname]['roc_auc'], 6),
                            label=label_effect(r6['roc_auc'] - ref[tname]['roc_auc'],
                                               r6['macro_f1'] - ref[tname]['macro_f1'])))
    # stronger-attacker bound
    if do_search:
        for e in grid:
            s = search_best(cell, float(e), rng, N_SEARCH, SEARCH_SUBSAMPLE)
            if s:
                out.append(dict(base, threshold='fixed_0.5', tau=0.5, direction='search',
                                eps=float(e), label='STRONGER ATTACKER — upper bound', **s))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--smoke', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--seeds', type=int, default=0)
    ap.add_argument('--no-search', action='store_true',
                    help='skip the stronger-attacker arm (spec section 5 drops it first if the '
                         'run exceeds 120 min)')
    ap.add_argument('--search-variants', type=int, default=0,
                    help='restrict the stronger-attacker arm to the first N variants')
    ap.add_argument('--out', default='results_evasion_records.json')
    ap.add_argument('--fresh', action='store_true')
    a = ap.parse_args()

    grid, gmeta = frozen_grid()
    acc = load_accounting()
    variants = select_variants(acc, a.seeds or None)

    if a.smoke:
        v = [x for x in variants if x['family'] == 'keras_mlp'
             and x['architecture'] == '128,64,32' and x['technique'] == 'fp32_tflite'
             and x['source'] == 'Bot-IoT' and x['seeds']['model'] == 0][0]
        tm, err = load_variant(v)
        if err:
            sys.exit('smoke: ' + err)
        cell = Cell(tm, 'IoT-23', False)
        r6 = rule6(cell.y, cell.full(cell.proba_atk0), 0.5)
        p3 = json.loads((ROOT / 'Phase 3' / 'scripts'
                         / 'results_phase3_summary.json').read_text())
        ref = [r for r in p3['paired_rows']
               if r['variant_id'] == v['variant_id'] and r.get('target') == 'IoT-23'][0]
        print('eps=0 GATE  Bot-IoT -> IoT-23  {}'.format(v['variant_id']))
        print('  this driver      : macro-F1 {:.4f}  ROC-AUC {:.4f}'.format(
            r6['macro_f1'], r6['roc_auc']))
        print('  Phase 3 reference: macro-F1 {:.4f}  ROC-AUC {:.4f}'.format(
            ref['cross_f1'], ref['cross_roc']))
        print('  difference       : {:+.6f} / {:+.6f}'.format(
            r6['macro_f1'] - ref['cross_f1'], r6['roc_auc'] - ref['cross_roc']))
        print('  GATE:', 'PASS' if abs(r6['macro_f1'] - ref['cross_f1']) < 1e-4
              and abs(r6['roc_auc'] - ref['cross_roc']) < 1e-4 else 'FAIL')
        print('  frozen grid      :', grid)
        return

    if a.limit:
        variants = variants[:a.limit]
    outp = Path(a.out)
    if not outp.is_absolute():
        outp = HERE / outp

    records, done, t0 = [], set(), time.time()
    if outp.exists() and not a.fresh:
        try:
            prev = json.loads(outp.read_text())
            records = prev.get('records', [])
            done = {r['variant_id'] for r in records}
            print('resuming: {} records, {} variants complete'.format(len(records), len(done)))
        except Exception as e:
            print('could not resume ({}); starting fresh'.format(e))

    def flush():
        payload = {
            'generated_by': 'evasion_driver.py',
            'spec': 'DOCUMENTATION/Security/03_EVASION_SPEC.md',
            'threat_model': 'DOCUMENTATION/Security/01_THREAT_MODEL.md',
            'budget_grid': grid,
            'grid_provenance': {k: gmeta[k] for k in
                                ('rule', 'pooled_n_flows', 'pooled_frac_unreachable')},
            'grid_note': 'FROZEN by 02_MARGIN_SPEC.md s6 and read from results_margin_summary.json. '
                         'Never re-derived here.',
            'cone': P.cone_summary(),
            'single_axis_eps': grid[SINGLE_AXIS_GRID_INDEX],
            'n_search': N_SEARCH, 'search_subsample': SEARCH_SUBSAMPLE,
            'search_warning': 'direction=="search" rows EXCEED the threat model (query-driven) '
                              'and are an upper bound, never the headline.',
            'evasion_rate_definition': 'missed-at-eps / detected-at-zero (spec s4.1). A flow the '
                                       'model already missed needs no evasion and is excluded.',
            'non_monotonic_warning': 'evasion_rate is NOT monotonic in eps -- the cone is upward '
                                     'only and decision regions are bounded, so a large enough '
                                     'perturbation can carry a flow back into the attack region. '
                                     'The attacker-optimal figure is the MAX over the frozen grid, '
                                     'not the value at the largest budget. Measured 11.3% at '
                                     'eps=20 versus 1.2% at eps=69 on one cell -- a 9x '
                                     'understatement if only the largest budget were reported.',
            'sign_convention': 'POSITIVE d_evade = compression made the model EASIER to evade. '
                               'Note this is the OPPOSITE sign convention to d_unreach in the '
                               'margin analysis, where negative meant weaker.',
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

    rng = np.random.default_rng(SAMPLE_SEED)
    print('{} variants ({} to do); grid {}'.format(
        len(variants), len(variants) - len(done), grid))
    for i, v in enumerate(variants, 1):
        if v['variant_id'] in done:
            continue
        tm, err = load_variant(v)
        if err:
            print('  [{}/{}] SKIP {}'.format(i, len(variants), err))
            continue
        do_search = (not a.no_search) and (not a.search_variants or i <= a.search_variants)
        for pool_name, same in ([(v['source'], True)]
                                + [(t, False) for t in DIRECTIONS[v['source']]]):
            recs = run_cell(tm, v, pool_name, same, grid, rng, do_search)
            records += recs
            top = [r for r in recs if r['direction'] == 'all' and r['threshold'] == 'fixed_0.5']
            if top:
                lo = min(top, key=lambda r: r['eps'])
                hi = max(top, key=lambda r: r['eps'])
                print('  [{}/{}] {:17} {:16} {:4} {:10} {:5}->{:11} | evade {:5.1%}@{:g} -> '
                      '{:5.1%}@{:g} | dF1 {:+.3f} | {}'.format(
                          i, len(variants), v['family'], v['technique'], str(v['level']),
                          v.get('architecture', 'default'), top[0]['kind'], pool_name,
                          lo['evasion_rate'] or 0, lo['eps'], hi['evasion_rate'] or 0, hi['eps'],
                          hi.get('d_macro_f1') or 0, hi['label'][:26]))
        flush()
    payload = flush()
    print('\n{} records in {:.0f} s -> {}'.format(
        len(records), payload['elapsed_s'], outp.name))


if __name__ == '__main__':
    main()
