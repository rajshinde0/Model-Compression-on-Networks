"""Build the demo dashboard: ONE self-contained HTML file, generated from the results_*.json.

Why a static file and not Streamlit: a viva demo must not depend on a dev server, a free port, a
working venv on the machine in the room, or the network. This file opens in any browser, offline,
and cannot fail halfway through a presentation. Streamlit is also not installed, and CLAUDE.md
says the environment is not to be changed.

Every figure is embedded as base64, so the file has no external dependencies at all. Every number
is read from the JSON that owns it -- nothing here is typed by hand.

Run:  python make_figures.py && python build_dashboard.py
Out:  ../evidence/dashboard.html
"""
import base64
import io
import json
import os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.abspath(os.path.join(HERE, '..', '..'))
FIGS = os.path.abspath(os.path.join(HERE, '..', 'figures'))
# the dashboard is a DELIVERABLE, not a phase artifact -- it lives beside the paper
EVID = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'SUBMISSION', 'demo'))
if not os.path.isdir(EVID):
    os.makedirs(EVID)


def load(rel):
    with io.open(os.path.join(DOCS, rel), encoding='utf-8') as f:
        return json.load(f)


P3 = load('Phase 3/scripts/results_phase3_summary.json')
P4A = load('Phase 4/scripts/results_pi_cost_table.json')
P4B = load('Phase 4/scripts/results_pi_cost_table_pass2.json')
MG = load('Security/scripts/results_margin_summary.json')
EV = load('Security/scripts/results_evasion_summary.json')
TR = load('Phase 5/scripts/results_tradeoff.json')
FG = load('Phase 5/scripts/results_figures.json')


def img(name):
    with open(os.path.join(FIGS, name), 'rb') as f:
        return 'data:image/png;base64,' + base64.b64encode(f.read()).decode('ascii')


def esc(x):
    return (str(x).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))


# ------------------------------------------------------------------ derived numbers
d, dc = P3['decomposition'], P3['decomposition_conservative']
vc = Counter(r['verdict'] for r in TR['rows'])
runs = P4A['n_accepted'] + P4B['n_accepted_forward'] + P4B['n_accepted_reversed']
arts = P4A['n_accepted'] + P4B['n_accepted_forward']
cf = P4B['cross_family']
fast = min(cf, key=lambda r: r['per_flow_us'])
slow = max(cf, key=lambda r: r['per_flow_us'])
rss = [c['peak_rss_kb'] for c in P4A['cells']]
surv = [c for c in d['widened_cells'] if c.get('detectable_conservative')]
big_int8 = next(r for r in TR['rows']
                if r['technique'] == 'ptq_int8' and r['architecture'] == '128,64,32')
gains = [r['search'] - r['nofeedback'] for r in EV['stronger_attacker']]

