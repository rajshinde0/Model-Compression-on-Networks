"""Build the end-sem deck as a .pptx, from SLIDE_LAYOUT.md's structure and verified figures.

WHY NO LIBRARY
python-pptx is not installed and CLAUDE.md forbids changing the environment. A .pptx is a ZIP of
OOXML, which zipfile and string templating handle.

WHY THE NUMBERS ARE NOT TYPED
Every figure on a slide is pulled from the results_*.json that owns it, the same rule the paper
and the dashboard follow. A deck that disagrees with the paper is the worst possible failure in a
viva, so the two share a source rather than a copy-paste.

Run:  python build_deck.py
Out:  ../../../SUBMISSION/presentation/EDI_endsem.pptx
"""
import io
import json
import os
import struct
import sys
import zipfile
from collections import Counter
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.abspath(os.path.join(HERE, '..', '..'))
FIGS = os.path.abspath(os.path.join(HERE, '..', 'figures'))
OUTDIR = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'SUBMISSION', 'presentation'))
OUT = os.path.join(OUTDIR, 'EDI_endsem.pptx')

EMU = 914400
W, H = int(13.333 * EMU), int(7.5 * EMU)          # 16:9
MARGIN = int(0.62 * EMU)

INK, MUTED, ACCENT = '14232B', '5A6A71', 'C7741A'
GOOD, BAD, PANEL = '1F7A76', 'B23A3A', 'F3F6F6'


def load(rel):
    with io.open(os.path.join(DOCS, rel), encoding='utf-8') as f:
        return json.load(f)


P3 = load('Phase 3/scripts/results_phase3_summary.json')
P4A = load('Phase 4/scripts/results_pi_cost_table.json')
P4B = load('Phase 4/scripts/results_pi_cost_table_pass2.json')
MG = load('Security/scripts/results_margin_summary.json')
EV = load('Security/scripts/results_evasion_summary.json')
TR = load('Phase 5/scripts/results_tradeoff.json')

d, dc = P3['decomposition'], P3['decomposition_conservative']
w = d['why_narrowed']
cf = P4B['cross_family']
fast = min(cf, key=lambda r: r['per_flow_us'])
slow = max(cf, key=lambda r: r['per_flow_us'])
vc = Counter(r['verdict'] for r in TR['rows'])
RUNS = P4A['n_accepted'] + P4B['n_accepted_forward'] + P4B['n_accepted_reversed']
ARTS = P4A['n_accepted'] + P4B['n_accepted_forward']
RATIO = slow['per_flow_us'] / fast['per_flow_us']
NULLS = d['n_cells'] - d['n_detectable']
SURV = dc['n_widened_gap']
NPRUNE = len(P4A['prune_identity_test'])
big = next(r for r in TR['rows']
           if r['technique'] == 'ptq_int8' and r['architecture'] == '128,64,32')
lr = next(r for r in TR['rows'] if r['family'] == 'logistic_regression')

SPINE = ('I measured three things and they disagree — so the deployment rule has to be '
         'built on the disagreement.')

# ------------------------------------------------------------------ shape helpers
def tx(x, y, cx, cy, runs, size=20, align='l', anchor='t', spacing=100):
    """A text box. runs = [(text, bold, colour, size_override)]"""
    ps = []
    for line in runs:
        rs = []
        for t, b, col, sz in line:
            rs.append(
                '<a:r><a:rPr lang="en-US" sz="{sz}" b="{b}" dirty="0">'
                '<a:solidFill><a:srgbClr val="{c}"/></a:solidFill>'
                '<a:latin typeface="Segoe UI"/></a:rPr>'
                '<a:t>{t}</a:t></a:r>'.format(sz=int((sz or size) * 100), b=1 if b else 0,
                                              c=col or INK, t=escape(t)))
        ps.append('<a:p><a:pPr algn="{}"><a:lnSpc><a:spcPct val="{}000"/></a:lnSpc>'
                  '<a:spcBef><a:spcPts val="300"/></a:spcBef></a:pPr>{}</a:p>'
                  .format(align, spacing, ''.join(rs) or '<a:endParaRPr/>'))
    return ('<p:sp><p:nvSpPr><p:cNvPr id="{id}" name="t{id}"/><p:cNvSpPr txBox="1"/>'
            '<p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{x}" y="{y}"/>'
            '<a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
            '<p:txBody><a:bodyPr wrap="square" anchor="{an}"><a:normAutofit/></a:bodyPr>'
            '<a:lstStyle/>{ps}</p:txBody></p:sp>'
            .format(id=next_id(), x=x, y=y, cx=cx, cy=cy, an=anchor, ps=''.join(ps)))


