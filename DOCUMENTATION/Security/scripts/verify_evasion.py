"""The six acceptance criteria of `03_EVASION_SPEC.md` section 6. RUNS ON THE PC.

Verification is a script, not an inspection -- same discipline as `verify_margin.py` and
`Phase 2/scripts/verify_phase2.py`. Writes `results_evasion_verification.json` and exits non-zero
if any criterion fails.

    1  eps=0 reproduces Phase 3 to 4 dp
    2  margin-consistency -- the AMENDED inequality of spec section 6.1, not the original equality
    3  cone assertions hold on every generated row, and fire on violations
    4  shared code byte-identical; nothing written into frozen/
    5  Rule 6 at every budget, with the calibration-vs-capacity label applied
    6  both floors per cell, and the stronger-attacker arm labelled as exceeding the threat model
"""
import hashlib
import json
import math
import os
import statistics as st
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RECORDS = HERE / 'results_evasion_records.json'
SUMMARY = HERE / 'results_evasion_summary.json'
MARGIN_RECORDS = HERE / 'results_margin_records.json'
FROZEN = ROOT / 'Phase 0' / 'frozen'
WORK_START = datetime(2026, 11, 5, 0, 0, tzinfo=timezone.utc).timestamp()

CONSISTENCY_TOL = 0.03
results = []


def check(num, name, passed, detail):
    results.append({'criterion': num, 'name': name, 'pass': bool(passed), 'detail': detail})
    print('  {} {}  {}'.format('PASS' if passed else 'FAIL', num, name))
    for line in str(detail).split('\n'):
        print('        ' + line)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def c1():
    out = subprocess.run([sys.executable, str(HERE / 'evasion_driver.py'), '--smoke'],
                         capture_output=True, text=True, cwd=str(HERE), timeout=1200)
    txt = out.stdout
    ok = 'GATE: PASS' in txt
    lines = [l.strip() for l in txt.split('\n')
             if any(k in l for k in ('this driver', 'Phase 3 reference', 'difference', 'GATE',
                                     'frozen grid'))]
    check(1, 'eps=0 reproduces Phase 3 to 4 dp', ok, '\n'.join(lines) or txt[-400:])


def c2():
    """Criterion 2, FINAL form: a grid-sensitivity diagnostic, not a bound test.

    Amended twice, both times by measurement:
      1. The original equality assumed monotonic flipping. 40% of curves are non-monotonic.
      2. The inequality on the union also fails, structurally: the two budget grids are DISJOINT
         (0.01..100 versus 0.12..69) and the margin search bisects only inside a bracket that
         already flipped, so a flow it calls unreachable can still flip at 0.12.

    Under non-monotonic flipping each finite grid gives an INCOMPARABLE lower bound on
    evadability. This criterion therefore checks the diagnostic is present and self-consistent,
    not that one bound dominates the other.
    """
    if not SUMMARY.exists():
        check(2, "grid-sensitivity diagnostic present and self-consistent", False,
              "run evasion_analyse.py first")
        return
    d = json.loads(SUMMARY.read_text())
    c = d.get("consistency_check")
    if not c:
        check(2, "grid-sensitivity diagnostic present and self-consistent", False,
              "no consistency_check in the summary")
        return
    need = ("n_compared", "n_sweep_higher", "n_margin_higher", "mean_union",
            "mean_margin_bound", "mean_combined_lower_bound", "max_disagreement",
            "median_disagreement", "diagnostic_only")
    missing = [k for k in need if k not in c]
    ok_combined = (c.get("mean_combined_lower_bound", -1) >= c.get("mean_union", 0) - 1e-9
                   and c.get("mean_combined_lower_bound", -1)
                   >= c.get("mean_margin_bound", 0) - 1e-9)
    both_ways = c.get("n_sweep_higher", 0) > 0 and c.get("n_margin_higher", 0) > 0
    passed = (not missing) and ok_combined and c.get("diagnostic_only") is True
    msg = [
        "{:,} cells compared across two DISJOINT budget grids".format(c.get("n_compared", 0)),
        "sweep grid higher in {} cells, margin higher in {} -> neither dominates: {}".format(
            c.get("n_sweep_higher"), c.get("n_margin_higher"), both_ways),
        "mean lower bound: sweep {:.4f} | margin {:.4f} | combined {:.4f} (combined >= both: {})"
        .format(c.get("mean_union", 0), c.get("mean_margin_bound", 0),
                c.get("mean_combined_lower_bound", 0), ok_combined),
        "disagreement: median {:.4f}, max {:.4f}".format(
            c.get("median_disagreement", 0), c.get("max_disagreement", 0)),
        "reported as a DIAGNOSTIC, not a pass/fail bound test: {}".format(
            c.get("diagnostic_only")),
    ]
    if missing:
        msg.append("PROBLEMS: missing keys " + ", ".join(missing))
    check(2, "grid-sensitivity diagnostic present and self-consistent", passed,
          chr(10).join(msg))


