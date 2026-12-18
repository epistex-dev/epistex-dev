#!/usr/bin/env python3
"""Shared helpers for the Epistex profile generator: font subsetting, SVG text layout, <picture> markup.

Needs fontTools + brotli, and @fontsource/{overpass,newsreader,hanken-grotesk,ibm-plex-sans,ibm-plex-mono}
unpacked under $FONTSOURCE (its node_modules/@fontsource).
"""
import base64, collections, hashlib, html, io, math, os, random, re, zlib
from fontTools.ttLib import TTFont
from fontTools import subset as ftsubset
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(os.path.dirname(HERE))
FONTSOURCE = os.environ['FONTSOURCE']

FONT_FILES = {}
for fam, prefix, keys in [
    ('overpass', 'ov', ['400', '600', '700', '800']),
    ('newsreader', 'nr', ['400', '400i', '500', '600', '700i']),
    ('hanken-grotesk', 'hk', ['500', '600']),
    ('ibm-plex-sans', 'px', ['400', '500', '600']),
    ('ibm-plex-mono', 'pm', ['400', '500']),
]:
    for k in keys:
        style = 'italic' if k.endswith('i') else 'normal'
        FONT_FILES[prefix + k] = f'{fam}/files/{fam}-latin-{k.rstrip("i")}-{style}.woff2'

# ---------------------------------------------------------------- content
ABOUT = ("I'm a software engineer working with AI agents. Most days I build the small tools around them "
         "(tests, reviews, helpers) so their work is easier to check.")
FOCUS = [
    ('Agents you can trust:', ' verification before delegation.'),
    ('Tool use beyond the API:', ' a Wayland desktop and a live browser as agent tools.'),
    ('Orchestration:', ' parent agents that hear every child.'),
    ('Evals:', ' judged A/B rounds, not vibes.'),
]
PRINCIPLES = ['Evidence over confidence.', 'Blocking means a reachable trigger.', 'Process over rule lists.',
              'AI knowledge and software engineering: two equal halves.']
# (key, [(text, 0 = the tool, 1 = its detail)]).
SETUP = [
    ('System', [('CachyOS', 0), (' \u00b7 Linux', 1)]),
    ('Desktop', [('niri', 0), (' \u00b7 Wayland', 1)]),
    ('Shell', [('fish', 0)]),
    ('Terminal', [('Ghostty', 0)]),
    ('Browser', [('Brave', 0)]),
    ('Hardware', [('Core i7-14700', 0), (' \u00b7 20 cores \u00b7 28 threads', 1)]),
    ('ADE', [('Paseo', 0), (' \u00b7 control plane', 1)]),
    ('Agent', [('Pi', 0), (' \u00b7 harness', 1)]),
]
SETUP_ALT = 'Setup. ' + ' '.join(f'{k}: {"".join(t for t, _ in v).replace(" \u00b7 ", ", ")}.' for k, v in SETUP)
# Family names as embedded in the woff2 files (name table), for the colophon.
SERIF, MONO = 'Newsreader', 'IBM Plex Mono'
COLOPHON = ('Set in ', SERIF, ' & ', MONO, ' \u00b7 built by agents, reviewed across models.')
SAY_HI = 'Say hi'
TAGLINE_ALT = 'Epistex. Epistex: from episteme (knowledge) to execution.'
EMAIL_HREF = 'mailto:epistex.dev@gmail.com'

# ---------------------------------------------------------------- fonts
_metrics = {}


def metrics(key):
    if key not in _metrics:
        f = TTFont(os.path.join(FONTSOURCE, FONT_FILES[key]))
        _metrics[key] = (f.getBestCmap(), f['hmtx'].metrics, f['head'].unitsPerEm)
    return _metrics[key]


def width(text, key, size, ls=0):
    cmap, hm, upm = metrics(key)
    w = sum(hm[cmap[ord(c)]][0] if ord(c) in cmap else upm * 0.5 for c in text)
    return w * size / upm + ls * len(text)