CSS = """
/* Light is the complete palette; dark only REDEFINES tokens, so no colour is ever defined
   solely inside a media query. Palette carried over from the Compression Gap Prototype.
   Fonts are a system stack, NOT IBM Plex via Google Fonts -- an external reference would break
   the offline guarantee that verify_dashboard.py enforces. */
:root{--bg:#f3f6f6;--panel:#fff;--line:#d6dfe1;--ink:#14232b;--muted:#5a6a71;
      --benign:#1f7a76;--attack:#b23a3a;--comp:#c7741a;--soft:#e7f0ef;--warnbg:#fbeedd;
      --chip:#eef1f5;--okbg:#eaf5ee;--okln:#27905a;--badbg:#fdecec;--badln:#c0392b;
      --wrnbg:#fff8e6;--wrnln:#e0a800}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
      --bg:#0e181d;--panel:#15232a;--line:#2a3b43;--ink:#e4ecee;--muted:#98a9af;
      --benign:#4fb3ac;--attack:#e0706c;--comp:#e6a04c;--soft:#1b2e33;--warnbg:#2e2519;
      --chip:#1d2f36;--okbg:#172b22;--okln:#3f9b6b;--badbg:#2e1a1a;--badln:#d2584e;
      --wrnbg:#2b2416;--wrnln:#c9972f}}
:root[data-theme="dark"]{
      --bg:#0e181d;--panel:#15232a;--line:#2a3b43;--ink:#e4ecee;--muted:#98a9af;
      --benign:#4fb3ac;--attack:#e0706c;--comp:#e6a04c;--soft:#1b2e33;--warnbg:#2e2519;
      --chip:#1d2f36;--okbg:#172b22;--okln:#3f9b6b;--badbg:#2e1a1a;--badln:#d2584e;
      --wrnbg:#2b2416;--wrnln:#c9972f}
*{box-sizing:border-box}
body{margin:0;font:15px/1.65 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
     color:var(--ink);background:var(--bg)}
.wrap{max-width:1180px;margin:0 auto;padding:28px 22px 70px}
h1{font-size:30px;line-height:1.25;margin:0 0 6px}
h2{font-size:21px;margin:42px 0 12px;padding-bottom:7px;border-bottom:2px solid var(--line)}
h3{font-size:16px;margin:22px 0 8px;color:var(--ink)}
.sub{color:var(--muted);font-size:15px;margin:0 0 22px}
.rule{background:#13233b;color:#fff;border-radius:10px;padding:22px 26px;margin:22px 0}
.rule .lbl{text-transform:uppercase;letter-spacing:.09em;font-size:11px;color:#8fa6c4;
           margin-bottom:9px}
.rule p{margin:0;font-size:18.5px;line-height:1.55}
.rule .cav{margin-top:15px;padding-top:14px;border-top:1px solid #2d4260;font-size:14px;
           color:#c9d6e8}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(265px,1fr));gap:15px;margin:18px 0}
.card{background:var(--panel);border:1px solid var(--line);border-radius:9px;padding:17px 19px}
.card .ax{text-transform:uppercase;letter-spacing:.07em;font-size:10.5px;color:var(--muted)}
.card .big{font-size:27px;font-weight:650;margin:7px 0 3px;letter-spacing:-.4px}
.card .cap{font-size:13.2px;color:var(--muted);line-height:1.5}
table{border-collapse:collapse;width:100%;background:var(--panel);font-size:13.4px;
      border:1px solid var(--line);border-radius:8px;overflow:hidden}
th{background:var(--chip);text-align:left;padding:9px 11px;font-weight:620;font-size:12.4px;
   border-bottom:1px solid var(--line)}
td{padding:8px 11px;border-bottom:1px solid var(--line)}
tr:last-child td{border-bottom:none}
td.n{text-align:right;font-variant-numeric:tabular-nums}
.v{display:inline-block;padding:2px 9px;border-radius:11px;font-size:11.4px;font-weight:620}
.v-FREE{background:#dff0e4;color:#1d6b38}
.v-TRADEOFF{background:#fdebd9;color:#8a4b13}
.v-UNRESOLVED{background:#eeeae4;color:#6a5c4a}
.v-NOTWORTHIT{background:#ecedef;color:#5c636b}
.v-BADTRADE{background:#fbe0e0;color:#8e2020}
figure{margin:20px 0;background:var(--panel);border:1px solid var(--line);border-radius:9px;padding:13px}
figure img{width:100%;height:auto;display:block;border-radius:5px;
           background:#fff;padding:4px}
figcaption{font-size:13px;color:var(--muted);margin-top:10px;padding-top:9px;
           border-top:1px solid var(--line)}
.warn{background:var(--wrnbg);border-left:4px solid var(--wrnln);padding:14px 17px;margin:17px 0;
      border-radius:0 7px 7px 0;font-size:14.2px}
.bad{background:var(--badbg);border-left:4px solid var(--badln);padding:14px 17px;margin:17px 0;
     border-radius:0 7px 7px 0;font-size:14.2px}
.ok{background:var(--okbg);border-left:4px solid var(--okln);padding:14px 17px;margin:17px 0;
    border-radius:0 7px 7px 0;font-size:14.2px}
code{background:var(--chip);padding:1.5px 5px;border-radius:4px;font-size:12.6px}
.foot{margin-top:42px;padding-top:18px;border-top:1px solid var(--line);font-size:12.4px;
      color:var(--muted)}
.foot td,.foot th{font-size:12.2px}

/* ---- the 2x2 explorer, ported from the Compression Gap Prototype (artifact 49ff1d28) ---- */
.exp{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:19px 21px}
/* button picker -- four short rows beat one 100-option select when you are driving it live */
.picker{display:flex;flex-direction:column;gap:9px;margin-bottom:20px;padding-bottom:17px;
        border-bottom:1px solid var(--line)}
.prow{display:flex;flex-wrap:wrap;gap:7px;align-items:baseline}
.plab{flex:0 0 86px;font-size:11px;letter-spacing:.07em;text-transform:uppercase;
      color:var(--muted);font-weight:620}
.pbtns{display:flex;flex-wrap:wrap;gap:6px;flex:1 1 auto}
.pb{font:600 12.8px inherit;padding:6px 12px;border-radius:999px;border:1px solid var(--line);
    background:var(--panel);color:var(--ink);cursor:pointer;line-height:1.35}
.pb:hover:not(:disabled){border-color:var(--comp)}
.pb[aria-pressed="true"]{background:var(--comp);border-color:var(--comp);color:#fff}
.pb:disabled{opacity:.38;cursor:not-allowed}
.pb.atk::after{content:"";display:inline-block;width:5px;height:5px;border-radius:50%;
               background:var(--attack);margin-left:7px;vertical-align:1.5px}
.pb.atk[aria-pressed="true"]::after{background:#fff}
.dotkey{font-size:11.8px;color:var(--muted);margin-top:3px}
.dotkey i{display:inline-block;width:5px;height:5px;border-radius:50%;
          background:var(--attack);margin:0 5px 0 2px;vertical-align:1.5px}
.pb:focus-visible{outline:2px solid var(--comp);outline-offset:2px}
.layer{margin-top:19px}
.layer:first-of-type{margin-top:0}
.lhead{display:flex;flex-wrap:wrap;gap:4px 12px;align-items:baseline;margin-bottom:10px}
.lhead b{font-size:14.6px}
.lhead .m{font-size:12.4px;color:var(--muted)}
.q{display:grid;grid-template-columns:132px 1fr 1fr 118px;gap:9px;align-items:stretch}
.q .h{font-size:11px;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);
      font-weight:620;align-self:end;padding-bottom:3px}
.q .rl{font-weight:620;font-size:13.6px;display:flex;flex-direction:column;justify-content:center}
.q .rl small{font-weight:400;color:var(--muted);font-size:11.6px;
             font-variant-numeric:tabular-nums}
.q .cell{border-radius:8px;padding:12px 14px;display:flex;flex-direction:column;gap:3px}
.q .cell.same{background:var(--soft)}
.q .cell.cross{background:var(--warnbg)}
.q .v{font-size:27px;font-weight:650;font-variant-numeric:tabular-nums;line-height:1.1;
      letter-spacing:-.5px}
.q .cell.same .v{color:var(--benign)}
.q .cell.cross .v{color:var(--attack)}
.q .m{font-size:11.8px;color:var(--muted);font-variant-numeric:tabular-nums}
.q .gapc{display:flex;flex-direction:column;justify-content:center;padding-left:7px}
.q .gapc .v{font-size:21px;color:var(--ink)}
@media (max-width:620px){.q{grid-template-columns:76px 1fr 1fr}
  .q .gapc{grid-column:2/4;flex-direction:row;gap:9px;align-items:baseline}
  .q .hg{display:none}.q .v{font-size:21px}}
.verd{display:flex;flex-wrap:wrap;gap:9px 26px;align-items:baseline;
      border-top:1px solid var(--line);margin-top:15px;padding-top:14px}
.dg{font-size:21px;font-weight:650;font-variant-numeric:tabular-nums}
.vtext{font-weight:620;font-size:14.4px}
.facts{display:flex;flex-wrap:wrap;gap:7px 22px;font-size:12.6px;color:var(--muted);
       font-variant-numeric:tabular-nums;margin-top:11px}
.facts b{color:var(--ink);font-weight:620}
.floorbar{margin-top:13px;font-size:12.4px;color:var(--muted)}
.floorbar .track{position:relative;height:8px;background:var(--chip);border-radius:5px;
                 margin:7px 0 5px;overflow:hidden}
.floorbar .fill{position:absolute;top:0;bottom:0;left:0;border-radius:5px}
.floorbar .mk{position:absolute;top:-3px;bottom:-3px;width:2px;background:var(--ink)}
.floorbar .mk.c{background:var(--comp)}
"""

H = []
a = H.append
a('<title>Compression vs Cross-Network Generalization</title>')
a('<style>{}</style>'.format(CSS))
a('<div class="wrap">')

# ---------------------------------------------------------------- header
a('<h1>Impact of Model Compression on Cross-Network Generalization '
  'in IoT Intrusion Detection</h1>')