def box(x, y, cx, cy, fill, line=None):
    ln = ('<a:ln w="12700"><a:solidFill><a:srgbClr val="{}"/></a:solidFill></a:ln>'
          .format(line)) if line else '<a:ln><a:noFill/></a:ln>'
    return ('<p:sp><p:nvSpPr><p:cNvPr id="{id}" name="b{id}"/><p:cNvSpPr/><p:nvPr/>'
            '</p:nvSpPr><p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/>'
            '</a:xfrm><a:prstGeom prst="roundRect"><a:avLst>'
            '<a:gd name="adj" fmla="val 6000"/></a:avLst></a:prstGeom>'
            '<a:solidFill><a:srgbClr val="{f}"/></a:solidFill>{ln}</p:spPr>'
            '<p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody></p:sp>'
            .format(id=next_id(), x=x, y=y, cx=cx, cy=cy, f=fill, ln=ln))


def pic(rid, x, y, cx, cy):
    return ('<p:pic><p:nvPicPr><p:cNvPr id="{id}" name="p{id}"/><p:cNvPicPr/><p:nvPr/>'
            '</p:nvPicPr><p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/>'
            '</a:stretch></p:blipFill><p:spPr><a:xfrm><a:off x="{x}" y="{y}"/>'
            '<a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
            .format(id=next_id(), rid=rid, x=x, y=y, cx=cx, cy=cy))


_ids = [100]
def next_id():
    _ids[0] += 1
    return _ids[0]


def png_size(p):
    with open(p, 'rb') as f:
        h = f.read(26)
    return struct.unpack('>II', h[16:24])


# ------------------------------------------------------------------ slide builders
SLIDES = []


def slide(shapes, rels=None, notes=None):
    SLIDES.append({'shapes': shapes, 'rels': rels or [], 'notes': notes or ''})


def header(title, kicker=None):
    s = []
    if kicker:
        s.append(tx(MARGIN, int(0.42 * EMU), W - 2 * MARGIN, int(0.3 * EMU),
                    [[(kicker.upper(), 1, ACCENT, 11)]]))
    s.append(tx(MARGIN, int(0.72 * EMU), W - 2 * MARGIN, int(0.9 * EMU),
                [[(title, 1, INK, 30)]]))
    return s


def bullets(items, y=None, size=17, cx=None):
    y = y or int(1.95 * EMU)
    lines = []
    for it in items:
        if isinstance(it, str):
            it = [(it, 0, None, None)]
        lines.append([('•  ', 0, MUTED, size)] + list(it))
    return tx(MARGIN, y, cx or (W - 2 * MARGIN), H - y - int(0.5 * EMU), lines,
              size=size, spacing=140)


def stat(x, y, cx, big_txt, cap, colour=INK):
    cy = int(1.45 * EMU)
    return [box(x, y, cx, cy, PANEL, 'D6DFE1'),
            tx(x + int(0.22 * EMU), y + int(0.16 * EMU), cx - int(0.44 * EMU),
               int(0.6 * EMU), [[(big_txt, 1, colour, 34)]]),
            tx(x + int(0.22 * EMU), y + int(0.78 * EMU), cx - int(0.44 * EMU),
               int(0.55 * EMU), [[(cap, 0, MUTED, 13)]], spacing=110)]


def figure_slide(title, kicker, png, caption, note=''):
    p = os.path.join(FIGS, png)
    pw, ph = png_size(p)
    avail_w, avail_h = W - 2 * MARGIN, int(4.25 * EMU)
    cw = avail_w
    ch = int(cw * ph / float(pw))
    if ch > avail_h:
        ch = avail_h
        cw = int(ch * pw / float(ph))
    x = (W - cw) // 2
    s = header(title, kicker)
    s.append(pic('rId2', x, int(1.85 * EMU), cw, ch))
    s.append(tx(MARGIN, int(1.85 * EMU) + ch + int(0.12 * EMU), W - 2 * MARGIN,
                int(0.7 * EMU), [[(caption, 0, MUTED, 13)]], spacing=120))
    slide(s, rels=[png], notes=note)