def outline(key, text, size, ls=0, glyph_names=None):
    """Outlined text: ([(path d, x of the glyph's origin)], total width), baseline at y = 0, so it renders the same
    everywhere without a font. glyph_names swaps a character for a named glyph (the wordmark uses 'dotlessi')."""
    font = TTFont(os.path.join(FONTSOURCE, FONT_FILES[key]), recalcTimestamp=False)
    cmap, glyphs, k = font.getBestCmap(), font.getGlyphSet(), size / font['head'].unitsPerEm
    out, x = [], 0.0
    for c in text:
        name = (glyph_names or {}).get(c) or cmap[ord(c)]
        pen = SVGPathPen(glyphs, ntos=lambda v: f'{v:.1f}'.rstrip('0').rstrip('.'))
        glyphs[name].draw(TransformPen(pen, (k, 0, 0, -k, x, 0)))
        out.append(pen.getCommands())
        x += glyphs[name].width * k + ls
    return out, x - ls


_subset_cache = {}


def subset_b64(key, chars):
    ck = (key, chars)
    if ck not in _subset_cache:
        f = TTFont(os.path.join(FONTSOURCE, FONT_FILES[key]), recalcTimestamp=False)
        opts = ftsubset.Options()
        opts.flavor = 'woff2'
        opts.layout_features = ['kern', 'liga', 'tnum']
        sub = ftsubset.Subsetter(opts)
        sub.populate(text=chars)
        sub.subset(f)
        buf = io.BytesIO()
        f.flavor = 'woff2'
        f.save(buf)
        _subset_cache[ck] = base64.b64encode(buf.getvalue()).decode()
    return _subset_cache[ck]


def esc(t):
    return html.escape(t, quote=True)


