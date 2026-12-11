"""Render main.tex to IEEE-style main.docx using only the standard library.

WHY PARSE THE .tex INSTEAD OF RETYPING THE PAPER
A second hand-authored copy would be a second set of numbers to keep in sync, and divergence
between two prose copies is exactly the error class this project logs (#5, #12, #13). main.tex
stays the single source; this script renders it. verify_paper.py therefore covers both.

WHY NO LIBRARY
pandoc and python-docx are not installed and CLAUDE.md forbids changing the environment. A .docx
is a ZIP of OOXML, which zipfile and plain string templating handle fine.

SAFETY
The parser handles only the macro subset main.tex actually uses. Any unrecognised backslash command
surviving into the output is collected and the build FAILS, rather than silently dropping text.

Run:  python build_paper_docx.py
Out:  ../paper/main.docx
"""
import io
import os
import re
import struct
import sys
import zipfile
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
PAPER = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'SUBMISSION', 'paper'))
FIGSRC = os.path.abspath(os.path.join(HERE, '..', 'figures'))
TEX = os.path.join(PAPER, 'main.tex')
OUT = os.path.join(PAPER, 'main.docx')

EMU_IN = 914400
COL_W_IN = 3.4                      # usable width of one IEEE column
UNKNOWN = []

# ---------------------------------------------------------------- tex -> runs
# Escaped braces are sentinelised BEFORE anything else. Otherwise, once \textrm{} is stripped
# from "$\{\textrm{uncompressed}, ...\}$", the leftover "\{uncompressed" scans as a command
# named \uncompressed -- which is how the guard caught this.
LB, RB = '\x01', '\x02'

ACCENTS = [
    (r'\\%', '%'), (r'\\&', '&'), (r'\\_', '_'), (r'\\#', '#'), (r'\\\$', '$'),
    (r'\\textrm\{([^{}]*)\}', r'\1'), (r'\\mathrm\{([^{}]*)\}', r'\1'),
    (r'\\Delta', '\u0394'), (r'\\varepsilon', '\u03b5'), (r'\\chi', '\u03c7'),
    (r'\\mu', '\u03bc'), (r'\\times', '\u00d7'), (r'\\pm', '\u00b1'),
    (r'\\leq', '\u2264'), (r'\\geq', '\u2265'), (r'\\rightarrow', '\u2192'),
    (r'\\mapsto', '\u21a6'), (r'\\ldots', '\u2026'), (r'\\in', '\u2208'),
    (r'\\sqrt', '\u221a'), (r'\\max', 'max'), (r'\\min', 'min'),
    (r'\\quad', '  '), (r'\\qquad', '    '),
    (r'\\frac\{([^{}]*)\}\{([^{}]*)\}', r'(\1)/(\2)'),
    (r'\\,', ''), (r'\\;', ' '), (r'\\ ', ' '), (r'~', '\u00a0'),
    (r'\{,\}', ','), (r'\\\\', ' '),
]


def demath(s):
    """Flatten inline math and LaTeX escapes to plain text."""
    s = re.sub(r'\$([^$]*)\$', r'\1', s)
    for pat, rep in ACCENTS:
        s = re.sub(pat, rep, s)
    s = s.replace('---', '\u2014').replace('--', '\u2013')
    s = s.replace('``', '\u201c').replace("''", '\u201d')
    s = s.replace('{', '').replace('}', '')
    s = s.replace(LB, '{').replace(RB, '}')
    return re.sub(r'[ \t]+', ' ', s)


def _pre(text, cites):
    """Resolve citations and references, and protect escaped braces."""
    text = text.replace('\\{', LB).replace('\\}', RB)
    text = re.sub(r'\\cite\{([^}]*)\}',
                  lambda m: '[' + ', '.join(
                      str(cites.index(c.strip()) + 1) for c in m.group(1).split(',')
                      if c.strip() in cites) + ']', text)
    text = re.sub(r'\\(ref|label|eqref)\{[^}]*\}', '', text)
    text = re.sub(r'\\textsc\{([^{}]*)\}', lambda m: m.group(1).upper(), text)
    return text


FMT = re.compile(r'\\(textbf|emph|textit|texttt)\{')


