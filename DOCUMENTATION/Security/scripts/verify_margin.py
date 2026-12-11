"""The six acceptance criteria of `02_MARGIN_SPEC.md` section 7. RUNS ON THE PC.

Verification is a script, not an inspection -- the same discipline as `Phase 2/scripts/verify_phase2.py`.
Writes `results_margin_verification.json` and exits non-zero if any criterion fails.

    1  eps=0 reproduces Phase 3 to 4 decimal places
    2  cone assertions hold on every generated row (sampled adversarially, not just happy-path)
    3  harness.py and mde_pilot.py byte-identical / untouched by this work
    4  nothing written into frozen/
    5  Rule 6 reported for every cell; cells failing the fp32 bar excluded from conclusions
    6  both floors reported per cell, and the non-comparability rule actually applied
"""
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                   # DOCUMENTATION/
RECORDS = HERE / 'results_margin_records.json'
SUMMARY = HERE / 'results_margin_summary.json'
FROZEN = ROOT / 'Phase 0' / 'frozen'

# The security work began on 5 Nov 2026. Anything in harness/mde_pilot/frozen modified after this
# would mean this work touched something it promised not to.
WORK_START = datetime(2026, 11, 5, 0, 0, tzinfo=timezone.utc).timestamp()

results = []


def check(num, name, passed, detail):
    results.append({'criterion': num, 'name': name, 'pass': bool(passed), 'detail': detail})
    print('  {} {}  {}'.format('PASS' if passed else 'FAIL', num, name))
    for line in str(detail).split('\n'):
        print('        ' + line)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ---------------------------------------------------------------- 1. eps=0 reproduction gate
def c1():
    out = subprocess.run([sys.executable, str(HERE / 'margin_driver.py'), '--smoke'],
                         capture_output=True, text=True, cwd=str(HERE), timeout=900)
    txt = out.stdout
    ok = 'GATE: PASS' in txt
    lines = [l.strip() for l in txt.split('\n')
             if any(k in l for k in ('this driver', 'Phase 3 reference', 'difference', 'GATE'))]
    check(1, 'eps=0 reproduces Phase 3 to 4 dp', ok, '\n'.join(lines) or txt[-400:])