# ---------------------------------------------------------------- svg builder
class Svg:
    """px/py pad the content inside the viewBox; with a palette p the SVG is drawn as a card (fill, border, corner glow).

    w is the content width, so the viewBox is w + 2 * px wide. back holds decoration in viewBox coordinates,
    clipped to the card, behind the content."""

    def __init__(self, w, h, title, p=None, px=0, py=0):
        self.w, self.h, self.title, self.p, self.px, self.py = w, h, title, p, px, py
        self.body, self.css, self.back, self.falls = [], [], [], []
        self.used = collections.defaultdict(set)

    def add(self, *parts):
        self.body.extend(parts)

    def text(self, x, y, lines, size, lh=None, anchor='start', ls=0, cls=''):
        """lines: list of lines, each a list of (text, font, color) pieces."""
        lh = lh or size * 1.3
        for i, line in enumerate(lines):
            spans = []
            for t, f, c in line:
                self.used[f].update(t)
                spans.append(f'<tspan font-family="\'{f}\'" fill="{c}">{esc(t)}</tspan>')
            extra = f' letter-spacing="{ls}"' if ls else ''
            extra += f' class="{cls}"' if cls else ''
            self.add(f'<text x="{x:.1f}" y="{y + i * lh:.1f}" font-size="{size}" text-anchor="{anchor}"{extra}>{"".join(spans)}</text>')
        return y + (len(lines) - 1) * lh

    def petals(self, x0, x1, y0, n, op, size):
        """n petals falling from y0 to the bottom of the card, x within [x0, x1] (viewBox coordinates), size = (min, max) length."""
        self.falls.append((x0, x1, y0, n, op, size))

    def _falling(self, H):
        """The falling petals as (css, svg): each petal is a fall (CSS translateY), a sway, and a spin with a flip, all
        looping with negative delays so the scene is full at the first frame. Reduced motion freezes them in place."""
        rnd = random.Random(zlib.crc32(self.title.encode()))
        p, out = self.p, []
        for x0, x1, y0, n, op, (rmin, rmax) in self.falls:
            for i in range(n):
                r, x = rnd.uniform(rmin, rmax), rnd.uniform(x0, x1)
                dist = H - y0 + r
                dur = dist / rnd.uniform(20, 32)
                sw, sp = rnd.uniform(3.2, 5.5), rnd.uniform(4, 8)
                r0 = rnd.uniform(0, 360)
                r1 = r0 + rnd.choice((-1, 1)) * rnd.uniform(180, 360)
                out.append(
                    f'<g transform="translate({x:.0f} {y0 - r:.0f})">'
                    f'<g class="fl" style="--y:{dist:.0f}px;--s:{rnd.uniform(0, .9) * dist:.0f}px;animation-duration:{dur:.1f}s;animation-delay:-{rnd.uniform(0, dur):.1f}s">'
                    f'<g class="sw" style="--a:{rnd.uniform(8, 20):.0f}px;animation-duration:{sw:.1f}s;animation-delay:-{rnd.uniform(0, sw):.1f}s">'
                    f'<g class="sp" style="--r0:{r0:.0f}deg;--r1:{r1:.0f}deg;animation-duration:{sp:.1f}s;animation-delay:-{rnd.uniform(0, sp):.1f}s">'
                    f'<use href="#pt" transform="scale({r / 60:.3f})" fill="{p["petal"] if i % 3 else p["petal2"]}" opacity="{op}"/>'
                    f'</g></g></g></g>')
        css = ('.fl,.sw,.sp{animation-iteration-count:infinite}'
               '.fl{animation-name:fl;animation-timing-function:linear}'
               '.sw{animation-name:sw;animation-timing-function:ease-in-out;animation-direction:alternate}'
               '.sp{animation-name:sp;animation-timing-function:linear}'
               '@keyframes fl{0%{transform:translateY(0);opacity:0}10%{opacity:1}85%{opacity:1}100%{transform:translateY(var(--y));opacity:0}}'
               '@keyframes sw{from{transform:translateX(calc(var(--a)*-1))}to{transform:translateX(var(--a))}}'
               '@keyframes sp{from{transform:rotate(var(--r0)) scaleX(1)}50%{transform:rotate(calc((var(--r0) + var(--r1))/2)) scaleX(.6)}'
               'to{transform:rotate(var(--r1)) scaleX(1)}}'
               '@media (prefers-reduced-motion:reduce){.fl,.sw,.sp{animation:none}.fl{transform:translateY(var(--s))}.sp{transform:rotate(var(--r0))}}')
        return css, f'<defs><path id="pt" d="{PETAL}" transform="translate(0 30)" stroke="{p["petal_edge"]}" stroke-opacity=".5" stroke-width="2"/></defs>' + ''.join(out)

    def render(self):
        faces = ''.join(
            f"@font-face{{font-family:'{k}';src:url(data:font/woff2;base64,{subset_b64(k, ''.join(sorted(v)))}) format('woff2')}}"
            for k, v in sorted(self.used.items()))
        W, H = self.w + 2 * self.px, int(round(self.h)) + 2 * self.py
        card = ''
        if self.falls:
            fall_css, fall_svg = self._falling(H)
            self.css.append(fall_css)
            self.back.append(fall_svg)
        if self.p:
            p = self.p
            deco = f'<g clip-path="url(#card)">{"".join(self.back)}</g>' if self.back else ''
            card = (f'<defs><clipPath id="card"><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="{CARD_RADIUS}"/></clipPath>'
                    f'<radialGradient id="glow" gradientUnits="userSpaceOnUse" cx="{W}" cy="0" r="{W * .55:.0f}">'
                    f'<stop offset="0" stop-color="{p["petal"]}" stop-opacity="{p["glow"]}"/>'
                    f'<stop offset="1" stop-color="{p["petal"]}" stop-opacity="0"/></radialGradient></defs>'
                    f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="{CARD_RADIUS}" fill="{p["card"]}"/>'
                    f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="{CARD_RADIUS}" fill="url(#glow)"/>'
                    f'{deco}'
                    f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="{CARD_RADIUS}" fill="none" stroke="{p["acc"]}" stroke-opacity=".35"/>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">'
                f'<title>{esc(self.title)}</title><style>{faces}text{{white-space:pre}}{"".join(self.css)}</style>'
                f'{card}<g transform="translate({self.px} {self.py})">{"".join(self.body)}</g></svg>')