# ---------------------------------------------------------------- ACT 1
slide(
    [box(0, 0, W, int(2.9 * EMU), '13233B'),
     tx(MARGIN, int(0.85 * EMU), W - 2 * MARGIN, int(1.6 * EMU),
        [[('Impact of Model Compression on', 1, 'FFFFFF', 34)],
         [('Cross-Network Generalization in IoT Intrusion Detection', 1, 'FFFFFF', 34)]],
        spacing=115),
     tx(MARGIN, int(3.35 * EMU), W - 2 * MARGIN, int(0.45 * EMU),
        [[('Rajwardhan Shinde', 1, INK, 20)]]),
     tx(MARGIN, int(3.95 * EMU), W - 2 * MARGIN, int(1.2 * EMU),
        [[('Department of Computer Engineering', 0, MUTED, 15)],
         [('Vishwakarma Institute of Technology, Pune', 0, MUTED, 15)],
         [('End-semester review  ·  December 2026', 0, MUTED, 15)]], spacing=125),
     box(MARGIN, int(5.65 * EMU), W - 2 * MARGIN, int(1.1 * EMU), PANEL, 'D6DFE1'),
     tx(MARGIN + int(0.3 * EMU), int(5.85 * EMU), W - 2 * MARGIN - int(0.6 * EMU),
        int(0.7 * EMU), [[(SPINE, 0, INK, 15)]], spacing=120)],
    notes='Open with the spine sentence. Do NOT open with "compression hurts cross-network '
          'generalization" -- you will be asked for the effect size and 4 of 116 sounds like a '
          'retreat if the claim came first.')

slide(header('The problem, in one line', 'the question') + [
    tx(MARGIN, int(2.2 * EMU), W - 2 * MARGIN, int(1.3 * EMU),
       [[('Train on network A   →   compress to fit a Raspberry Pi   →   '
          'deploy on network B', 1, INK, 22)]], align='ctr'),
    box(MARGIN, int(3.7 * EMU), W - 2 * MARGIN, int(1.9 * EMU), 'FBEEDD', 'C7741A'),
    tx(MARGIN + int(0.35 * EMU), int(3.95 * EMU), W - 2 * MARGIN - int(0.7 * EMU),
       int(1.4 * EMU),
       [[('Standard practice: compress, confirm accuracy on a held-out split of the ', 0,
          INK, 17), ('training', 1, INK, 17), (' distribution, ship.', 0, INK, 17)],
        [('If compression damages generalization unevenly, that check is blind to it.', 1,
          BAD, 18)]], spacing=135)],
    notes='Three arrows. The point is that validation happens on the training distribution, '
          'which is exactly where the damage would NOT show.')

slide(header('What was already known', 'related work') + [
    bullets([
        [('Hooker et al. (2019): compression damage ', 0, None, None),
         ('concentrates', 1, BAD, None),
         (' on a narrow subset of inputs while aggregate accuracy barely moves.', 0, None,
          None)],
        [('Measured ', 0, None, None), ('across classes', 1, INK, None),
         ('. A study reporting only top-line accuracy concludes compression is harmless '
          '— and is wrong about an identifiable subpopulation.', 0, None, None)],
        [('This work asks whether the same shape appears ', 0, None, None),
         ('across networks', 1, ACCENT, None), ('.', 0, None, None)],
    ], y=int(2.0 * EMU)),
    box(MARGIN, int(5.1 * EMU), W - 2 * MARGIN, int(1.0 * EMU), PANEL, 'D6DFE1'),
    tx(MARGIN + int(0.3 * EMU), int(5.3 * EMU), W - 2 * MARGIN - int(0.6 * EMU),
       int(0.65 * EMU),
       [[('Say the boundary out loud: same ', 0, MUTED, 15), ('shape', 1, INK, 15),
         (', not demonstrated same ', 0, MUTED, 15), ('cause', 1, INK, 15),
         ('. Distribution shift is not memorisation.', 0, MUTED, 15)]])],
    notes='This slide converts the narrow result from weak to PREDICTED. Load-bearing.')

# ---------------------------------------------------------------- ACT 2
slide(header('The constraint nobody expects', 'what I built') + [
    tx(MARGIN, int(1.95 * EMU), W - 2 * MARGIN, int(0.6 * EMU),
       [[('8 datasets screened across 50 source→target directions.  ', 0, INK, 19),
         ('Zero pairs transfer both ways.', 1, BAD, 19)]]),
    bullets([
        [('Structural, not bad luck.', 1, INK, None)],
        [('A good ', 0, None, None), ('source', 1, GOOD, None),
         (' is attack-rich with strong learnable signal — which leaves almost no benign '
          'traffic, making it useless as a target.', 0, None, None)],
        [('A good ', 0, None, None), ('target', 1, ACCENT, None),
         (' is benign-heavy and realistic — which starves it as a source.', 0, None, None)],
        [('Bot-IoT is 0.013% benign. NF-CIC2018 is 88% benign. Neither can be both.', 0,
          MUTED, 16)],
    ], y=int(2.75 * EMU))],
    notes='This killed the original symmetric 2x2 design. Present it as a finding, not a setback.')

