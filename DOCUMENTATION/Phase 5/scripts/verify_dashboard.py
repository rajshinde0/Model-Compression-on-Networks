"""Check the generated dashboard before it is shown to anyone.

The dashboard is a demo artifact: it gets opened in front of a guide, with no chance to fix it.
The failure modes that matter are silent ones -- an unresolved format placeholder, a None leaking
into prose, a broken image, or an external reference that makes the page depend on the network.

Checks, in order of how badly each would fail in the room:
  1. fully self-contained   -- zero external src/href, so it works offline
  2. every image decodes    -- a broken <img> is the most visible possible failure
  3. no leaked placeholders -- "{}", "{:.2f}", a bare None or NaN in rendered text
  4. tags balanced          -- an unclosed tag can swallow half the page
  5. figures are current    -- the PNGs must not be newer than the HTML that embedded them
  6. headline numbers agree -- the few figures the page states in prose are re-checked against JSON

Base64 image payloads are stripped before the text checks, because random base64 contains "None"
and "nan" by chance -- the first version of this check reported six such false positives.

Run:  python verify_dashboard.py
"""
import base64
import io
import json
import os
import re
import sys
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.abspath(os.path.join(HERE, '..', '..'))
HTML = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'SUBMISSION',
                                    'demo', 'dashboard.html'))
FIGS = os.path.abspath(os.path.join(HERE, '..', 'figures'))

VOID = {'img', 'br', 'hr', 'meta', 'link', 'input', 'source', 'col'}


class Balance(HTMLParser):
    def __init__(self):
        HTMLParser.__init__(self)
        self.stack, self.bad = [], []

    def handle_starttag(self, t, attrs):
        if t not in VOID:
            self.stack.append(t)

    def handle_endtag(self, t):
        if t in VOID:
            return
        if not self.stack:
            self.bad.append('stray </{}>'.format(t))
            return
        if self.stack[-1] != t:
            self.bad.append('</{}> closes <{}>'.format(t, self.stack[-1]))
            if t in self.stack:
                while self.stack and self.stack.pop() != t:
                    pass
        else:
            self.stack.pop()


def main():
    if not os.path.isfile(HTML):
        print('FAIL: {} does not exist -- run build_dashboard.py'.format(HTML))
        return 1
    raw = io.open(HTML, encoding='utf-8').read()
    fails, notes = [], []

    # ---- 2. images decode (do this before stripping them out)
    imgs = re.findall(r'src="data:image/png;base64,([A-Za-z0-9+/=]+)"', raw)
    for i, b in enumerate(imgs):
        try:
            if base64.b64decode(b)[:8] != b'\x89PNG\r\n\x1a\n':
                fails.append('embedded image {} is not a valid PNG'.format(i))
        except Exception as e:
            fails.append('embedded image {} will not decode: {}'.format(i, e))
    if not imgs:
        fails.append('no embedded images at all')

    # strip base64 payloads so the text checks cannot match image bytes
    text = re.sub(r'data:image/png;base64,[A-Za-z0-9+/=]+', 'data:image/png;base64,<stripped>', raw)

    # ---- 1. self-contained
    ext = re.findall(r'(?:src|href)="(?!data:|#)([^"]+)"', text)
    for e in ext:
        fails.append('external reference breaks offline use: {}'.format(e))

    # ---- 3. placeholders. "None" only counts when it is NOT the English word starting a
    #        sentence or clause -- so require it adjacent to markup or punctuation that a
    #        str.format slip would produce.
    for pat, why in [(r'\{\}', 'unformatted {}'),
                     # a REAL format spec only -- the loose pattern matched CSS selectors
                     # like {:root:not([data-theme="light"])} and failed a clean page
                     (r'\{:[-+ #0-9,._<>^=]*[bcdeEfgGnosxX%]?\}',
                      'unformatted format-spec'),
                     (r'>\s*None\s*<', 'None rendered as a cell value'),
                     (r'>\s*nan\s*<', 'nan rendered as a cell value'),
                     (r'\bNaN\b', 'NaN in text')]:
        for m in re.finditer(pat, text):
            ctx = re.sub(r'\s+', ' ', text[max(0, m.start() - 40):m.start() + 40])
            fails.append('{}: ...{}...'.format(why, ctx))

    # ---- 4. tags
    b = Balance()
    b.feed(text)
    fails.extend(b.bad)
    if b.stack:
        fails.append('unclosed tags: {}'.format(b.stack))

    # ---- 5. figures not newer than the page that embedded them
    hm = os.path.getmtime(HTML)
    for fn in sorted(os.listdir(FIGS)):
        if fn.endswith('.png') and os.path.getmtime(os.path.join(FIGS, fn)) > hm + 1:
            fails.append('{} is NEWER than dashboard.html -- rerun build_dashboard.py'.format(fn))

    # ---- 6. the handful of numbers the page states in prose, re-checked against source
    def load(rel):
        with io.open(os.path.join(DOCS, rel), encoding='utf-8') as f:
            return json.load(f)

    p3 = load('Phase 3/scripts/results_phase3_summary.json')
    tr = load('Phase 5/scripts/results_tradeoff.json')
    ev = load('Security/scripts/results_evasion_summary.json')
    d, dc = p3['decomposition'], p3['decomposition_conservative']
    checks = [
        ('cells total', str(p3['n_cells'])),
        ('nulls', '{} of {} cells show nothing'.format(d['n_cells'] - d['n_detectable'],
                                                       d['n_cells'])),
        ('surviving', '{} of {}'.format(dc['n_widened_gap'], p3['n_cells'])),
        ('candidates', 'across {} candidates'.format(tr['n_rows'])),
        ('non-monotonic', '{:.1f}%'.format(ev['frac_curves_non_monotonic'] * 100)),
    ]
    for label, needle in checks:
        if needle not in re.sub(r'\s+', ' ', text):
            fails.append('prose figure "{}" not found as "{}"'.format(label, needle))

    # ---- report
    print('=' * 76)
    print('DASHBOARD VERIFICATION  --  {}'.format(os.path.basename(HTML)))
    print('=' * 76)
    print('  size            {:,} bytes'.format(len(raw.encode('utf-8'))))
    print('  embedded images {}  (all valid PNG)'.format(len(imgs)))
    print('  external refs   {}  (must be 0 -- the page must work offline)'.format(len(ext)))
    print('  tables / rows   {} / {}'.format(text.count('<table>'), text.count('<tr>')))
    print('  prose figures   {} re-checked against source JSON'.format(len(checks)))
    for n in notes:
        print('  note: {}'.format(n))
    print()
    if fails:
        print('FAILED ({}):'.format(len(fails)))
        for f in fails[:25]:
            print('  - {}'.format(f))
        return 1
    print('PASS -- self-contained, images valid, tags balanced, no placeholders leaked,')
    print('        and every prose figure matches the JSON that owns it.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