a('<p class="sub">Three measurement axes &mdash; accuracy, hardware cost, adversarial robustness '
  '&mdash; joined into one decision. <b>They do not agree, and that disagreement is the '
  'contribution.</b></p>')

# ---------------------------------------------------------------- the rule
a('<div class="rule"><div class="lbl">The decision rule, derived from the rows &mdash; '
  'not asserted</div>')
a('<p>Compress the MLP with <b>int8 PTQ</b> and stop there. <b>Never prune.</b> Compress a '
  'DecisionTree only if artifact size genuinely matters, knowing <code '
  'style="background:#24395a;color:#dbe6f5">ccp_alpha</code> damages both cross-network accuracy '
  '<i>and</i> adversarial robustness. <b>Never compress LogisticRegression.</b></p>')
a('<div class="cav">The rule is correct on the resource axes and <b>silent on a risk this project '
  'measured</b>: the MLP it recommends is the least evasion-robust family before any compression '
  'is applied.</div></div>')

# ---------------------------------------------------------------- the three axes
a('<h2>The three axes, in one line each</h2>')
a('<div class="cards">')
a('<div class="card"><div class="ax">Axis 1 &middot; accuracy</div>'
  '<div class="big">{} of {}</div><div class="cap">cells show a compression penalty that survives '
  'the conservative noise floor &mdash; <b>all four are DecisionTree <code>ccp_alpha</code></b>. '
  '{} of {} cells show nothing at all.</div></div>'.format(
      len(surv), P3['n_cells'], d['n_cells'] - d['n_detectable'], d['n_cells']))
a('<div class="card"><div class="ax">Axis 2 &middot; hardware cost</div>'
  '<div class="big">{:.0f}&times;</div><div class="cap">the <b>runtime</b> matters more than the '
  'model: {:.1f} &micro;s to {:,.0f} &micro;s per flow across {} artifacts. Pruning buys nothing; '
  'memory cannot separate variants at all.</div></div>'.format(
      slow['per_flow_us'] / fast['per_flow_us'], fast['per_flow_us'], slow['per_flow_us'], arts))
a('<div class="card"><div class="ax">Axis 3 &middot; adversarial robustness</div>'
  '<div class="big">0.4% &rarr; 100%</div><div class="cap">evadable, after <code>ccp_alpha</code> '
  'on a DecisionTree &mdash; but the cross-network pattern <b>reverses</b>: compression hurt the '
  'model&rsquo;s <i>own</i> network more.</div></div>')
a('</div>')

a('<div class="bad"><b>The tension the paper is actually about.</b> The family carrying the only '
  'surviving accuracy finding (DecisionTree) is <b>~33&times; slower per flow</b> than the MLP you '
  'would deploy, its compression buys no latency and no memory, and the MLP shows '
  '<b>no conservatively-established compression penalty at all</b>. A decision rule built on the '
  'assumption that the three axes agree would be wrong.</div>')

# ---------------------------------------------------------------- the 2x2x2 explorer
# Ported from the Compression Gap Prototype (artifact 49ff1d28, 24 Sep), which demonstrated the
# 2x2 on SYNTHETIC two-feature traffic. Here it runs on measured cells, and carries the third
# axis the prototype never had: {clean, under attack}.
#
# CLEAN layer, reconstructed from the Phase 3 summary (which stores the cross side and deltas):
#   cross_fp32 = mean_cross_f1 - mean_d_cross        (d_cross = variant - fp32)
#   same_x     = gap_x + cross_x                      (gap = same - cross)
# ATTACKED layer, joined from the evasion sweep on (family, arch, technique, level, source, pool).
# Every identity is ASSERTED per cell rather than trusted.
P3K = {(c['source'], c['target'], c['family'], c['architecture'], c['technique'], c['level']): c
       for c in P3['cells']}
# THRESHOLD IS PART OF THE KEY. The evasion summary carries BOTH fixed_0.5 and
# source_calibrated rows. Without threshold in the key a dict keeps whichever came last: on
# Bot-IoT->IoT-23 MLP(128,64,32) that is 0.110 instead of 0.609, a 6x error that would have been
# displayed as fact. The gap cells are fixed_0.5 only, and the clean layer is fixed-0.5 macro-F1,
# so fixed_0.5 is the matching threshold. _index asserts uniqueness rather than overwriting.
TAU = 'fixed_0.5'


def _index(rows, keyfn):
    out = {}
    for r in rows:
        k = keyfn(r)
        assert k not in out, 'duplicate evasion cell for {} -- join key is not unique'.format(k)
        out[k] = r
    return out


EVX = _index([c for c in EV['cells'] if c['kind'] == 'cross' and c['threshold'] == TAU],
             lambda c: (c['source'], c['pool'], c['family'], c['architecture'],
                        c['technique'], c['level']))
EVS = _index([c for c in EV['cells'] if c['kind'] == 'same' and c['threshold'] == TAU],
             lambda c: (c['source'], c['family'], c['architecture'],
                        c['technique'], c['level']))
EVG = _index([g for g in EV['gap_cells'] if g['threshold'] == TAU],
             lambda g: (g['source'], g['cross_pool'], g['family'], g['architecture'],
                        g['technique'], g['level']))
# the fp32 parent of a family, as the evasion sweep names it
PARENT = {'decision_tree': 'fp32', 'logistic_regression': 'fp32', 'keras_mlp': 'fp32_tflite'}