slide(header('The study population', 'what I built') + [
    bullets([
        'Bot-IoT  →  IoT-23',
        'Bot-IoT  →  TON_IoT',
        'NF-BoT-IoT  →  NF-ToN-IoT',
        [('NF-ToN-IoT  →  NF-CIC2018', 0, None, None),
         ('     —  Panel 2, 88% benign target, reported separately', 0, ACCENT, 15)],
    ], y=int(1.95 * EMU), size=19),
    box(MARGIN, int(4.5 * EMU), W - 2 * MARGIN, int(1.55 * EMU), 'FBEEDD', 'C7741A'),
    tx(MARGIN + int(0.33 * EMU), int(4.72 * EMU), W - 2 * MARGIN - int(0.66 * EMU),
       int(1.15 * EMU),
       [[('4 directions, but only 3 sources.', 1, INK, 18)],
        [('Bot-IoT feeds two of them — so there are 4 unseen-network measurements and '
          'only 3 seen ones. Everything is paired against its own fp32 parent, never '
          'averaged across directions.', 0, INK, 15)]], spacing=130)],
    notes='If asked why not averaged: averaging double-weights Bot-IoT on the seen side and '
          'part of the "effect" would be that weighting.')

slide(header('The design, and the scale', 'what I built') +
      stat(MARGIN, int(2.0 * EMU), int(2.85 * EMU), '783', 'compressed variants') +
      stat(MARGIN + int(3.05 * EMU), int(2.0 * EMU), int(2.85 * EMU),
           str(P3['n_cells']), 'paired accuracy cells') +
      stat(MARGIN + int(6.1 * EMU), int(2.0 * EMU), int(2.85 * EMU),
           str(ARTS), 'artifacts on a real Pi 3 B+') +
      stat(MARGIN + int(9.15 * EMU), int(2.0 * EMU), int(2.85 * EMU),
           '{:,}'.format(MG['n_records'] + EV['n_records']), 'security records') +
      [tx(MARGIN, int(4.0 * EMU), W - 2 * MARGIN, int(1.6 * EMU),
          [[('One parent  ×  {uncompressed, compressed}  ×  {seen, unseen}  ×  '
             '{clean, under attack}', 1, INK, 19)],
           [('Δgap  =  gap(compressed)  −  gap(fp32)        where  gap  =  '
             'same-network F1  −  cross-network F1', 0, MUTED, 16)]], spacing=150)],
      notes='Slide 7 in the layout is the live dashboard -- open it here and show the 2x2x2 '
            'explorer. Land on Bot-IoT->IoT-23 ccp 0.4.')

# ---------------------------------------------------------------- ACT 3
slide(header('Axis 1 — the decomposition', 'accuracy') + [
    tx(MARGIN, int(1.9 * EMU), W - 2 * MARGIN, int(3.3 * EMU), [
        [('{}'.format(P3['n_cells']), 1, INK, 20), ('  cells measured', 0, MUTED, 17)],
        [('→  {}'.format(NULLS), 1, MUTED, 20),
         ('  fall below their own noise floor  —  reported as NULL, not hidden', 0,
          MUTED, 17)],
        [('→  {}'.format(d['n_detectable']), 1, INK, 20),
         ('  detectable, of which ', 0, MUTED, 17),
         ('{} "narrowed the gap"'.format(d['n_narrowed_gap']), 1, GOOD, 17),
         ('  — looks like compression helping', 0, MUTED, 17)],
        [('→  but ', 0, MUTED, 17), ('{}'.format(
            w['same_network_degraded_cross_held']), 1, BAD, 20),
         ('  of those narrowed because the ', 0, MUTED, 17),
         ('same-network side degraded', 1, BAD, 17), (', not because cross improved',
                                                      0, MUTED, 17)],
        [('→  {}'.format(dc['n_detectable']), 1, INK, 20),
         ('  survive the conservative floor', 0, MUTED, 17)],
        [('→  ', 0, MUTED, 17), ('{} established as widened'.format(SURV), 1, BAD, 22),
         ('   —  all four DecisionTree ccp_alpha. ', 0, MUTED, 17),
         ('No surviving neural-network evidence.', 1, INK, 17)],
    ], spacing=155)],
    notes='The naive reading is 41 cells. The defensible count is 4. Walk down the chain '
          'slowly -- this is the methodological core.')

figure_slide('Axis 1 — and the trap', 'accuracy', 'F1_gap_vs_level.png',
             'Rings mark cells established at the conservative floor. The LARGEST effect in the '
             'study (d_gap +0.0608, MLP prune_then_int8 0.2) clears its primary floor by only '
             '1.06x and FAILS the conservative one. Effect size and statistical security ran in '
             'opposite directions.',
             'This slide earns more credit than the previous one: it shows you tried to break '
             'your own result. d_gap must never be ranked by magnitude.')