def wrap(segs, size, maxw, widths=None, ls=0):
    """Greedy wrap of (text, font, color) pieces; widths gives per-line max widths for the first lines."""
    words, cur = [], []
    for t, f, c in segs:
        for m in re.finditer(r'\S+|\s+', t):
            tok = m.group(0)
            if tok.isspace():
                if cur:
                    words.append((cur, (' ', f, c)))
                    cur = []
            else:
                cur.append((tok, f, c))
    if cur:
        words.append((cur, None))
    lines, line, lw = [], [], 0.0
    for core, sp in words:
        cw = sum(width(t, f, size, ls) for t, f, c in core)
        limit = widths[len(lines)] if widths and len(lines) < len(widths) else maxw
        if line and lw + cw > limit:
            while line and line[-1][0] == ' ':
                line.pop()
            lines.append(line)
            line, lw = [], 0.0
        line.extend(core)
        lw += cw
        if sp:
            line.append(sp)
            lw += width(' ', sp[1], size, ls)
    while line and line[-1][0] == ' ':
        line.pop()
    if line:
        lines.append(line)
    return [merge(l) for l in lines]


def merge(line):
    out = []
    for p in line:
        if out and out[-1][1:] == p[1:]:
            out[-1] = (out[-1][0] + p[0],) + p[1:]
        else:
            out.append(p)
    return out


def find_piece(lines, needle, size, ls=0):
    """(line index, x start, x end) of the piece containing needle."""
    for i, line in enumerate(lines):
        x = 0.0
        for t, f, c in line:
            if needle in t:
                pre = t[:t.index(needle)]
                x0 = x + width(pre, f, size, ls)
                return i, x0, x0 + width(needle, f, size, ls)
            x += width(t, f, size, ls)
    raise KeyError(needle)


# Noctalia m3-tonal-spot from sakura-blade-elegance-frame.png (dark on pure black). card/ink/glow follow the greetd
# card: near-black fill, #f7eff2 text, pink border. acc is primary, acc2 its container, on_acc the text on a pink fill.
PALETTES = {
    'light': dict(card='#fff8f7', ink='#22191b', ink2='#514346', ink3='#75565d', rule='#e4cfd2',
                  acc='#8d4a5b', acc2='#ffd9e0', on_acc='#ffffff', glow='.4', petal='#ffb1c3', petal2='#c4798f', petal_edge='#8d4a5b',
                  mark_top='#22191b', mark_bot='#8d4a5b', mark_glow='.12', flash='#ffb1c3'),
    'dark': dict(card='#0a0709', ink='#f7eff2', ink2='#d6c2c4', ink3='#a8969a', rule='#3a2d31',
                 acc='#ffb1c3', acc2='#713344', on_acc='#1a0d11', glow='.20', petal='#ffb1c3', petal2='#713344', petal_edge='#ffd9e0',
                 mark_top='#f7eff2', mark_bot='#ffb1c3', mark_glow='.22', flash='#ffffff'),
}
# The wordmark's slash loop, in seconds: whole, flash across the cut, split, hold the cut pose, heal, whole again.
SLASH = dict(whole=1.2, flash=.3, split=.6, hold=7.1, heal=.8, pause=6.0)
COL = {'desk': 846, 'phone': 308}
PAD = {'desk': 32, 'phone': 18}
CARD_RADIUS = 16


def inner(v):
    """Content width of a card on variant v (desk or phone): the column minus both paddings."""
    return COL[v] - 2 * PAD[v]


PETAL = 'M0 0C-22-14-27-47-10-60L0-51L10-60C27-47 22-14 0 0Z'