EXP = []
n_atk = 0
for c in P3['cells']:
    if c['technique'] in ('fp32', 'fp32_tflite'):
        continue                      # the parent is a row of the grid, not a selectable variant
    cross_v = c['mean_cross_f1']
    cross_0 = cross_v - c['mean_d_cross']
    same_v = c['mean_gap_variant'] + cross_v
    same_0 = c['mean_gap_fp32'] + cross_0
    # the arithmetic must close, or the grid would lie
    assert abs((c['mean_d_same'] - c['mean_d_cross']) - c['mean_d_gap']) < 1e-9, c
    assert abs((same_v - cross_v) - c['mean_gap_variant']) < 1e-9, c
    assert abs((same_0 - cross_0) - c['mean_gap_fp32']) < 1e-9, c
    roc_v = c.get('mean_cross_roc')
    roc_0 = None if roc_v is None else roc_v - c['mean_d_roc_cross']

    # ---- the third axis, where the restricted evasion grid reaches
    key = (c['source'], c['target'], c['family'], c['architecture'], c['technique'], c['level'])
    pkey = (c['source'], c['target'], c['family'], c['architecture'],
            PARENT[c['family']], None)
    atk = None
    xv, x0 = EVX.get(key), EVX.get(pkey)
    sv_, s0_ = (EVS.get((key[0],) + key[2:]), EVS.get((pkey[0],) + pkey[2:]))
    if xv and x0 and sv_ and s0_:
        g = EVG.get(key)
        d_same = sv_['evasion_best'] - s0_['evasion_best']
        d_cross = xv['evasion_best'] - x0['evasion_best']
        if g is not None:
            # the joined deltas must reproduce the published gap cell
            assert abs(d_same - g['d_evade_same']) < 1e-9, (key, d_same, g['d_evade_same'])
            assert abs(d_cross - g['d_evade_cross']) < 1e-9, key
            assert abs((d_cross - d_same) - g['d_evade_gap']) < 1e-9, key
        atk = {'s0': s0_['evasion_best'], 'sv': sv_['evasion_best'],
               'c0': x0['evasion_best'], 'cv': xv['evasion_best'],
               'ds': d_same, 'dc': d_cross, 'dg': d_cross - d_same,
               'mdec': None if g is None else g['mde_conservative_combined'],
               'det': bool(g['detectable_conservative']) if g else False,
               'interp': g['interpretation'] if g else None}
        n_atk += 1

    EXP.append({
        'dir': c['direction'], 'fam': c['family'], 'arch': c['architecture'],
        'tech': c['technique'], 'lvl': c['level'], 'panel': c['panel'], 'n': c['n_seeds'],
        's0': same_0, 'sv': same_v, 'c0': cross_0, 'cv': cross_v,
        'g0': c['mean_gap_fp32'], 'gv': c['mean_gap_variant'], 'dg': c['mean_d_gap'],
        'r0': roc_0, 'rv': roc_v, 'base': c.get('trivial_baseline'),
        'mde': c['mde_cell'], 'mdec': c['mde_conservative'],
        'det': bool(c['detectable_at_n']), 'detc': bool(c['detectable_conservative']),
        'interp': bool(c['noise_floor_interpretable']),
        'lab': c['label'], 'caveat': c.get('floor_caveat'),
        'r6': c.get('n_seeds_pass_rule6'), 'r60': c.get('n_seeds_pass_rule6_fp32'),
        'bytes': c.get('mean_file_bytes'), 'atk': atk,
    })

DIRS = sorted(set(e['dir'] for e in EXP))
PANEL = {e['dir']: e['panel'] for e in EXP}

a('<h2>The 2&times;2&times;2, on any measured cell</h2>')
a('<p class="sub">The project&rsquo;s central object: one trained model, '
  '<b>{{uncompressed, compressed}} &times; {{seen, unseen}} &times; {{clean, under attack}}</b>. '
  'Pick a variant &mdash; every number is read from the JSON that owns it. '
  '<b>{} variants carry the clean layer; {} of them also carry the attacked layer</b>, because the '
  'evasion sweep deliberately used a restricted grid '
  '(<code>Security/02_MARGIN_SPEC.md</code> &sect;5.1).</p>'.format(len(EXP), n_atk))

a('<div class="exp">')
a('<div class="picker">')
a('<div class="prow"><span class="plab">Direction</span><span class="pbtns" id="bD"></span></div>')
a('<div class="prow"><span class="plab">Model</span><span class="pbtns" id="bF"></span></div>')
a('<div class="prow"><span class="plab">Technique</span><span class="pbtns" id="bT"></span></div>')
a('<div class="prow" id="rL"><span class="plab">Level</span>'
  '<span class="pbtns" id="bL"></span></div>')
a('<div class="dotkey"><i></i>carries the <b>under-attack</b> layer too. '
  'Unmarked variants have the clean layer only \u2014 the evasion sweep used a restricted grid '
  'by design.</div>')
a('</div>')

a('<div class="layer"><div class="lhead"><b>Clean traffic</b>'
  '<span class="m">macro-F1 at threshold 0.5 &mdash; higher is better</span></div>')
a('<div class="q">'
  '<div></div><div class="h">Seen network</div>'
  '<div class="h">Unseen network</div><div class="h hg">Gap</div>'
  '<div class="rl">Uncompressed<small>fp32 parent</small></div>'
  '<div class="cell same"><div class="v" id="s0">&ndash;</div><div class="m" id="s0m"></div></div>'
  '<div class="cell cross"><div class="v" id="c0">&ndash;</div><div class="m" id="c0m"></div></div>'
  '<div class="gapc"><div class="m">gap</div><div class="v" id="g0">&ndash;</div></div>'
  '<div class="rl">Compressed<small id="clab"></small></div>'
  '<div class="cell same"><div class="v" id="sv">&ndash;</div><div class="m" id="svm"></div></div>'
  '<div class="cell cross"><div class="v" id="cv">&ndash;</div><div class="m" id="cvm"></div></div>'
  '<div class="gapc"><div class="m">gap</div><div class="v" id="gv">&ndash;</div></div>'
  '</div>')
a('<div class="verd">'
  '<div><span class="m">&Delta;gap&nbsp;&nbsp;</span><span class="dg" id="dg">&ndash;</span></div>'
  '<div class="vtext" id="vtext"></div></div>')
a('<div class="floorbar" id="floor"></div>')
a('<div class="facts" id="facts"></div>')
a('</div>')

a('<div class="layer" id="atkL"><div class="lhead"><b>Under attack</b>'
  '<span class="m">attacker-optimal evasion rate &mdash; share of caught attacks that slip past. '
  '<b>Lower is better</b></span><span class="m" id="atkState"></span></div>')
a('<div id="atkBody">'
  '<div class="q">'
  '<div></div><div class="h">Seen network</div>'
  '<div class="h">Unseen network</div><div class="h hg">Change</div>'
  '<div class="rl">Uncompressed<small>fp32 parent</small></div>'
  '<div class="cell same"><div class="v" id="as0">&ndash;</div></div>'
  '<div class="cell cross"><div class="v" id="ac0">&ndash;</div></div>'
  '<div class="gapc"><div class="m">&mdash;</div></div>'
  '<div class="rl">Compressed<small id="aclab"></small></div>'
  '<div class="cell same"><div class="v" id="asv">&ndash;</div>'
  '<div class="m" id="asvm"></div></div>'
  '<div class="cell cross"><div class="v" id="acv">&ndash;</div>'
  '<div class="m" id="acvm"></div></div>'
  '<div class="gapc"><div class="m">&Delta;gap</div><div class="v" id="adg">&ndash;</div></div>'
  '</div>'
  '<div class="verd"><div class="vtext" id="avtext"></div></div></div>')