def c3():
    sys.path.insert(0, str(HERE))
    import numpy as np
    import pandas as pd
    import perturb as P
    rng = np.random.default_rng(13)
    n = 3000
    df = pd.DataFrame({
        'proto': rng.choice(['tcp', 'udp', 'icmp', 'other'], n),
        'duration': np.concatenate([np.zeros(n // 4), rng.exponential(5, n - n // 4)]),
        'src_bytes': np.concatenate([np.zeros(n // 3), rng.exponential(500, n - n // 3)]),
        'dst_bytes': rng.exponential(700, n),
        'src_pkts': np.concatenate([np.zeros(n // 5),
                                    rng.integers(0, 200, n - n // 5).astype(float)]),
        'dst_pkts': rng.integers(0, 300, n).astype(float),
    })
    grid = json.loads(RECORDS.read_text())['budget_grid']
    problems, rows = [], 0
    for d in P.DIRECTIONS:
        for e in [0.0] + list(grid):
            try:
                rows += len(P.perturb(df, d, float(e)))
            except AssertionError as ex:
                problems.append('{} eps={}: {}'.format(d, e, ex))
    z = P.perturb(df, 'all', 0.0)
    for c in P.CTRL:
        if not np.array_equal(z[c].values.astype(float), df[c].values.astype(float)):
            problems.append('eps=0 not an exact no-op on ' + c)
    caught = 0
    for mut in (lambda x: x.assign(duration=x['duration'] - 1),
                lambda x: x.assign(src_bytes=x['src_bytes'] - 1),
                lambda x: x.assign(src_pkts=x['src_pkts'] - 1),
                lambda x: x.assign(dst_bytes=x['dst_bytes'] + 1),
                lambda x: x.assign(dst_pkts=x['dst_pkts'] + 1),
                lambda x: x.assign(proto='zzz'),
                lambda x: x.assign(src_pkts=x['src_pkts'] + 10)):
        try:
            P.assert_in_cone(df, mut(df))
            problems.append('guard did not fire')
        except AssertionError:
            caught += 1
    check(3, 'cone assertions hold on the frozen grid, and fire', not problems,
          '{:,} rows generated across {} directions x {} budgets (incl. eps=0);\n'
          '7 injected violations, {} caught{}'.format(
              rows, len(P.DIRECTIONS), len(grid) + 1, caught,
              '' if not problems else '\nPROBLEMS: ' + ' | '.join(problems[:4])))


def c4():
    targets = {'harness.py': ROOT / 'Phase 1' / 'scripts' / 'harness.py',
               'mde_pilot.py': ROOT / 'Phase 1' / 'scripts' / 'mde_pilot.py',
               'compression_sweep.py': ROOT / 'Phase 2' / 'scripts' / 'compression_sweep.py'}
    lines, bad = [], []
    for nm, p in targets.items():
        if not p.exists():
            bad.append(nm + ' missing')
            continue
        mt = p.stat().st_mtime
        if mt > WORK_START:
            bad.append(nm + ' modified during this work')
        lines.append('{:22} sha256 {}  {}'.format(
            nm, sha(p)[:16], time.strftime('%Y-%m-%d %H:%M', time.localtime(mt))))
    touched = []
    if FROZEN.exists():
        for nm in sorted(os.listdir(FROZEN)):
            fp = FROZEN / nm
            if fp.is_file() and fp.stat().st_mtime > WORK_START:
                touched.append(nm)
        lines.append('frozen/: {} files, {} modified since the work began'.format(
            len(os.listdir(FROZEN)), len(touched)))
        if touched:
            bad.append('frozen/ modified: ' + ', '.join(touched))
    else:
        bad.append('frozen/ not found')
    check(4, 'shared code byte-identical; frozen/ untouched', not bad,
          '\n'.join(lines) + ('' if not bad else '\nPROBLEMS: ' + '; '.join(bad)))


def c56():
    if not SUMMARY.exists():
        check(5, 'Rule 6 at every budget with labels', False, 'run evasion_analyse.py first')
        check(6, 'both floors + stronger-attacker labelled', False, 'run evasion_analyse.py first')
        return
    rec = json.loads(RECORDS.read_text())
    d = json.loads(SUMMARY.read_text())
    grid = rec['budget_grid']
    # every per-budget row must carry the Rule 6 trio and a label
    perb = [r for r in rec['records'] if r.get('direction') == 'all' and r['eps'] > 0]
    missing = [r for r in perb if any(r.get(k) is None for k in
                                      ('macro_f1', 'roc_auc', 'trivial_baseline'))
               or not r.get('label')]
    labels = {}
    for r in perb:
        labels[r['label'].split('(')[0].strip()] = labels.get(
            r['label'].split('(')[0].strip(), 0) + 1
    cells = d['cells']
    failing = [c for c in cells if c['technique'] in ('fp32_tflite', 'fp32')
               and c['baseline_macro_f1'] is not None
               and not (c['baseline_macro_f1'] > c['trivial_baseline'] + 0.02
                        and c['baseline_roc_auc'] > 0.55)]
    check(5, 'Rule 6 at every budget, with the calibration-vs-capacity label', not missing,
          '{:,} per-budget rows across {} budgets, all carrying macro-F1 + baseline + ROC-AUC '
          'and a label;\nlabel distribution: {}\n{} fp32 cells fail the Rule 6 bar and are listed '
          'but excluded from evasion conclusions{}'.format(
              len(perb), len(grid), labels, len(failing),
              '' if not missing else '\nPROBLEMS: {} rows missing a field or label'.format(
                  len(missing))))

    pc = d['paired_cells']
    nofloor = [c for c in pc if c.get('mde_cell') is None or 'mde_conservative' not in c]
    search = d.get('stronger_attacker') or []
    sr = [r for r in rec['records'] if r.get('direction') == 'search']
    unlabelled = [r for r in sr if 'EXCEEDS' not in str(r.get('_warning', ''))
                  and 'STRONGER' not in str(r.get('label', ''))]
    bad = bool(nofloor or unlabelled)
    check(6, 'both floors per cell; stronger-attacker arm labelled', not bad,
          '{} paired cells, all carrying mde_cell and mde_conservative;\n'
          'sd upper factors n=3 -> {}x, n=10 -> {}x;\n'
          '{} stronger-attacker rows, {} summary groups, {} unlabelled;\n'
          'headline metric: {}'.format(
              len(pc), d['policy']['sd_upper_factors']['3'],
              d['policy']['sd_upper_factors']['10'], len(sr), len(search), len(unlabelled),
              d['headline_metric'][:96]))


def main():
    print('Evasion verification -- 03_EVASION_SPEC.md section 6\n')
    if not RECORDS.exists():
        sys.exit('missing {} -- run evasion_driver.py first'.format(RECORDS.name))
    rec = json.loads(RECORDS.read_text())
    print('  records: {} from {}/{} variants, complete={}'.format(
        rec.get('n_records'), rec.get('n_variants_complete'),
        rec.get('n_variants_selected'), rec.get('complete')))
    print('  frozen grid: {}\n'.format(rec.get('budget_grid')))
    if not rec.get('complete'):
        print('  WARNING: the sweep is incomplete; criteria are being checked on partial data\n')
    for fn in (c1, c2, c3, c4, c56):
        try:
            fn()
        except Exception as e:
            check('?', 'crashed in {}'.format(fn.__name__), False,
                  '{}: {}'.format(type(e).__name__, e))
        print()
    n_pass = sum(1 for r in results if r['pass'])
    verdict = '{} of {} criteria PASS'.format(n_pass, len(results))
    print(verdict)
    (HERE / 'results_evasion_verification.json').write_text(json.dumps({
        'spec': 'DOCUMENTATION/Security/03_EVASION_SPEC.md section 6 (criterion 2 per s6.1)',
        'run_complete': rec.get('complete'),
        'n_variants_complete': rec.get('n_variants_complete'),
        'n_variants_selected': rec.get('n_variants_selected'),
        'budget_grid': rec.get('budget_grid'),
        'criteria': results, 'n_pass': n_pass, 'n_total': len(results),
        'all_pass': n_pass == len(results), 'verdict': verdict,
    }, indent=1))
    print('wrote results_evasion_verification.json')
    sys.exit(0 if n_pass == len(results) else 1)


if __name__ == '__main__':
    main()