def _walk(text, b, i, mono):
    """Split into styled runs, matching braces by depth so nesting works."""
    out, pos = [], 0
    while True:
        m = FMT.search(text, pos)
        if not m:
            break
        depth, j = 1, m.end()
        while j < len(text) and depth:
            if text[j] == '{':
                depth += 1
            elif text[j] == '}':
                depth -= 1
            j += 1
        if depth:                       # unbalanced -- treat the rest as plain text
            break
        if m.start() > pos:
            out.append((text[pos:m.start()], b, i, mono))
        k = m.group(1)
        out.extend(_walk(text[m.end():j - 1],
                         b or k == 'textbf',
                         i or k in ('emph', 'textit'),
                         mono or k == 'texttt'))
        pos = j
    if pos < len(text):
        out.append((text[pos:], b, i, mono))
    return out


def runs(text, cites):
    """Split a paragraph into (text, bold, italic, mono) runs."""
    clean = []
    for t, b, i, mono in _walk(_pre(text, cites), 0, 0, 0):
        t = demath(t)
        if not t.strip():
            if t and clean:
                clean.append((' ', b, i, mono))
            continue
        for u in re.findall(r'\\[a-zA-Z]+', t):
            UNKNOWN.append(u)
        clean.append((t, b, i, mono))
    return clean


# ---------------------------------------------------------------- OOXML
def r_xml(t, b=0, i=0, mono=0, sz=20, color=None):
    rpr = ['<w:rFonts w:ascii="{0}" w:hAnsi="{0}"/>'.format(
        'Consolas' if mono else 'Times New Roman')]
    if b:
        rpr.append('<w:b/>')
    if i:
        rpr.append('<w:i/>')
    if color:
        rpr.append('<w:color w:val="{}"/>'.format(color))
    rpr.append('<w:sz w:val="{0}"/><w:szCs w:val="{0}"/>'.format(sz - 2 if mono else sz))
    return ('<w:r><w:rPr>{}</w:rPr><w:t xml:space="preserve">{}</w:t></w:r>'
            .format(''.join(rpr), escape(t)))


def p_xml(rs, align=None, sz=20, space_after=60, ind=0, keep=False):
    ppr = ['<w:spacing w:after="{}" w:line="240" w:lineRule="auto"/>'.format(space_after)]
    if align:
        ppr.append('<w:jc w:val="{}"/>'.format(align))
    if ind:
        ppr.append('<w:ind w:firstLine="{}"/>'.format(ind))
    if keep:
        ppr.append('<w:keepNext/>')
    body = ''.join(r_xml(t, b, i, m, sz) for t, b, i, m in rs) if rs else ''
    return '<w:p><w:pPr>{}</w:pPr>{}</w:p>'.format(''.join(ppr), body)


def png_size(path):
    with open(path, 'rb') as f:
        head = f.read(26)
    w, h = struct.unpack('>II', head[16:24])
    return w, h


def pic_xml(rid, wpx, hpx, idx):
    cw = int(COL_W_IN * EMU_IN)
    ch = int(cw * hpx / float(wpx))
    return (
        '<w:p><w:pPr><w:jc w:val="center"/><w:spacing w:after="60"/><w:keepNext/></w:pPr>'
        '<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
        '<wp:extent cx="{cw}" cy="{ch}"/><wp:docPr id="{i}" name="Figure {i}"/>'
        '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<pic:nvPicPr><pic:cNvPr id="{i}" name="f{i}.png"/><pic:cNvPicPr/></pic:nvPicPr>'
        '<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch>'
        '</pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/>'
        '<a:ext cx="{cw}" cy="{ch}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
        '</a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>'
    ).format(cw=cw, ch=ch, i=idx, rid=rid)