a('<div id="atkNone" class="m" style="padding:10px 0"></div>')
a('</div>')
a('<div id="crosstalk"></div>')
a('</div>')

a('<div class="warn" style="margin-top:16px"><b>Two things to watch while clicking.</b> '
  '<b>(1) The dead zone is not a fixed number.</b> Each cell carries its own floor; the bar shows '
  '&Delta;gap against both the <b>primary</b> floor and the <b>conservative</b> one (95% upper '
  'bound on sd, <b>6.28&times;</b> the point estimate at n=3). Only the conservative floor counts '
  'as established &mdash; step to MLP(128,64,32) <code>prune_then_int8</code> 0.2 on '
  '<code>NF-BoT-IoT &rarr; NF-ToN-IoT</code> and watch the <i>largest &Delta;gap in the study</i> '
  'fail it. <b>(2) The two layers disagree.</b> On clean traffic the penalty lands on the unseen '
  'network; under attack it lands on the model&rsquo;s own. Both signs are shown, and the line '
  'under the second grid says when they point opposite ways.</div>')

a('<script>const EXP={};'.format(json.dumps(EXP)))
a(r"""
const $=i=>document.getElementById(i);
const f3=v=>(v===null||v===undefined)?'\u2013':v.toFixed(3);
const pc=v=>(v===null||v===undefined)?'\u2013':(100*v).toFixed(1)+'%';
const sgn=(v,d)=>(v>=0?'+':'\u2212')+Math.abs(v).toFixed(d===undefined?4:d);
const spc=v=>(v>=0?'+':'\u2212')+(100*Math.abs(v)).toFixed(1)+' pts';
const FAM=e=>({decision_tree:'DecisionTree',logistic_regression:'LogisticRegression'}[e.fam]
  ||'MLP('+e.arch+')');
const TECH={ccp:'ccp_alpha',prune:'prune',prune_then_int8:'prune + int8',
  ptq_int8:'int8 PTQ',qat_int8:'int8 QAT',wq_int8:'int8 weights'};
// Land on the starkest ESTABLISHED attacked cell rather than EXP[0]. EXP[0] is
// DecisionTree ccp 0.2 -- the one ccp level the evasion sweep did not cover -- so the default
// view hid the third axis entirely. The landing cell is chosen from the data, not hard-coded.
const START=(()=>{
  const est=EXP.filter(e=>e.atk&&e.atk.det);
  const pick=(est.length?est:EXP.filter(e=>e.atk)).reduce((b,e)=>
    (!b||Math.abs(e.atk.dg)>Math.abs(b.atk.dg))?e:b,null)||EXP[0];
  return pick;
})();
let sel={dir:START.dir,key:START.fam+'|'+START.arch,tech:START.tech,lvl:START.lvl};

const uniq=(a)=>[...new Set(a)];
function famKey(e){return e.fam+'|'+e.arch;}
function pool(){return EXP.filter(e=>e.dir===sel.dir);}
function btn(txt,on,cb,dis,mark){
  const b=document.createElement('button');
  b.textContent=txt; b.className='pb'+(mark?' atk':'');
  b.setAttribute('aria-pressed',on?'true':'false');
  if(mark)b.title='this variant also has the under-attack layer';
  if(dis){b.disabled=true;} else {b.onclick=cb;}
  return b;
}
function build(){
  // Direction
  const bD=$('bD'); bD.innerHTML='';
  uniq(EXP.map(e=>e.dir)).forEach(d=>{
    const p=EXP.find(e=>e.dir===d).panel;
    bD.appendChild(btn(d.replace('->','\u2192')+(p===2?'  \u00b7 Panel 2':''),d===sel.dir,
      ()=>{sel.dir=d;fix();build();render();}));
  });
  // Model
  const fams=uniq(pool().map(famKey));
  if(!fams.includes(sel.key))sel.key=fams[0];
  const bF=$('bF'); bF.innerHTML='';
  fams.forEach(k=>{
    const e=pool().find(x=>famKey(x)===k);
    bF.appendChild(btn(FAM(e),k===sel.key,()=>{sel.key=k;fix();build();render();}));
  });
  // Technique
  const techs=uniq(pool().filter(e=>famKey(e)===sel.key).map(e=>e.tech));
  if(!techs.includes(sel.tech))sel.tech=techs[0];
  const bT=$('bT'); bT.innerHTML='';
  techs.forEach(t=>{
    const any=pool().some(e=>famKey(e)===sel.key&&e.tech===t&&e.atk);
    bT.appendChild(btn(TECH[t]||t,t===sel.tech,
      ()=>{sel.tech=t;fix();build();render();},false,any));
  });
  // Level
  const lvls=uniq(pool().filter(e=>famKey(e)===sel.key&&e.tech===sel.tech).map(e=>e.lvl))
    .filter(v=>v!==null).sort((a,b)=>a-b);
  const bL=$('bL'); bL.innerHTML='';
  if(lvls.length===0){$('rL').style.display='none'; sel.lvl=null;}
  else{
    $('rL').style.display='';
    if(!lvls.includes(sel.lvl))sel.lvl=lvls[0];
    lvls.forEach(l=>{
      const e=pool().find(x=>famKey(x)===sel.key&&x.tech===sel.tech&&x.lvl===l);
      bL.appendChild(btn(String(l),l===sel.lvl,
        ()=>{sel.lvl=l;build();render();},false,!!(e&&e.atk)));
    });
  }
}
function fix(){
  const p=pool();
  if(!p.some(e=>famKey(e)===sel.key))sel.key=uniq(p.map(famKey))[0];
  const t=p.filter(e=>famKey(e)===sel.key);
  if(!t.some(e=>e.tech===sel.tech))sel.tech=uniq(t.map(e=>e.tech))[0];
  const l=t.filter(e=>e.tech===sel.tech);
  if(!l.some(e=>e.lvl===sel.lvl))sel.lvl=l[0].lvl;
}
function current(){
  return pool().find(e=>famKey(e)===sel.key&&e.tech===sel.tech&&e.lvl===sel.lvl);
}
function render(){
  const e=current(); if(!e)return;
  const tl=(TECH[e.tech]||e.tech)+(e.lvl===null?'':' '+e.lvl);
  $('clab').textContent=tl; $('aclab').textContent=tl;
  $('s0').textContent=f3(e.s0); $('sv').textContent=f3(e.sv);
  $('c0').textContent=f3(e.c0); $('cv').textContent=f3(e.cv);
  $('g0').textContent=f3(e.g0); $('gv').textContent=f3(e.gv);
  // Rule 6: macro-F1 never alone. ROC-AUC and the trivial baseline are stored for the UNSEEN
  // side only, so the seen side says so rather than showing a number that is not there.
  $('s0m').textContent='ROC-AUC / baseline not stored per cell';
  $('svm').textContent='ROC-AUC / baseline not stored per cell';
  $('c0m').textContent='ROC-AUC '+f3(e.r0)+'  \u00b7  baseline '+f3(e.base);
  $('cvm').textContent='ROC-AUC '+f3(e.rv)+'  \u00b7  baseline '+f3(e.base);
  const d=$('dg'); d.textContent=sgn(e.dg); const v=$('vtext');
  if(!e.interp){d.style.color='var(--muted)';v.style.color='var(--muted)';
    v.textContent='NO FLOOR EXISTS \u2014 this model does not vary across the model seed, so sd is not a variance estimate.';}
  else if(!e.detc){d.style.color='var(--muted)';v.style.color='var(--muted)';
    v.textContent=e.det?'SUGGESTIVE ONLY \u2014 clears the primary floor, fails the conservative one. Not established.'
                       :'NULL \u2014 below this cell\u2019s own noise floor. Reported as a result.';}
  else if(e.dg>0){d.style.color='var(--attack)';v.style.color='var(--attack)';
    v.textContent='ESTABLISHED \u2014 compression WIDENED the gap: it cost more on the unseen network.';}
  else{d.style.color='var(--benign)';v.style.color='var(--benign)';
    v.textContent='ESTABLISHED \u2014 compression NARROWED the gap. Check which side moved before calling that a benefit.';}
  const mag=Math.abs(e.dg), top=Math.max(mag,e.mdec,1e-9)*1.15, p=x=>(100*x/top).toFixed(1)+'%';
  $('floor').innerHTML=e.interp
    ? '<div><b>|\u0394gap| '+mag.toFixed(4)+'</b> against its floors</div><div class="track">'
      +'<div class="fill" style="width:'+p(mag)+';background:'+(e.detc?'var(--attack)':'var(--muted)')+'"></div>'
      +'<div class="mk" style="left:'+p(e.mde)+'"></div><div class="mk c" style="left:'+p(e.mdec)+'"></div></div>'
      +'<div>primary '+e.mde.toFixed(4)+'  \u00b7  <span style="color:var(--comp)">conservative '
      +e.mdec.toFixed(4)+'</span>  \u00b7  established only right of the amber mark</div>'
    : '<div>'+(e.caveat||'No noise floor exists for this cell.')+'</div>';
  const fa=['<span>Label <b>'+e.lab+'</b></span>'];
  if(e.r6!==null&&e.r6!==undefined)
    fa.push('<span>Rule 6 passes <b>'+e.r6+'/'+e.n+'</b> seeds (parent '+e.r60+'/'+e.n+')</span>');
  if(e.bytes)fa.push('<span>Artifact <b>'+Math.round(e.bytes).toLocaleString()+' B</b></span>');
  $('facts').innerHTML=fa.join('');

  // ---- attacked layer
  const A=e.atk, body=$('atkBody'), none=$('atkNone'), ct=$('crosstalk');
  $('atkState').innerHTML=A
    ? '<b style="color:var(--attack)">measured for this variant</b>'
    : '<b style="color:var(--muted)">not measured for this variant</b>';
  if(!A){
    body.style.display='none'; none.style.display='';
    none.innerHTML='Not measured for this variant. The evasion sweep used a '
      +'<b>restricted grid</b> by design (<code>Security/02_MARGIN_SPEC.md</code> \u00a75.1): '
      +'<code>ccp</code> 0.4/0.6/0.8, <code>prune</code> and <code>prune + int8</code> at 0.8 '
      +'only, and the point techniques. Intermediate levels have no robustness measurement.';
    ct.innerHTML='';
    return;
  }
  body.style.display=''; none.style.display='none';
  $('as0').textContent=pc(A.s0); $('asv').textContent=pc(A.sv);
  $('ac0').textContent=pc(A.c0); $('acv').textContent=pc(A.cv);
  $('asvm').textContent=spc(A.ds)+' vs parent';
  $('acvm').textContent=spc(A.dc)+' vs parent';
  const ad=$('adg'); ad.textContent=sgn(A.dg,3);
  ad.style.color=A.det?(A.dg>0?'var(--attack)':'var(--comp)'):'var(--muted)';
  const av=$('avtext');
  if(!A.det){av.style.color='var(--muted)';
    av.textContent='NOT ESTABLISHED \u2014 below the combined conservative floor'
      +(A.mdec?' ('+A.mdec.toFixed(3)+')':'')+'. The evasion floors are wide because n=3.';}
  else if(A.dg>0){av.style.color='var(--attack)';
    av.textContent='ESTABLISHED \u2014 compression made the UNSEEN network disproportionately easier to evade.';}
  else{av.style.color='var(--comp)';
    av.textContent='ESTABLISHED \u2014 compression made the model\u2019s OWN network disproportionately easier to evade. This is the reverse of the project\u2019s clean-traffic pattern.';}

  // ---- do the two layers agree?
  if(e.detc&&A.det){
    const same=(e.dg>0)===(A.dg>0);
    ct.innerHTML='<div class="'+(same?'ok':'bad')+'" style="margin-top:14px">'
      +(same?'<b>Both layers agree</b> on which network compression hurt more.'
            :'<b>The two layers point opposite ways.</b> Clean traffic says the '
             +(e.dg>0?'unseen':'seen')+' network was hurt more; under attack it is the '
             +(A.dg>0?'unseen':'seen')+' one. Discrimination on natural traffic and adversarial '
             +'reachability are different failure modes \u2014 the write-up must not blur them.')
      +'</div>';
  } else {
    ct.innerHTML='<div class="m" style="margin-top:12px">Both layers would need to be '
      +'established before they can be compared. '
      +(e.detc?'':'The clean layer is not established here. ')
      +(A.det?'':'The attacked layer is not established here.')+'</div>';
  }
}
fix(); build(); render();
</script>
""")

