"""Regenerate Phase 0/evidence/transfer_matrix_v2.html from a results_*.json full_matrix.

Figures must be generated from results JSON, never typed by hand (project convention). This
recreates the exact template used for the v2.0 page, sourced from the given results file's
full_matrix, so the page can be regenerated after any re-freeze (e.g. D1's v2.1) without
hand-editing 50 table rows.

Usage: python generate_transfer_matrix_html.py <results.json> <data_version_label> <out.html>
"""
import json
import sys

DATASETS = ['TON_IoT', 'Bot-IoT', 'IoT-23', 'UNSW-NB15',
            'NF-ToN-IoT', 'NF-BoT-IoT', 'NF-UNSW', 'NF-CIC2018']

STYLE = '''<title>Transfer Matrix v2</title><style>
:root{--ink:#14181d;--mut:#5d6673;--line:#dfe3e8;--ok:#0b7a3b;--okbg:#e8f6ed;--bad:#b21f1f;--badbg:#fdecec;--warn:#8a5a00;--warnbg:#fdf3e0;--acc:#1a4fb4}
*{box-sizing:border-box}body{margin:0;font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:var(--ink);background:#f4f6f8}
.wrap{max-width:1180px;margin:0 auto;padding:32px 24px 80px}
header{border-bottom:3px solid var(--ink);padding-bottom:16px;margin-bottom:24px}
h1{font-size:26px;margin:0 0 6px;letter-spacing:-.4px}.sub{color:var(--mut);font-size:14px}
h2{font-size:19px;margin:36px 0 12px;padding-bottom:6px;border-bottom:1px solid var(--line)}
.scroll{overflow-x:auto}
table{width:100%;border-collapse:collapse;margin:12px 0;font-size:13px;background:#fff;box-shadow:0 1px 2px rgba(0,0,0,.06);min-width:820px}
th,td{padding:6px 9px;text-align:left;border-bottom:1px solid var(--line)}
th{background:#eef1f4;font-weight:600;font-size:11px;text-transform:uppercase;letter-spacing:.4px;color:var(--mut);position:sticky;top:0}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
tr.both td{background:var(--okbg)}tr.tree td{background:var(--warnbg)}tr.nn td{background:#eef3fd}tr.na td{color:#9aa3ad;font-style:italic}
.tag{display:inline-block;padding:1px 6px;border-radius:3px;font-size:10.5px;font-weight:700;white-space:nowrap}
.g{background:var(--okbg);color:var(--ok)}.y{background:var(--warnbg);color:var(--warn)}.b{background:#e8eefb;color:var(--acc)}.r{background:var(--badbg);color:var(--bad)}
.kpi{display:flex;gap:12px;flex-wrap:wrap;margin:18px 0}
.kpi div{flex:1;min-width:120px;background:#fff;padding:13px 8px;text-align:center;box-shadow:0 1px 2px rgba(0,0,0,.06)}
.kpi b{display:block;font-size:26px;letter-spacing:-1px;line-height:1.1}.kpi span{font-size:10px;color:var(--mut);text-transform:uppercase;letter-spacing:.5px}
small{color:var(--mut)}code{background:#eef1f4;padding:1px 5px;border-radius:3px;font-size:12px;font-family:ui-monospace,Menlo,monospace}
@media print{body{background:#fff}.wrap{padding:0;max-width:none}th{position:static}}
</style>'''

TAG = {'BOTH': ('both', 'g', 'PASS · both'), 'TREE-ONLY': ('tree', 'y', 'tree only'),
       'NN-ONLY': ('nn', 'b', 'NN only'), 'neither': ('', 'r', 'fail')}


def row_html(r):
    if r['verdict'] == 'n/a':
        return (f'<tr class="na"><td>{r["source"]}</td><td>{r["target"]}</td>'
                f'<td class="n" colspan="7">same underlying capture — not a cross-network test</td></tr>')
    cls, tagcls, label = TAG[r['verdict']]
    return (f'<tr class="{cls}"><td><b>{r["source"]}</b></td><td>{r["target"]}</td>'
            f'<td class="n">{r["rf_f1"]:.4f}</td><td class="n">{r["rf_roc"]:.3f}</td>'
            f'<td class="n">{r["dt_f1"]:.4f}</td><td class="n">{r["dt_roc"]:.3f}</td>'
            f'<td class="n">{r["nn_f1"]:.4f}</td><td class="n">{r["nn_roc"]:.3f}</td>'
            f'<td class="n">{r["baseline"]:.4f}</td>'
            f'<td><span class="tag {tagcls}">{label}</span></td></tr>')


def main():
    results_path, version_label, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    data = json.load(open(results_path))
    rows = data['full_matrix']
    order = {k: i for i, k in enumerate(DATASETS)}
    rows = sorted(rows, key=lambda r: (order[r['source']], order[r['target']]))

    valid = [r for r in rows if r['verdict'] != 'n/a']
    n_tree = sum(1 for r in valid if r['verdict'] in ('BOTH', 'TREE-ONLY'))
    n_nn = sum(1 for r in valid if r['verdict'] in ('BOTH', 'NN-ONLY'))
    n_both = sum(1 for r in valid if r['verdict'] == 'BOTH')
    n_tree_only = sum(1 for r in valid if r['verdict'] == 'TREE-ONLY')
    n_nn_only = sum(1 for r in valid if r['verdict'] == 'NN-ONLY')

    body_rows = '\n'.join(row_html(r) for r in rows)
    html = f'''{STYLE}<div class="wrap">
<header><h1>Full Transfer Matrix — {version_label} data</h1><div class="sub">regenerated from {results_path.split("/")[-1].split(chr(92))[-1]} · 8 datasets · 56 ordered pairs, 6 invalid (same capture), <b>50 valid directions</b> · RandomForest / DecisionTree / MLP, 3 seeds each · natural targets</div></header>
<div class="kpi"><div><b>{len(valid)}</b><span>valid<br>directions</span></div><div><b>{n_tree}</b><span>pass under<br>trees</span></div><div><b>{n_nn}</b><span>pass under<br>the NN</span></div><div><b style="color:var(--ok)">{n_both}</b><span>pass under<br>both</span></div><div><b>{n_tree_only}</b><span>tree<br>only</span></div><div><b>{n_nn_only}</b><span>NN<br>only</span></div></div>
<h2>All 56 directions</h2><div class="scroll"><table><tr><th>Source</th><th>Target</th><th class="n">RF F1</th><th class="n">RF ROC</th><th class="n">DT F1</th><th class="n">DT ROC</th><th class="n">NN F1</th><th class="n">NN ROC</th><th class="n">baseline</th><th>verdict</th></tr>
{body_rows}
</table></div>
<p><small><b>PASS</b> = macro-F1 &gt; baseline + 0.02 <b>AND</b> ROC-AUC &gt; 0.55. Both conditions required: a margin without a correct ranking is a lucky threshold, not transfer.</small></p>
</div>'''
    open(out_path, 'w', encoding='utf-8').write(html)
    print(f'wrote {out_path} ({len(rows)} rows, {n_both} BOTH)')


if __name__ == '__main__':
    main()