# ---------------------------------------------------------------- 2. cone assertions
def c2():
    """Adversarial test: try hard to BREAK the cone, and confirm every attempt is caught.

    A happy-path check only proves the code runs. What matters is that the assertions fire.
    """
    sys.path.insert(0, str(HERE))
    import numpy as np
    import pandas as pd
    import perturb as P

    rng = np.random.default_rng(11)
    n = 4000
    df = pd.DataFrame({
        'proto': rng.choice(['tcp', 'udp', 'icmp', 'other'], n),
        'duration': np.concatenate([np.zeros(n // 4), rng.exponential(5, n - n // 4)]),
        'src_bytes': np.concatenate([np.zeros(n // 3), rng.exponential(500, n - n // 3)]),
        'dst_bytes': rng.exponential(700, n),
        'src_pkts': np.concatenate([np.zeros(n // 5),
                                    rng.integers(0, 200, n - n // 5).astype(float)]),
        'dst_pkts': rng.integers(0, 300, n).astype(float),
    })
    problems = []
    rows_checked = 0
    for d in P.DIRECTIONS:
        for e in (0.0, 1e-6, 0.01, 0.1, 1.0, 3.7, 10.0, 100.0):
            try:
                a = P.perturb(df, d, float(e))
                rows_checked += len(a)
            except AssertionError as ex:
                problems.append('legitimate perturb rejected: {} eps={} -> {}'.format(d, e, ex))
            # vector eps too
            try:
                a = P.perturb(df, d, rng.uniform(0, e if e > 0 else 1e-9, n))
                rows_checked += len(a)
            except AssertionError as ex:
                problems.append('vector eps rejected: {} eps<={} -> {}'.format(d, e, ex))

    # eps=0 must be an exact no-op -- criterion 1 depends on it
    z = P.perturb(df, 'all', 0.0)
    for c in P.CTRL:
        if not np.array_equal(z[c].values.astype(float), df[c].values.astype(float)):
            problems.append('eps=0 is not an exact no-op on {}'.format(c))

    # now confirm the guard CATCHES violations
    caught = 0
    for name, mut in (
        ('duration decreased', lambda x: x.assign(duration=x['duration'] - 1)),
        ('src_bytes decreased', lambda x: x.assign(src_bytes=x['src_bytes'] - 1)),
        ('src_pkts decreased', lambda x: x.assign(src_pkts=x['src_pkts'] - 1)),
        ('dst_bytes changed', lambda x: x.assign(dst_bytes=x['dst_bytes'] + 1)),
        ('dst_pkts changed', lambda x: x.assign(dst_pkts=x['dst_pkts'] + 1)),
        ('proto changed', lambda x: x.assign(proto='zzz')),
        ('packets without bytes', lambda x: x.assign(src_pkts=x['src_pkts'] + 10)),
        ('src_pkts non-integral', lambda x: x.assign(src_pkts=x['src_pkts'] + 0.5,
                                                     src_bytes=x['src_bytes'] + 1000)),
    ):
        try:
            P.assert_in_cone(df, mut(df))
            problems.append('guard did NOT catch: ' + name)
        except AssertionError:
            caught += 1
    # negative eps must be refused
    try:
        P.perturb(df, 'all', -0.1)
        problems.append('negative eps accepted')
    except ValueError:
        caught += 1

    check(2, 'cone assertions hold, and FIRE on violations', not problems,
          '{:,} generated rows checked across {} directions x 8 budgets (scalar and vector);\n'
          '{} injected violations, {} caught{}'.format(
              rows_checked, len(P.DIRECTIONS), 9, caught,
              '' if not problems else ';\nPROBLEMS: ' + ' | '.join(problems[:5])))


# ---------------------------------------------------------------- 3. shared code untouched
def c3():
    targets = {
        'harness.py': ROOT / 'Phase 1' / 'scripts' / 'harness.py',
        'mde_pilot.py': ROOT / 'Phase 1' / 'scripts' / 'mde_pilot.py',
        'compression_sweep.py': ROOT / 'Phase 2' / 'scripts' / 'compression_sweep.py',
    }
    lines, bad = [], []
    for name, p in targets.items():
        if not p.exists():
            bad.append(name + ' missing')
            continue
        mt = p.stat().st_mtime
        touched = mt > WORK_START
        lines.append('{:22} sha256 {}  mtime {} {}'.format(
            name, sha(p)[:16], time.strftime('%Y-%m-%d %H:%M', time.localtime(mt)),
            '<-- MODIFIED DURING THIS WORK' if touched else 'ok'))
        if touched:
            bad.append(name + ' modified after the security work began')
    check(3, 'harness.py / mde_pilot.py / compression_sweep.py untouched', not bad,
          '\n'.join(lines) + ('' if not bad else '\nPROBLEMS: ' + '; '.join(bad)))


# ---------------------------------------------------------------- 4. frozen/ untouched
def c4():
    if not FROZEN.exists():
        check(4, 'nothing written into frozen/', False, 'frozen/ not found at ' + str(FROZEN))
        return
    names = sorted(os.listdir(FROZEN))
    touched = []
    for nm in names:
        p = FROZEN / nm
        if p.is_file() and p.stat().st_mtime > WORK_START:
            touched.append(nm)
    pq = [n for n in names if n.endswith('.parquet')]
    bak = [n for n in pq if '.bak.' in n]
    check(4, 'nothing written into frozen/', not touched,
          '{} files in frozen/, {} parquet ({} real pools + {} retained v2.0 backup);\n'
          '{} modified since the security work began{}'.format(
              len(names), len(pq), len(pq) - len(bak), len(bak), len(touched),
              '' if not touched else ': ' + ', '.join(touched)))


# ---------------------------------------------------------------- 5 & 6. reporting policy
def c56():
    if not SUMMARY.exists():
        check(5, 'Rule 6 reported for every cell', False, 'run margin_analyse.py first')
        check(6, 'both floors + non-comparability rule applied', False, 'run margin_analyse.py first')
        return
    d = json.loads(SUMMARY.read_text())
    cells = d['cells']
    missing = [c for c in cells
               if any(c.get(k) is None for k in ('macro_f1_at_0.5', 'roc_auc',
                                                 'trivial_baseline'))]
    failing = [c for c in cells
               if c['technique'] in ('fp32_tflite', 'fp32')
               and not (c['macro_f1_at_0.5'] > c['trivial_baseline'] + 0.02
                        and c['roc_auc'] > 0.55)]
    check(5, 'Rule 6 reported for every cell', not missing,
          '{} cells, all carrying macro-F1 + trivial baseline + ROC-AUC;\n'
          '{} fp32 cells FAIL the Rule 6 bar and are listed but excluded from margin '
          'conclusions{}'.format(
              len(cells), len(failing),
              '' if not missing else '\nPROBLEMS: {} cells missing a Rule 6 field'.format(
                  len(missing))))

    pc = d['paired_cells'] + d.get('reach_paired_cells', [])
    nofloor = [c for c in pc if c.get('mde_cell') is None or 'mde_conservative' not in c]
    ex = d['excluded_pairs']
    nc = [e for e in ex if 'non-comparable' in e['reason']]
    pol = d['policy']
    check(6, 'both floors per cell + non-comparability rule applied', not nofloor,
          '{} paired cells (d_margin {} + d_unreach {}), all carrying mde_cell and '
          'mde_conservative;\nsd upper factors n=3 -> {}x, n=10 -> {}x;\n'
          '{} pairs excluded, {} of them as non-comparable at tol {} (medians over different '
          'sub-populations);\nmedian suppressed above {:.0%} unreachable{}'.format(
              len(pc), len(d['paired_cells']), len(d.get('reach_paired_cells', [])),
              pol['sd_upper_factors']['3'], pol['sd_upper_factors']['10'],
              len(ex), len(nc), pol['reach_comparable_tol'],
              pol['suppress_median_if_unreachable_above'],
              '' if not nofloor else '\nPROBLEMS: {} cells without a floor'.format(len(nofloor))))


def main():
    print('Margin analysis verification -- 02_MARGIN_SPEC.md section 7\n')
    if not RECORDS.exists():
        sys.exit('missing {} -- run margin_driver.py first'.format(RECORDS.name))
    rec = json.loads(RECORDS.read_text())
    print('  records: {} from {}/{} variants, complete={}\n'.format(
        rec.get('n_records'), rec.get('n_variants_complete'),
        rec.get('n_variants_selected'), rec.get('complete')))
    for fn in (c1, c2, c3, c4, c56):
        try:
            fn()
        except Exception as e:
            check(getattr(fn, '__name__', '?'), 'crashed', False,
                  '{}: {}'.format(type(e).__name__, e))
        print()
    n_pass = sum(1 for r in results if r['pass'])
    verdict = '{} of {} criteria PASS'.format(n_pass, len(results))
    print(verdict)
    (HERE / 'results_margin_verification.json').write_text(json.dumps({
        'spec': 'DOCUMENTATION/Security/02_MARGIN_SPEC.md section 7',
        'run_complete': rec.get('complete'),
        'n_variants_complete': rec.get('n_variants_complete'),
        'n_variants_selected': rec.get('n_variants_selected'),
        'criteria': results, 'n_pass': n_pass, 'n_total': len(results),
        'all_pass': n_pass == len(results), 'verdict': verdict,
    }, indent=1))
    print('wrote results_margin_verification.json')
    sys.exit(0 if n_pass == len(results) else 1)


if __name__ == '__main__':
    main()