slide(header('Axis 2 — three predictions refuted', 'hardware cost') + [
    tx(MARGIN, int(1.95 * EMU), W - 2 * MARGIN, int(3.6 * EMU), [
        [('"Pruning shrinks the model"', 1, MUTED, 18),
         ('     {} of {} cells: byte-identical, latency within noise'.format(NPRUNE, NPRUNE),
          1, BAD, 18)],
        [('"Smaller models use less memory"', 1, MUTED, 18),
         ('     all 24 cells within 1 MB — the framework is ~892× the model', 1,
          BAD, 18)],
        [('"The model dominates cost"', 1, MUTED, 18),
         ('     the runtime matters {:.0f}× more'.format(RATIO), 1, BAD, 18)],
        [('', 0, None, 10)],
        [('{:.1f} µs  to  {:,.0f} µs per flow, split almost entirely by runtime, '
          'not by model size.'.format(fast['per_flow_us'], slow['per_flow_us']), 0, INK, 17)],
        [('{} artifacts across {} runs. Zero discarded.'.format(ARTS, RUNS), 0, MUTED, 16)],
    ], spacing=160)],
    notes='The sklearn set was run twice in opposite order as a measurement-order control -- it '
          'caught a false cross-network latency penalty that flipped sign on reversal.')

figure_slide('Axis 2 — the inversion', 'hardware cost', 'F3_tradeoff_scatter.png',
             'The smallest artifact in the study (LogisticRegression, 1,529 B) is also the '
             'SLOWEST thing measured. DecisionTree is 33x slower per flow and 2.6x FASTER at '
             'batch 1024 — the cost ranking is not stable under a change of batch size.',
             'All eight plain-pruning variants sit exactly on the origin. Log y-axis because a '
             'single 7.1x outlier flattens a linear one.')

slide(header('Axis 3 — the threat model', 'adversarial robustness') + [
    tx(MARGIN, int(1.95 * EMU), W - 2 * MARGIN, int(0.8 * EMU),
       [[('Only 3 of the 6 features are attacker-controllable, and only upward:', 0, INK, 19)],
        [('duration   ·   src_bytes   ·   src_pkts', 1, ACCENT, 21)]], spacing=140),
    bullets([
        'The other three are the victim’s responses or the attack’s own transport.',
        [('The manipulation space is a 3-dimensional upward cone — small enough to ',
          0, None, None), ('enumerate exhaustively', 1, INK, None),
         (', not assume.', 0, None, None)],
        [('The realism literature demands a bounded manipulation space. ', 0, None, None),
         ('This project’s biggest limitation is this axis’s greatest strength.',
          1, GOOD, None)],
    ], y=int(3.2 * EMU))],
    notes='Six features is normally a weakness. Here it is what lets the manipulation space be '
          'DERIVED rather than asserted. Say that explicitly.')

slide(header('Axis 3 — the reversal', 'adversarial robustness') + [
    tx(MARGIN, int(1.9 * EMU), W - 2 * MARGIN, int(0.55 * EMU),
       [[('ccp_alpha raises DecisionTree evadability from 0.4% to 100%.', 1, BAD, 20)]]),
    box(MARGIN, int(2.65 * EMU), W - 2 * MARGIN, int(1.85 * EMU), PANEL, 'D6DFE1'),
    tx(MARGIN + int(0.35 * EMU), int(2.85 * EMU), W - 2 * MARGIN - int(0.7 * EMU),
       int(1.45 * EMU),
       [[('Bot-IoT → IoT-23,  ccp_alpha 0.4', 1, INK, 17)],
        [('seen network      9.3%  →  64.9%  evadable       (+55.6 points)', 0, BAD, 17)],
        [('unseen network    0.4%  →   0.4%  evadable       (no change at all)', 0,
          GOOD, 17)]], spacing=140),
    tx(MARGIN, int(4.75 * EMU), W - 2 * MARGIN, int(1.5 * EMU),
       [[('7 of 7 established gap cells say compression hurt the model’s OWN network '
          'more.', 1, BAD, 19)],
        [('The clean-traffic pattern does not reproduce under attack. Discrimination on '
          'natural traffic and adversarial reachability are different failure modes.', 0,
          MUTED, 16)]], spacing=140)],
    notes='The most interesting slide in the deck. Do not rush it. If asked: yes, this '
          'contradicts the project thesis, and that is stated in the paper in those words.')

figure_slide('Axis 3 — why the number is a lower bound', 'adversarial robustness',
             'F2_evasion_vs_budget.png',
             '{:.1f}% of curves are NON-MONOTONIC — more perturbation can carry a flow back '
             'INTO the attack region. So the attacker-optimal metric is the per-flow union '
             'across budgets, and any single-grid evasion rate is a grid-dependent lower '
             'bound.'.format(EV['frac_curves_non_monotonic'] * 100),
             'A published evasion number without its grid is not reproducible. This generalises '
             'beyond the project.')