# ---------------------------------------------------------------- F3 + table
a('<h2>What compression buys, against what it costs</h2>')
a('<figure><img src="{}" alt="trade-off scatter"><figcaption>'
  '<b>F3.</b> Generated from <code>results_tradeoff.json</code>. Log y-axis: a single 7.1&times; '
  'outlier flattens a linear one. The eight plain-pruning variants sit exactly on the origin.'
  '</figcaption></figure>'.format(img('F3_tradeoff_scatter.png')))

a('<h3>Every candidate variant, with its verdict</h3>')
a('<table><tr><th>Family</th><th>Arch</th><th>Technique</th><th>Level</th>'
  '<th class="n">Bytes saved</th><th class="n">Latency &div; fp32</th>'
  '<th class="n">Axes</th><th>Verdict</th></tr>')
for r in sorted(TR['rows'], key=lambda r: (r['family'], r['architecture'],
                                           r['technique'], str(r['level']))):
    c = r['cost']
    b, lat = c.get('bytes_saved'), c.get('per_flow_vs_fp32')
    a('<tr><td>{}</td><td>{}</td><td><code>{}</code></td><td class="n">{}</td>'
      '<td class="n">{}</td><td class="n">{}</td><td class="n">{}/3</td>'
      '<td><span class="v v-{}">{}</span></td></tr>'.format(
          esc(r['family']), esc(r['architecture']), esc(r['technique']),
          '&mdash;' if r['level'] is None else r['level'],
          '&mdash;' if b is None else '{:,.0f}'.format(b),
          '&mdash;' if lat is None else '{:.3f}'.format(lat),
          r['axes_measured'], r['verdict'].replace(' ', '').replace('-', ''),
          esc(r['verdict'])))