def blossom(cx, cy, r, p, opacity=1, rot=0):
    """A five-petal cherry blossom (notched petals, a darker heart) of radius r, as a <g> to drop into Svg.back."""
    k = r / 60
    petal = PETAL
    petals = ''.join(f'<path d="{petal}" transform="rotate({rot + i * 72})"/>' for i in range(5))
    veins = ''.join(f'<path d="M0 -8V-38" transform="rotate({rot + i * 72})"/>' for i in range(5))
    dots = ''.join(f'<circle cx="0" cy="-17" r="2.4" transform="rotate({rot + 36 + i * 72})"/>' for i in range(5))
    return (f'<g transform="translate({cx:.1f} {cy:.1f}) scale({k:.3f})" opacity="{opacity}">'
            f'<g fill="{p["petal"]}" stroke="{p["petal_edge"]}" stroke-opacity=".55" stroke-width="1.2" stroke-linejoin="round">{petals}</g>'
            f'<g fill="none" stroke="{p["acc2"]}" stroke-width="1.6" stroke-linecap="round" opacity=".8">{veins}</g>'
            f'<g fill="{p["acc2"]}">{dots}</g></g>')


def label_steps(size, W, lo=563, ratio=1.06):
    """In-SVG @media rules that grow the strip labels as the image shrinks below W, so they render >= `size` px.

    An <img> shrinks with its column, and a media query inside the SVG sees the rendered width, which no
    page-level <source media> can know. Each step holds from its upper width down to the next one, where it
    renders exactly `size`; the label is at most `ratio` times larger in between.
    """
    edges = [W]
    while edges[-1] > lo:
        edges.append(max(lo, edges[-1] / ratio))
    rules = []
    for hi, low in zip(edges, edges[1:]):
        fs = math.ceil(size * W / low * 10) / 10
        rules.append(f'@media (max-width:{hi - 0.1:g}px){{.lab{{font-size:{fs:g}px}}}}')
    return ''.join(rules)


# ---------------------------------------------------------------- output helpers
WRITTEN = []
NAMES = {}


def save(rel, svg, versioned=True):
    """Write the SVG; unless versioned=False its file name gets the first 8 hex digits of its content's sha1 before
    '.svg', so changed content is a new URL and no browser or CDN cache can serve the old file. NAMES maps rel to that name."""
    text = svg.render() if isinstance(svg, Svg) else svg
    name = rel.replace('.svg', f'-{hashlib.sha1(text.encode()).hexdigest()[:8]}.svg') if versioned else rel
    path = os.path.join(OUT, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as fh:
        fh.write(text)
    NAMES[rel] = name
    WRITTEN.append(name)


def prune(directory):
    """Delete the SVGs of a directory that this build did not write, so renamed or retired files leave no orphan."""
    d = os.path.join(OUT, directory)
    for n in sorted(os.listdir(d)):
        if n.endswith('.svg') and os.path.join(directory, n) not in WRITTEN:
            os.remove(os.path.join(d, n))


def themed(rel_base, build, palettes, variants):
    """Write rel_base-<variant>-<theme>.svg for each variant ('desk', 'phone' or 'all')."""
    for v in variants:
        for theme, pal in palettes.items():
            save(f'{rel_base}-{v}-{theme}.svg', build(pal, v))


def pic(base, alt, kind='both', href=None, width=None, align=None):
    """GitHub-safe <picture> of the versioned files themed() wrote. kind: both (desktop and phone variants) | all (one size). width: percent of the column. align: the img align attribute."""
    a = esc(alt)
    w = (f' width="{width}%"' if width else '') + (f' align="{align}"' if align else '')
    f = lambda variant: NAMES[f'{base}-{variant}.svg']
    if kind == 'all':
        h = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{f("all-dark")}">'
             f'<img src="{f("all-light")}"{w} alt="{a}"></picture>')
    else:
        h = (f'<picture><source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="{f("phone-dark")}">'
             f'<source media="(max-width: 600px)" srcset="{f("phone-light")}">'
             f'<source media="(prefers-color-scheme: dark)" srcset="{f("desk-dark")}">'
             f'<img src="{f("desk-light")}"{w} alt="{a}"></picture>')
    return f'<a href="{esc(href)}">{h}</a>' if href else h