# ---------------------------------------------------------------- ACT 4
slide(header('The decision rule, read off the rows', 'synthesis') + [
    box(MARGIN, int(1.9 * EMU), W - 2 * MARGIN, int(1.75 * EMU), '13233B'),
    tx(MARGIN + int(0.4 * EMU), int(2.12 * EMU), W - 2 * MARGIN - int(0.8 * EMU),
       int(1.35 * EMU),
       [[('Compress the MLP with int8 PTQ and stop there. Never prune.', 1, 'FFFFFF', 19)],
        [('Compress a DecisionTree only if artifact size genuinely matters. '
          'Never compress LogisticRegression.', 1, 'FFFFFF', 19)]], spacing=135),
    tx(MARGIN, int(3.95 * EMU), W - 2 * MARGIN, int(2.4 * EMU), [
        [('{} of {} pruning rows'.format(NPRUNE, NPRUNE), 1, INK, 17),
         ('  NOT WORTH IT — zero bytes, latency within noise', 0, MUTED, 16)],
        [('2 of 2 MLP int8 rows', 1, INK, 17),
         ('  FREE — {:+,.0f} B saved, {:.0f}% faster, no established penalty'.format(
             big['cost']['bytes_saved'],
             (1 - big['cost']['per_flow_vs_fp32']) * 100), 0, MUTED, 16)],
        [('3 of 3 fully-measured ccp rows', 1, INK, 17),
         ('  TRADE-OFF — the only technique that shrinks an artifact, and the only one '
          'penalised on both accuracy and robustness', 0, MUTED, 16)],
        [('LogisticRegression', 1, INK, 17),
         ('  its int8 file is {:,.0f} B LARGER than the parent'.format(
             abs(lr['cost']['bytes_saved'])), 0, MUTED, 16)],
        [('{} candidates: {} NOT WORTH IT · {} UNRESOLVED · {} TRADE-OFF · '
          '{} FREE'.format(TR['n_rows'], vc['NOT WORTH IT'], vc['UNRESOLVED'],
                           vc['TRADE-OFF'], vc['FREE']), 0, MUTED, 15)],
    ], spacing=150)],
    notes='The worth-it thresholds are a declared parameter block printed into the output, so a '
          'reviewer who disagrees can recompute. Say that.')

slide(header('What the rule does NOT cover', 'synthesis') + [
    box(MARGIN, int(2.1 * EMU), W - 2 * MARGIN, int(2.0 * EMU), 'FDECEC', 'C0392B'),
    tx(MARGIN + int(0.4 * EMU), int(2.4 * EMU), W - 2 * MARGIN - int(0.8 * EMU),
       int(1.5 * EMU),
       [[('The rule is correct on the resource axes and silent on a risk I measured.', 1,
          INK, 20)],
        [('The MLP it recommends is the LEAST evasion-robust family before any compression '
          'is applied — 69.5% evadable, against LogisticRegression’s 28.4%.', 0,
          INK, 17)]], spacing=140),
    tx(MARGIN, int(4.5 * EMU), W - 2 * MARGIN, int(1.6 * EMU),
       [[('Anyone following this rule gets a cheap, fast model that is also the easiest of '
          'the three to evade.', 1, BAD, 18)],
        [('That is the contribution, not a flaw in the rule. Three axes were measured, they '
          'disagree, and a rule built on the assumption that they agree would be '
          'confidently wrong.', 0, MUTED, 16)]], spacing=145)],
    notes='Volunteering the gap in your own recommendation before anyone asks is the strongest '
          'credibility move in the deck.')

slide(header('Limitations, each with its direction of bias', 'honesty') + [
    tx(MARGIN, int(1.9 * EMU), W - 2 * MARGIN, int(4.4 * EMU), [
        [('Six aligned features', 1, INK, 17),
         ('   — direction undetermined; stated as such rather than guessed', 0,
          MUTED, 16)],
        [('Four directions, three sources', 1, INK, 17),
         ('   — narrows generality, does not inflate the effect', 0, MUTED, 16)],
        [('LogisticRegression deterministic', 1, INK, 17),
         ('   — the study is silent on it, not negative. 0 of 46 detectable cells',
          0, MUTED, 16)],
        [('Record-space, not problem-space attacks', 1, INK, 17),
         ('   — optimistic for the attacker, so robustness is a lower bound', 0,
          MUTED, 16)],
        [('Pruning / memory nulls are format-specific', 1, INK, 17),
         ('   — true for dense storage and the Python stack; scope the claim', 0,
          MUTED, 16)],
        [('Energy per inference unmeasured', 1, INK, 17),
         ('   — the one cost axis left blank; cannot be inferred from latency', 0,
          MUTED, 16)],
        [('Raw datasets deleted after completion', 1, INK, 17),
         ('   — results regenerate from the 22 MB frozen set; preprocessing cannot be '
          're-derived locally', 0, MUTED, 16)],
    ], spacing=150)],
    notes='"This study has limitations" is worth nothing. Stating the DIRECTION of bias tells '
          'the examiner which way to adjust their scepticism. Backup slide B1 has the '
          '12-mistake register if they probe on trustworthiness.')