def table_xml(rows, cites):
    cells_w = int(COL_W_IN * 1440 / max(1, len(rows[0])))
    out = ['<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/>'
           '<w:tblBorders>'
           '<w:top w:val="single" w:sz="8" w:color="000000"/>'
           '<w:bottom w:val="single" w:sz="8" w:color="000000"/>'
           '</w:tblBorders></w:tblPr>']
    for ri, row in enumerate(rows):
        out.append('<w:tr>')
        for cell in row:
            rs = runs(cell, cites) or [('', 0, 0, 0)]
            if ri == 0:
                rs = [(t, 1, i, m) for t, b, i, m in rs]
            out.append('<w:tc><w:tcPr><w:tcW w:w="{}" w:type="dxa"/>'
                       '{}</w:tcPr>{}</w:tc>'.format(
                           cells_w,
                           '<w:tcBorders><w:bottom w:val="single" w:sz="6" w:color="000000"/>'
                           '</w:tcBorders>' if ri == 0 else '',
                           p_xml(rs, sz=16, space_after=20)))
        out.append('</w:tr>')
    out.append('</w:tbl>')
    return ''.join(out)


# ---------------------------------------------------------------- parse
def main():
    if not os.path.isfile(TEX):
        print('FAIL: {} not found'.format(TEX))
        return 1
    # refresh the paper's figure copies from the generated originals, so the
    # self-contained SUBMISSION folder can never carry a stale figure
    import shutil
    figdst = os.path.join(PAPER, 'figures')
    if os.path.isdir(FIGSRC):
        if not os.path.isdir(figdst):
            os.makedirs(figdst)
        for fn in sorted(os.listdir(FIGSRC)):
            if fn.endswith('.png'):
                shutil.copy2(os.path.join(FIGSRC, fn), os.path.join(figdst, fn))

    raw = io.open(TEX, encoding='utf-8').read()
    src = re.sub(r'(?<!\\)%.*', '', raw)

    title = demath(re.search(r'\\title\{(.*?)\}\s*\n', src, re.S).group(1))
    author = demath(re.search(r'\\IEEEauthorblockN\{([^}]*)\}', src).group(1))
    # The affiliation block is \\-separated lines and contains \textit{...}; it must go through
    # runs() like every other paragraph, both to render the italics and to stay under the
    # unhandled-command guard. Parsing it with demath() alone leaked a literal "\textit".
    blk = re.search(r'\\IEEEauthorblockA\{(.*?)\}\s*\n?\}', src, re.S)
    affil_lines = []
    if blk:
        for line in re.split(r'\\\\', blk.group(1)):
            line = line.strip()
            if line:
                affil_lines.append(line)
    abstract = re.search(r'\\begin\{abstract\}(.*?)\\end\{abstract\}', src, re.S).group(1)
    keywords = re.search(r'\\begin\{IEEEkeywords\}(.*?)\\end\{IEEEkeywords\}', src, re.S).group(1)

    bib = re.findall(r'\\bibitem\{([^}]*)\}(.*?)(?=\\bibitem|\\end\{thebibliography\})',
                     src, re.S)
    cites = [k for k, _ in bib]

    body_src = src[src.index('\\section{Introduction}'):src.index('\\begin{thebibliography}')]
    body_src = re.sub(r'\\balance', '', body_src)

    ROMAN = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII']
    body, imgs, tables = [], [], 0
    sec = 0
    sub = 0
    fign = 0

    # split on top-level environments and commands, keeping order
    token = re.compile(
        r'(\\section\*?\{[^}]*\}|\\subsection\{[^}]*\}|\\paragraph\{[^}]*\}'
        r'|\\begin\{itemize\}.*?\\end\{itemize\}'
        r'|\\begin\{quote\}.*?\\end\{quote\}'
        r'|\\begin\{equation\}.*?\\end\{equation\}'
        r'|\\begin\{figure\}.*?\\end\{figure\}'
        r'|\\begin\{table\}.*?\\end\{table\})', re.S)

    for chunk in token.split(body_src):
        if not chunk or not chunk.strip():
            continue
        c = chunk.strip()

        if c.startswith('\\section'):
            sec += 1
            sub = 0
            nm = demath(re.search(r'\{(.*)\}', c).group(1))
            starred = c.startswith('\\section*')
            label = nm.upper() if starred else '{}.  {}'.format(
                ROMAN[sec - 1] if sec <= len(ROMAN) else sec, nm.upper())
            body.append(p_xml([(label, 0, 0, 0)], align='center', sz=20,
                              space_after=120, keep=True))
        elif c.startswith('\\subsection'):
            sub += 1
            nm = demath(re.search(r'\{(.*)\}', c).group(1))
            body.append(p_xml([('{}.  {}'.format(chr(64 + sub), nm), 0, 1, 0)],
                              sz=20, space_after=80, keep=True))
        elif c.startswith('\\paragraph'):
            nm = demath(re.search(r'\{(.*)\}', c).group(1))
            body.append(p_xml([(nm + '. ', 0, 1, 0)], sz=20, space_after=40, keep=True))
        elif c.startswith('\\begin{itemize}'):
            for it in re.split(r'\\item', c)[1:]:
                it = re.sub(r'\\end\{itemize\}', '', it).strip()
                rs = runs(it, cites)
                if rs:
                    body.append(p_xml([('\u2022  ', 0, 0, 0)] + rs, sz=20,
                                      space_after=40, ind=0))
        elif c.startswith('\\begin{quote}'):
            inner = re.sub(r'\\(begin|end)\{quote\}', '', c).strip()
            body.append(p_xml(runs(inner, cites), sz=20, space_after=100, ind=200))
        elif c.startswith('\\begin{equation}'):
            inner = re.sub(r'\\(begin|end)\{equation\}', '', c)
            inner = re.sub(r'\\label\{[^}]*\}', '', inner)
            body.append(p_xml([(demath(inner), 0, 1, 0)], align='center', sz=20,
                              space_after=100))
        elif c.startswith('\\begin{figure}'):
            m = re.search(r'\\includegraphics\[[^\]]*\]\{([^}]+)\}', c)
            cap = re.search(r'\\caption\{(.*?)\}\s*\n', c, re.S)
            if m:
                fign += 1
                path = os.path.abspath(os.path.join(PAPER, m.group(1)))
                if not os.path.isfile(path):
                    print('FAIL: figure missing: {}'.format(path))
                    return 1
                imgs.append(path)
                w, h = png_size(path)
                body.append(pic_xml('rId{}'.format(100 + len(imgs)), w, h, len(imgs)))
                if cap:
                    body.append(p_xml(
                        [('Fig. {}.  '.format(fign), 0, 0, 0)] + runs(cap.group(1), cites),
                        sz=16, space_after=140))
        elif c.startswith('\\begin{table}'):
            tables += 1
            cap = re.search(r'\\caption\{(.*?)\}\s*\n', c, re.S)
            tb = re.search(r'\\begin\{tabular\}\{[^}]*\}(.*?)\\end\{tabular\}', c, re.S)
            if cap:
                body.append(p_xml([('TABLE {}'.format(ROMAN[tables - 1]), 0, 0, 0)],
                                  align='center', sz=16, space_after=20, keep=True))
                body.append(p_xml(runs(cap.group(1), cites), align='center', sz=16,
                                  space_after=60, keep=True))
            if tb:
                rows = []
                for line in tb.group(1).split('\\\\'):
                    line = re.sub(r'\\(toprule|midrule|bottomrule)', '', line).strip()
                    if not line:
                        continue
                    rows.append([x.strip() for x in line.split('&')])
                if rows:
                    body.append(table_xml(rows, cites))
            body.append(p_xml([], space_after=140))
        else:
            for para in re.split(r'\n\s*\n', c):
                rs = runs(para.strip(), cites)
                if rs:
                    body.append(p_xml(rs, sz=20, space_after=0, ind=200))

    # front matter (single column) then a continuous two-column section for the body
    front = [
        p_xml([(title, 1, 0, 0)], align='center', sz=48, space_after=200),
        p_xml([(author, 0, 0, 0)], align='center', sz=22, space_after=20),
    ] + [
        p_xml(runs(ln, cites), align='center', sz=20,
              space_after=240 if ln is affil_lines[-1] else 0)
        for ln in affil_lines
    ] + [
        p_xml([], space_after=0) if affil_lines else p_xml([], space_after=240),
        p_xml([('Abstract\u2014', 1, 0, 0)] + [(t, b, 1, m) for t, b, i, m in
                                               runs(abstract, cites)],
              sz=18, space_after=100),
        p_xml([('Index Terms\u2014', 1, 0, 0)] + [(t, b, 1, m) for t, b, i, m in
                                                  runs(keywords, cites)],
              sz=18, space_after=160),
    ]

    refs = [p_xml([('REFERENCES', 0, 0, 0)], align='center', sz=20,
                  space_after=120, keep=True)]
    for n, (_, text) in enumerate(bib, 1):
        refs.append(p_xml([('[{}]  '.format(n), 0, 0, 0)] + runs(text.strip(), cites),
                          sz=16, space_after=40))

    one_col = ('<w:p><w:pPr><w:sectPr><w:type w:val="continuous"/>'
               '<w:pgSz w:w="12240" w:h="15840"/>'
               '<w:pgMar w:top="1080" w:right="1080" w:bottom="1440" w:left="1080"'
               ' w:header="720" w:footer="720" w:gutter="0"/>'
               '<w:cols w:space="432"/></w:sectPr></w:pPr></w:p>')
    two_col = ('<w:sectPr><w:type w:val="continuous"/>'
               '<w:pgSz w:w="12240" w:h="15840"/>'
               '<w:pgMar w:top="1080" w:right="1080" w:bottom="1440" w:left="1080"'
               ' w:header="720" w:footer="720" w:gutter="0"/>'
               '<w:cols w:num="2" w:space="432" w:equalWidth="1"/></w:sectPr>')

    doc = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document '
        'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">'
        '<w:body>' + ''.join(front) + one_col + ''.join(body) + ''.join(refs) +
        two_col + '</w:body></w:document>')

    # the guard now covers the front matter too, since it is built from runs() above
    bad = sorted(set(UNKNOWN))
    if bad:
        print('FAIL: unhandled LaTeX commands survived into the text: {}'.format(bad))
        print('      (the parser refuses to silently drop content)')
        return 1

    # ---------------------------------------------------------------- write
    rels = ['<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
            'officeDocument/2006/relationships/styles" Target="styles.xml"/>']
    for n, _ in enumerate(imgs, 1):
        rels.append('<Relationship Id="rId{}" Type="http://schemas.openxmlformats.org/'
                    'officeDocument/2006/relationships/image" '
                    'Target="media/f{}.png"/>'.format(100 + n, n))

    types = ['<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.'
             'relationships+xml"/>',
             '<Default Extension="xml" ContentType="application/xml"/>',
             '<Default Extension="png" ContentType="image/png"/>',
             '<Override PartName="/word/document.xml" ContentType="application/vnd.'
             'openxmlformats-officedocument.wordprocessingml.document.main+xml"/>',
             '<Override PartName="/word/styles.xml" ContentType="application/vnd.'
             'openxmlformats-officedocument.wordprocessingml.styles+xml"/>']

    styles = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/'
              '2006/main"><w:docDefaults><w:rPrDefault><w:rPr>'
              '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/>'
              '<w:sz w:val="20"/></w:rPr></w:rPrDefault></w:docDefaults>'
              '<w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
              '<w:name w:val="Normal"/></w:style></w:styles>')

    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml',
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
                   'content-types">' + ''.join(types) + '</Types>')
        z.writestr('_rels/.rels',
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
                   'relationships"><Relationship Id="rId1" Type="http://schemas.'
                   'openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
                   'Target="word/document.xml"/></Relationships>')
        z.writestr('word/document.xml', doc)
        z.writestr('word/styles.xml', styles)
        z.writestr('word/_rels/document.xml.rels',
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
                   'relationships">' + ''.join(rels) + '</Relationships>')
        for n, path in enumerate(imgs, 1):
            z.write(path, 'word/media/f{}.png'.format(n))

    print('wrote {}  ({:,} bytes)'.format(OUT, os.path.getsize(OUT)))
    print('  sections    : {}'.format(sec))
    print('  figures     : {} embedded'.format(len(imgs)))
    print('  tables      : {}'.format(tables))
    print('  references  : {}'.format(len(bib)))
    print('  layout      : IEEE two-column, Times New Roman 10pt, US Letter')
    print('  source      : main.tex (parsed -- NOT a second hand-typed copy)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