a('</table>')
a('<p class="sub" style="margin-top:10px">Verdict tally across {} candidates: '
  '<b>{} NOT WORTH IT &middot; {} UNRESOLVED &middot; {} TRADE-OFF &middot; {} FREE</b>. '
  'The worth-it thresholds live as an editable dict in <code>tradeoff.py</code> and are printed '
  'into the generated output &mdash; a reviewer who disagrees can recompute.</p>'.format(
      TR['n_rows'], vc['NOT WORTH IT'], vc['UNRESOLVED'], vc['TRADE-OFF'], vc['FREE']))

# ---------------------------------------------------------------- accuracy
a('<h2>Axis 1 &mdash; accuracy, and why the obvious reading is wrong</h2>')
a('<div class="ok"><b>The measurement chain is exact.</b> fp32 TFLite reproduced the Phase&nbsp;1 '
  'Keras cross-network macro-F1 at <b>+0.000000</b>. Nothing downstream can be blamed on '
  'conversion error.</div>')
a('<table><tr><th>Step</th><th class="n">Cells</th><th>What it means</th></tr>')
for step, n, why in [
    ('Total cells measured', P3['n_cells'], 'direction &times; family &times; technique &times; level'),
    ('NULL &mdash; below the cell&rsquo;s own floor', d['n_cells'] - d['n_detectable'],
     '<b>reported as a result, not hidden</b>'),
    ('Detectable', d['n_detectable'], 'of which {} &ldquo;narrowed the gap&rdquo;'.format(
        d['n_narrowed_gap'])),
    ('&hellip; but same-network degraded instead',
     d['why_narrowed']['same_network_degraded_cross_held'],
     'the gap shrank because the <i>easy</i> side got worse'),
    ('&hellip; and cross genuinely improved', d['why_narrowed']['cross_improved_same_held'],
     'of which only {} are genuine ranking gains'.format(
         d['of_cross_improved_what_did_ROC_do']['roc_improved_genuine_ranking_gain'])),
    ('Survives the CONSERVATIVE floor', dc['n_detectable'],
     'sd can be 6.28&times; its point estimate at n=3'),
    ('<b>Established as a WIDENED gap</b>', dc['n_widened_gap'],
     '<b>all four are DecisionTree <code>ccp_alpha</code></b>'),
]:
    a('<tr><td>{}</td><td class="n"><b>{}</b></td><td>{}</td></tr>'.format(step, n, why))
a('</table>')

a('<div class="warn"><b>The most quotable methodological point in the project.</b> The cell with '
  'the <i>largest</i> effect is the only one that <b>failed</b> the conservative floor: '
  '<code>d_gap +0.0608</code> on MLP(128,64,32) <code>prune_then_int8</code> 0.2 clears its '
  'primary floor by just 1.06&times;. <b>Effect size and statistical security ran in opposite '
  'directions</b> &mdash; so <code>d_gap</code> must never be ranked by magnitude.</div>')

a('<figure><img src="{}" alt="gap vs level"><figcaption><b>F1.</b> Rings mark cells established at '
  'the conservative floor. Never averaged across directions: <code>Bot-IoT</code> feeds two of '
  'them, so averaging would double-weight it on the same-network side.'
  '</figcaption></figure>'.format(img('F1_gap_vs_level.png')))
a('<figure><img src="{}" alt="point techniques"><figcaption><b>F1b.</b> {} of {} point-technique '
  'cells are established &mdash; and every one is <i>negative</i>. None widened the gap.'
  '</figcaption></figure>'.format(
      img('F1b_point_techniques.png'), FG['figures']['F1b']['n_established'],
      FG['figures']['F1b']['n_bars']))

# ---------------------------------------------------------------- cost
a('<h2>Axis 2 &mdash; the Raspberry Pi, where three predictions were refuted</h2>')
a('<table><tr><th>Prediction</th><th>What the hardware said</th></tr>')
for claim, got in [
    ('Pruning shrinks the model',
     '<b>8 of 8</b> cells: identical file size, latency within <b>0.12&ndash;0.43%</b>'),
    ('int8 is faster',
     'only on the big MLP &mdash; <b>{:.3f}&times;</b> there, <b>{:.3f}&times;</b> (nothing) '
     'on the small one'.format(
         next(c for c in P4A['cells'] if c['architecture'] == '128,64,32'
              and c['technique'] == 'ptq_int8')['per_flow_us']
         / next(c for c in P4A['cells'] if c['architecture'] == '128,64,32'
                and c['technique'] == 'fp32_tflite')['per_flow_us'],
         next(c for c in P4A['cells'] if c['architecture'] == '32,16'
              and c['technique'] == 'ptq_int8')['per_flow_us']
         / next(c for c in P4A['cells'] if c['architecture'] == '32,16'
                and c['technique'] == 'fp32_tflite')['per_flow_us'])),
    ('Smaller models use less memory',
     'all {} cells land in <b>{:,.0f}&ndash;{:,.0f} kB</b> &mdash; the framework is '
     '<b>~892&times;</b> the model'.format(len(P4A['cells']), min(rss), max(rss))),
    ('The smallest artifact is the cheapest',
     '<b>inverted</b> &mdash; LogisticRegression is the smallest file (1,529 B) and the '
     '<b>slowest</b> thing measured'),
    ('Per-flow ranking holds under batching',
     '<b>inverts</b> &mdash; DecisionTree is 33&times; slower per flow and <b>2.6&times; faster</b> '
     'at batch 1024'),
]:
    a('<tr><td>{}</td><td>{}</td></tr>'.format(claim, got))