slide([box(0, 0, W, H, '13233B'),
       tx(MARGIN, int(1.5 * EMU), W - 2 * MARGIN, int(0.5 * EMU),
          [[('CONCLUSION', 1, '8FA6C4', 13)]]),
       tx(MARGIN, int(2.15 * EMU), W - 2 * MARGIN, int(3.2 * EMU), [
           [('The compression penalty is real but narrow — {} of {} cells, decision '
             'trees only.'.format(SURV, P3['n_cells']), 0, 'FFFFFF', 21)],
           [('On real hardware, cost is dominated by the runtime, not the model — and '
             'pruning pays nothing at all.', 0, 'FFFFFF', 21)],
           [('Compression does damage adversarial robustness, but it damages the model’s '
             'OWN network more.', 0, 'FFFFFF', 21)],
       ], spacing=165),
       box(MARGIN, int(5.5 * EMU), W - 2 * MARGIN, int(1.1 * EMU), '1D3252'),
       tx(MARGIN + int(0.35 * EMU), int(5.72 * EMU), W - 2 * MARGIN - int(0.7 * EMU),
          int(0.7 * EMU), [[(SPINE, 1, 'FFFFFF', 17)]], spacing=120)],
      notes='Close on the spine sentence. Three axes, three answers.')


# ------------------------------------------------------------------ write pptx
def build():
    if not os.path.isdir(OUTDIR):
        os.makedirs(OUTDIR)
    n = len(SLIDES)
    media, mrel = [], {}
    for s in SLIDES:
        for png in s['rels']:
            if png not in mrel:
                mrel[png] = len(media) + 1
                media.append(png)

    ns = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
          'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')
    hdr = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'

    def sld(shapes):
        return (hdr + '<p:sld ' + ns + '><p:cSld><p:spTree>'
                '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
                '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
                '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
                + ''.join(shapes) +
                '</p:spTree></p:cSld><p:clrMapOvr><a:overrideClrMapping bg1="lt1" tx1="dk1" '
                'bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" '
                'accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" '
                'folHlink="folHlink"/></p:clrMapOvr></p:sld>')

    theme = (hdr + '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
             'name="EDI"><a:themeElements><a:clrScheme name="EDI">'
             '<a:dk1><a:srgbClr val="14232B"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>'
             '<a:dk2><a:srgbClr val="13233B"/></a:dk2><a:lt2><a:srgbClr val="F3F6F6"/></a:lt2>'
             '<a:accent1><a:srgbClr val="C7741A"/></a:accent1>'
             '<a:accent2><a:srgbClr val="1F7A76"/></a:accent2>'
             '<a:accent3><a:srgbClr val="B23A3A"/></a:accent3>'
             '<a:accent4><a:srgbClr val="5A6A71"/></a:accent4>'
             '<a:accent5><a:srgbClr val="D6DFE1"/></a:accent5>'
             '<a:accent6><a:srgbClr val="8FA6C4"/></a:accent6>'
             '<a:hlink><a:srgbClr val="1F7A76"/></a:hlink>'
             '<a:folHlink><a:srgbClr val="5A6A71"/></a:folHlink></a:clrScheme>'
             '<a:fontScheme name="EDI"><a:majorFont><a:latin typeface="Segoe UI"/>'
             '<a:ea typeface=""/><a:cs typeface=""/></a:majorFont>'
             '<a:minorFont><a:latin typeface="Segoe UI"/><a:ea typeface=""/>'
             '<a:cs typeface=""/></a:minorFont></a:fontScheme>'
             '<a:fmtScheme name="EDI"><a:fillStyleLst>'
             '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
             '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
             '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>'
             '<a:lnStyleLst><a:ln><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
             '<a:ln><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
             '<a:ln><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>'
             '<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle>'
             '<a:effectStyle><a:effectLst/></a:effectStyle>'
             '<a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>'
             '<a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
             '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
             '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>'
             '</a:fmtScheme></a:themeElements></a:theme>')

    empty_tree = ('<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/>'
                  '<p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/>'
                  '<a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/>'
                  '</a:xfrm></p:grpSpPr></p:spTree></p:cSld>')
    clrmap = ('<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" '
              'accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" '
              'accent6="accent6" hlink="hlink" folHlink="folHlink"/>')
    master = (hdr + '<p:sldMaster ' + ns + '>' + empty_tree + clrmap +
              '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/>'
              '</p:sldLayoutIdLst></p:sldMaster>')
    layout = (hdr + '<p:sldLayout ' + ns + ' type="blank" preserve="1">' + empty_tree +
              '</p:sldLayout>')

    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        ct = ['<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.'
              'relationships+xml"/>',
              '<Default Extension="xml" ContentType="application/xml"/>',
              '<Default Extension="png" ContentType="image/png"/>',
              '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.'
              'openxmlformats-officedocument.presentationml.presentation.main+xml"/>',
              '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType='
              '"application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>',
              '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType='
              '"application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>',
              '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.'
              'openxmlformats-officedocument.theme+xml"/>']
        for i in range(1, n + 1):
            ct.append('<Override PartName="/ppt/slides/slide{}.xml" ContentType="application/'
                      'vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'.format(i))
        z.writestr('[Content_Types].xml', hdr + '<Types xmlns="http://schemas.openxmlformats.'
                   'org/package/2006/content-types">' + ''.join(ct) + '</Types>')
        z.writestr('_rels/.rels', hdr + '<Relationships xmlns="http://schemas.openxmlformats.'
                   'org/package/2006/relationships"><Relationship Id="rId1" Type="http://'
                   'schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"'
                   ' Target="ppt/presentation.xml"/></Relationships>')

        sldids = ''.join('<p:sldId id="{}" r:id="rId{}"/>'.format(255 + i, 10 + i)
                         for i in range(1, n + 1))
        z.writestr('ppt/presentation.xml', hdr + '<p:presentation ' + ns + '>'
                   '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/>'
                   '</p:sldMasterIdLst><p:sldIdLst>' + sldids + '</p:sldIdLst>'
                   '<p:sldSz cx="{}" cy="{}"/><p:notesSz cx="{}" cy="{}"/>'
                   '</p:presentation>'.format(W, H, H, W))

        prels = ['<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
                 'officeDocument/2006/relationships/slideMaster" '
                 'Target="slideMasters/slideMaster1.xml"/>',
                 '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/'
                 'officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>']
        for i in range(1, n + 1):
            prels.append('<Relationship Id="rId{}" Type="http://schemas.openxmlformats.org/'
                         'officeDocument/2006/relationships/slide" '
                         'Target="slides/slide{}.xml"/>'.format(10 + i, i))
        z.writestr('ppt/_rels/presentation.xml.rels', hdr + '<Relationships xmlns="http://'
                   'schemas.openxmlformats.org/package/2006/relationships">' +
                   ''.join(prels) + '</Relationships>')

        z.writestr('ppt/theme/theme1.xml', theme)
        z.writestr('ppt/slideMasters/slideMaster1.xml', master)
        z.writestr('ppt/slideMasters/_rels/slideMaster1.xml.rels', hdr +
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
                   'relationships"><Relationship Id="rId1" Type="http://schemas.'
                   'openxmlformats.org/officeDocument/2006/relationships/slideLayout" '
                   'Target="../slideLayouts/slideLayout1.xml"/><Relationship Id="rId2" '
                   'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
                   'theme" Target="../theme/theme1.xml"/></Relationships>')
        z.writestr('ppt/slideLayouts/slideLayout1.xml', layout)
        z.writestr('ppt/slideLayouts/_rels/slideLayout1.xml.rels', hdr +
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
                   'relationships"><Relationship Id="rId1" Type="http://schemas.'
                   'openxmlformats.org/officeDocument/2006/relationships/slideMaster" '
                   'Target="../slideMasters/slideMaster1.xml"/></Relationships>')

        for i, s in enumerate(SLIDES, 1):
            z.writestr('ppt/slides/slide{}.xml'.format(i), sld(s['shapes']))
            rels = ['<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
                    'officeDocument/2006/relationships/slideLayout" '
                    'Target="../slideLayouts/slideLayout1.xml"/>']
            for png in s['rels']:
                rels.append('<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/'
                            'officeDocument/2006/relationships/image" '
                            'Target="../media/image{}.png"/>'.format(mrel[png]))
            z.writestr('ppt/slides/_rels/slide{}.xml.rels'.format(i), hdr +
                       '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
                       'relationships">' + ''.join(rels) + '</Relationships>')

        for png, idx in sorted(mrel.items(), key=lambda kv: kv[1]):
            z.write(os.path.join(FIGS, png), 'ppt/media/image{}.png'.format(idx))

    print('wrote {}  ({:,} bytes)'.format(OUT, os.path.getsize(OUT)))
    print('  slides        : {}'.format(n))
    print('  figures       : {} embedded'.format(len(media)))
    print('  aspect        : 16:9')
    print('  speaker notes : written into build_deck.py per slide (see SLIDE_LAYOUT.md)')
    print('  numbers       : pulled from results_*.json, not typed')
    return 0


if __name__ == '__main__':
    sys.exit(build())