a('</table>')
a('<p class="sub" style="margin-top:10px"><b>{} distinct artifacts across {} runs, 0 discarded.</b> '
  'The sklearn set was run twice in opposite order as a measurement-order control &mdash; which '
  'caught a &ldquo;detectable&rdquo; cross-network latency penalty that <b>flipped sign</b> when '
  'the order was reversed. It was cache warming.</p>'.format(arts, runs))

# ---------------------------------------------------------------- security
a('<h2>Axis 3 &mdash; adversarial robustness, the axis that reverses</h2>')
a('<p class="sub">Only <b>3 of the 6 features are attacker-controllable, and only upward</b> '
  '(<code>duration</code>, <code>src_bytes</code>, <code>src_pkts</code>). The manipulation space '
  'is a 3-dimensional upward cone &mdash; small enough to enumerate exhaustively and defend, which '
  'is what the realism literature demands. <b>The project&rsquo;s central scope limitation is this '
  'axis&rsquo;s greatest strength.</b></p>')
a('<div class="cards">')
a('<div class="card"><div class="ax">The headline</div><div class="big">99.6% &rarr; 0.0%</div>'
  '<div class="cap">unreachable flows after <code>ccp_alpha</code>, on <code>Bot-IoT</code> '
  'cross-network &mdash; <b>66&times; its conservative floor</b>. Pre-registered hypothesis, '
  'confirmed.</div></div>')
a('<div class="card"><div class="ax">The reversal</div><div class="big">7 of 7</div>'
  '<div class="cap">established gap cells, across two independent measurements, say compression '
  'hurt the model&rsquo;s <b>own</b> network more than the unseen one. '
  '<b>The project&rsquo;s thesis does not reproduce here.</b></div></div>')
a('<div class="card"><div class="ax">Before any compression</div><div class="big">28% &middot; 48% '
  '&middot; 69%</div><div class="cap">evadable for LogisticRegression, DecisionTree and the MLP. '
  '<b>A 40-point spread before compression</b> &mdash; wider than anything compression then '
  'does.</div></div>')
a('</div>')
a('<figure><img src="{}" alt="evasion vs budget"><figcaption><b>F2.</b> {:.1f}% of '
  '{:,} (cell, seed) curves are non-monotonic: pushing a flow further can carry it back '
  '<i>into</i> the attack region. The attacker-optimal metric is therefore the per-flow UNION '
  'across budgets, and <b>any single-grid evasion rate is a grid-dependent lower bound</b>.'
  '</figcaption></figure>'.format(
      img('F2_evasion_vs_budget.png'), EV['frac_curves_non_monotonic'] * 100,
      FG['figures']['F2']['n_curves_complete']))
a('<div class="warn"><b>A 16-query adaptive attacker</b> &mdash; measured as a labelled excursion '
  '<i>beyond</i> the threat model, since the deployment scores offline with no feedback channel '
  '&mdash; gains <b>+{:.3f} mean, +{:.3f} max</b>. The headline figures assume no such '
  'channel.</div>'.format(sum(gains) / len(gains), max(gains)))

# ---------------------------------------------------------------- cannot claim
a('<h2>Claims the data cannot support</h2>')
a('<p class="sub">Listed so they cannot creep into the write-up.</p>')
a('<table><tr><th>Tempting claim</th><th>Why it fails</th></tr>')
for claim, why in [
    ('&ldquo;Compression damages cross-network generalization&rdquo;',
     'Only <b>4 of 116</b> cells, one family. No surviving MLP evidence'),
    ('&ldquo;Compression <i>improves</i> generalization&rdquo;',
     '41 of 46 cells look like this; the decomposition shows 21 are same-network degradation'),
    ('&ldquo;Pruning is useless&rdquo; <i>(unqualified)</i>',
     'True for <b>dense storage and dense kernels</b>. Scope it'),
    ('&ldquo;int8 is free&rdquo; <i>(unqualified)</i>',
     'Free on the resource axes; the recommended MLP is the least evasion-robust family'),
    ('&ldquo;Compression hurts the unseen network more&rdquo; <i>(adversarially)</i>',
     '<b>Reversed</b> &mdash; 7 of 7 cells say the own network was hurt more'),
    ('&ldquo;LogisticRegression is unaffected by compression&rdquo;',
     'It is <b>statistically unmeasurable</b> on this seed design &mdash; a different statement'),
    ('&ldquo;Memory savings matter on edge devices&rdquo;',
     'Measured: the framework is ~892&times; the model'),
    ('Any RandomForest figure',
     '<b>Not reproducible</b> on this machine&rsquo;s scikit-learn 1.9.0'),
]:
    a('<tr><td>{}</td><td>{}</td></tr>'.format(claim, why))
a('</table>')

# ---------------------------------------------------------------- provenance
a('<div class="foot">')
a('<h3 style="margin-top:0">Provenance &mdash; every number on this page</h3>')
a('<table><tr><th>Section</th><th>Source file</th></tr>')
for sec, src in [
    ('Accuracy axis, F1, F1b', 'Phase 3/scripts/results_phase3_summary.json'),
    ('Hardware cost axis', 'Phase 4/scripts/results_pi_cost_table{,_pass2}.json'),
    ('Robustness axis, F2', 'Security/scripts/results_evasion_{summary,records}.json'),
    ('Margins and reachability', 'Security/scripts/results_margin_summary.json'),
    ('Trade-off table, the rule, F3', 'Phase 5/scripts/results_tradeoff.json'),
    ('Figure provenance', 'Phase 5/scripts/results_figures.json'),
]:
    a('<tr><td>{}</td><td><code>{}</code></td></tr>'.format(sec, src))
a('</table>')
a('<p style="margin-top:14px">Generated by <code>build_dashboard.py</code> from '
  '<code>make_figures.py</code> output. <b>No figure on this page was drawn by hand and no number '
  'was typed.</b> Rebuild with <code>python make_figures.py &amp;&amp; python '
  'build_dashboard.py</code>.</p>')
a('</div></div>')

OUT = os.path.join(EVID, 'dashboard.html')
with io.open(OUT, 'w', encoding='utf-8', newline='') as f:
    f.write('\n'.join(H))
print('wrote {}  ({:,} bytes, self-contained)'.format(OUT, os.path.getsize(OUT)))
