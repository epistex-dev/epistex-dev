#!/usr/bin/env python3
"""Regenerates assets/editorial/*.svg and README.md of the epistex-dev profile: dark cards in the desktop theme
(Noctalia m3-tonal-spot from the sakura wallpaper), with a light counterpart in the same pink hue.

Usage, from anywhere:
  pip install fonttools brotli
  npm i --prefix "$FONTSOURCE" @fontsource/{overpass,newsreader,hanken-grotesk,ibm-plex-sans,ibm-plex-mono}
  FONTSOURCE=$FONTSOURCE/node_modules/@fontsource python3 tools/editorial/build.py
Edit text and the palette in lib.py.
Then check: python3 tools/editorial/check_text_size.py; python3 tools/editorial/check_links.py; python3 tools/editorial/check_setup_versions.py; python3 tools/editorial/check_personal_info.py
assets/editorial/avatar.png (for a manual upload) is rendered from avatar.svg:
  brave --headless --window-size=460,460 --screenshot=assets/editorial/avatar.png file://$PWD/assets/editorial/avatar.svg
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *


def tag2(p):
    return [('Epistex: from ', 'nr400i', p['ink2']), ('episteme', 'nr700i', p['ink']), (' (knowledge) to ', 'nr400i', p['ink2']),
            ('execution', 'nr700i', p['ink']), ('.', 'nr400i', p['ink2'])]


# Desk SVGs shrink to 563 px at a 1012 px window, so their text must be >= 12 * 846 / 563 = 18.03 px.
DESK_MIN = 18.5


def d2_about(p, v):
    """The About copy with a drop cap."""
    s, phone, x, cw, y0 = d2_side_section(p, v, 'About', f'About. {ABOUT}')
    size, lh = (18, 28) if phone else (21, 33)
    cap_size = round((lh + size * 0.68) / 0.68)
    s.text(x - 2, y0 + lh, [[(ABOUT[0], 'nr500', p['acc'])]], cap_size)
    capw = width(ABOUT[0], 'nr500', cap_size) + 8
    # The first line hugs the cap to keep the opening word whole ("I'm").
    first = capw - 9
    lines = wrap([(ABOUT[1:], 'nr400', p['ink'])], size, cw, widths=[cw - first, cw - capw])
    for i, line in enumerate(lines):
        s.text(x + ((first if i == 0 else capw) if i < 2 else 0), y0 + i * lh, [line], size)
    s.h = y0 + (len(lines) - 1) * lh + (40 if not phone else 32)
    return s


def d2_side_section(p, v, label, alt):
    """The About layout: label in a 190 px left column on desk, above the content on phone."""
    phone = v == 'phone'
    W = inner(v)
    s = Svg(W, 0, alt, p, PAD[v])
    if not phone:
        s.text(0, 44, [[(label, 'nr400i', p['acc'])]], 20)
        s.petals(PAD[v] - 8, PAD[v] + 150, 70, 2, .6, (14, 20))
        return s, phone, 190, W - 190, 44
    s.text(0, 34, [[(label, 'nr400i', p['acc'])]], 18)
    return s, phone, 0, W, 72


def d2_focus(p, v):
    alt = 'Focus. ' + ' '.join(f'{i + 1}. {a}{b}' for i, (a, b) in enumerate(FOCUS))
    s, phone, x, cw, y = d2_side_section(p, v, 'Focus', alt)
    size, lh, gap, ind = (18, 27, 14, 22) if phone else (21, 31, 16, 30)
    end = y
    for i, (lead, rest) in enumerate(FOCUS):
        s.text(x, y, [[(f'{i + 1}', 'nr400i', p['acc'])]], size)
        end = s.text(x + ind, y, wrap([(lead, 'nr600', p['ink']), (rest, 'nr400', p['ink2'])], size, cw - ind), size, lh=lh)
        y = end + lh + gap
    s.h = end + (32 if phone else 40)
    return s


def d2_setup(p, v):
    """A spec sheet: italic keys, the tool's name in ink and its detail in ink2, a hairline between rows."""
    s, phone, x, cw, y = d2_side_section(p, v, 'Setup', SETUP_ALT)
    ks, vs, kw, lh, below, above = (16, 17, 88, 24, 13, 27) if phone else (DESK_MIN, 21, 132, 30, 15, 33)
    for i, (key, val) in enumerate(SETUP):
        s.text(x, y, [[(key, 'nr400i', p['ink3'])]], ks)
        # Wrap whole items, never inside one: "20 cores" must not lose its "20".
        items = [(part, 'nr500' if dim == 0 else 'nr400', p['ink'] if dim == 0 else p['ink2'])
                 for t, dim in val for part in t.split(' \u00b7 ') if part]
        sep = (' \u00b7 ', 'nr400', p['ink2'])
        lines, cur, lw = [], [], 0.0
        for item in items:
            add = width(item[0], item[1], vs) + (width(sep[0], sep[1], vs) if cur else 0)
            if cur and lw + add > cw - kw:
                lines.append(cur)
                cur, lw, add = [], 0.0, width(item[0], item[1], vs)
            cur += ([sep] if cur else []) + [item]
            lw += add
        lines.append(cur)
        end = s.text(x + kw, y, lines, vs, lh=lh)
        if i < len(SETUP) - 1:
            s.add(f'<line x1="{x}" y1="{end + below + .5:.1f}" x2="{x + cw}" y2="{end + below + .5:.1f}" stroke="{p["rule"]}"/>')
            y = end + below + above
    s.h = end + (32 if phone else 40)
    return s


def pencil(s, x0, x1, y, p):
    """The underline with its drawn stroke as the static state: only the running animation hides it, so a frame
    taken before or without the animation still shows the underline."""
    L = (x1 - x0) * 1.1 + 20
    s.css.append(f'.pen{{stroke-dasharray:{L:.0f};animation:draw .9s .3s cubic-bezier(.23,1,.32,1) backwards}}'
                 f'@keyframes draw{{from{{stroke-dashoffset:{L:.0f}}}to{{stroke-dashoffset:0}}}}'
                 '@media (prefers-reduced-motion: reduce){.pen{animation:none}}')
    s.add(f'<path class="pen" d="M{x0 - 3:.1f} {y + 1:.1f}Q{(x0 + x1) / 2:.1f} {y - 3:.1f} {x1 + 6:.1f} {y - 1:.1f}" fill="none" '
          f'stroke="{p["acc"]}" stroke-width="2.6" stroke-linecap="round"/>')


def wordmark(s, p, x, y, size, ls):
    """The Epistex logotype, outlined from Newsreader 500, as a looping katana slash. The word starts whole; a flash
    crosses it along the blade; then the upper half slides 10 px along the cut (a small overshoot, then it settles) while
    a pink hairline and bloom appear on the cut edge; the cut pose holds, heals back and rests whole before the next
    slash (SLASH gives the seconds). Without animation, or under reduced motion, the SVG shows the cut pose.
    The letters shade from ink to pink toward the baseline and the i is dotless with a petal for its dot.
    Returns the width. (x, y) is the left end of the baseline."""
    glyphs, wd = outline('nr500', 'Epistex', size, ls, {'i': 'dotlessi'})
    k = size / 172
    yl, yr = -.52 * size, -.20 * size
    slope = (yr - yl) / wd
    a, b, ext = -40 * k, wd + 40 * k, size * 1.2
    ya, yb = yl + slope * a, yl + slope * b
    shift = 10 * k / math.hypot(1, slope)
    dx, dy = shift, shift * slope - 1.5 * k
    xi = outline('nr500', 'Ep', size, ls)[1] + ls
    iw = outline('nr500', 'i', size, 0, {'i': 'dotlessi'})[1]
    dot_x, dot_y = xi + iw * .52, -.61 * size
    body = ''.join(f'<path d="{d}"/>' for d in glyphs)
    # Timeline as percentages of one loop.
    T = sum(SLASH.values())
    t = {}
    at = 0.0
    for name, secs in SLASH.items():
        t[name] = (at / T * 100, (at + secs) / T * 100)
        at += secs
    f0, f1 = t['flash']
    s0, s1 = t['split']
    h0, h1 = t['heal']
    over = s0 + (s1 - s0) * .6
    L = math.hypot(b - a, yb - ya)
    ln = .38 * L
    ang = math.degrees(math.atan(slope))
    s.css.append(
        f'.wu,.wh,.ws,.wg{{animation-duration:{T:g}s;animation-iteration-count:infinite}}'
        f'.wu{{animation-name:wu}}.wh{{animation-name:wh}}.ws{{animation-name:ws;opacity:0}}.wg{{animation-name:wg}}'
        f'@keyframes wu{{0%,{f1:.2f}%{{transform:none;animation-timing-function:cubic-bezier(.16,1,.3,1)}}'
        f'{over:.2f}%{{transform:translate({dx * 1.25:.1f}px,{dy * 1.25:.1f}px);animation-timing-function:ease-in-out}}'
        f'{s1:.2f}%,{h0:.2f}%{{transform:translate({dx:.1f}px,{dy:.1f}px);animation-timing-function:cubic-bezier(.5,0,.2,1)}}'
        f'{h1:.2f}%,100%{{transform:none}}}}'
        f'@keyframes wh{{0%,{f1:.2f}%{{opacity:0}}{f1 + (s1 - s0) * .25:.2f}%,{h0:.2f}%{{opacity:1}}{h1:.2f}%,100%{{opacity:0}}}}'
        f'@keyframes ws{{0%,{f0:.2f}%{{opacity:0;transform:translateX({-ln:.0f}px);animation-timing-function:cubic-bezier(.55,0,.9,.5)}}'
        f'{f0 + (f1 - f0) * .12:.2f}%{{opacity:1}}{f0 + (f1 - f0) * .85:.2f}%{{opacity:1}}'
        f'{f1:.2f}%,100%{{opacity:0;transform:translateX({L:.0f}px)}}}}'
        f'@keyframes wg{{0%,{f0:.2f}%{{opacity:{p["mark_glow"]}}}{f1:.2f}%{{opacity:{float(p["mark_glow"]) * 2.4:.2f}}}{s1 + 2:.2f}%,100%{{opacity:{p["mark_glow"]}}}}}'
        '@media (prefers-reduced-motion:reduce){.wu,.wh,.ws,.wg{animation:none}}')
    s.add(f'<g transform="translate({x:.1f} {y:.1f})"><defs>'
          f'<linearGradient id="wmg" gradientUnits="userSpaceOnUse" x1="0" y1="{-.72 * size:.0f}" x2="0" y2="{.3 * size:.0f}">'
          f'<stop offset=".35" stop-color="{p["mark_top"]}"/><stop offset="1" stop-color="{p["mark_bot"]}"/></linearGradient>'
          f'<linearGradient id="wmc" gradientUnits="userSpaceOnUse" x1="{a:.0f}" y1="{ya:.0f}" x2="{b:.0f}" y2="{yb:.0f}">'
          f'<stop offset="0" stop-color="{p["acc"]}" stop-opacity="0"/><stop offset=".3" stop-color="{p["acc"]}"/>'
          f'<stop offset=".75" stop-color="{p["ink"]}"/><stop offset="1" stop-color="{p["ink"]}" stop-opacity="0"/></linearGradient>'
          f'<linearGradient id="wms" gradientUnits="userSpaceOnUse" x1="0" x2="{ln:.0f}">'
          f'<stop offset="0" stop-color="{p["acc"]}" stop-opacity="0"/><stop offset=".7" stop-color="{p["petal"]}"/>'
          f'<stop offset="1" stop-color="{p["flash"]}"/></linearGradient>'
          f'<filter id="wmb" x="-10%" y="-30%" width="120%" height="160%"><feGaussianBlur stdDeviation="{9 * k:.1f}"/></filter>'
          f'<g id="wm">{body}</g>'
          f'<clipPath id="wmu"><path d="M{a:.0f} {ya + .8 * k:.1f}L{b:.0f} {yb + .8 * k:.1f}V{-ext:.0f}H{a:.0f}Z"/></clipPath>'
          f'<clipPath id="wml"><path d="M{a:.0f} {ya:.1f}L{b:.0f} {yb:.1f}V{ext:.0f}H{a:.0f}Z"/></clipPath></defs>'
          f'<use class="wg" href="#wm" fill="{p["acc"]}" opacity="{p["mark_glow"]}" filter="url(#wmb)"/>'
          f'<use href="#wm" fill="url(#wmg)" clip-path="url(#wml)"/>'
          f'<use class="wu" href="#wm" fill="url(#wmg)" clip-path="url(#wmu)" transform="translate({dx:.1f} {dy:.1f})"/>'
          f'<g class="wh"><line x1="{a:.0f}" y1="{ya:.1f}" x2="{b:.0f}" y2="{yb:.1f}" stroke="url(#wmc)" stroke-width="{8 * k:.1f}" stroke-opacity=".2"/>'
          f'<line x1="{a:.0f}" y1="{ya:.1f}" x2="{b:.0f}" y2="{yb:.1f}" stroke="url(#wmc)" stroke-width="{1.6 * k:.1f}"/></g>'
          f'<g transform="translate({a:.0f} {ya:.1f}) rotate({ang:.2f})"><g class="ws">'
          f'<path d="M0 0L{.8 * ln:.0f} {-12 * k:.1f}L{ln:.0f} 0L{.8 * ln:.0f} {12 * k:.1f}Z" fill="{p["acc"]}" opacity=".45"/>'
          f'<path d="M0 0L{.86 * ln:.0f} {-3.6 * k:.1f}L{ln:.0f} 0L{.86 * ln:.0f} {3.6 * k:.1f}Z" fill="url(#wms)"/>'
          f'<circle cx="{ln:.0f}" cy="0" r="{3.2 * k:.1f}" fill="{p["flash"]}"/></g></g>'
          f'<g transform="translate({dot_x:.1f} {dot_y:.1f}) rotate(-24) scale({size * .19 / 60:.3f})">'
          f'<path d="{PETAL}" transform="translate(0 30)" fill="{p["petal"]}" stroke="{p["petal_edge"]}" stroke-opacity=".5" stroke-width="2"/></g></g>')
    return wd


def d2_masthead(p, v):
    phone = v == 'phone'
    W = inner(v)
    s = Svg(W, 0, TAGLINE_ALT, p, PAD[v], 14)
    fs = 12
    lab = '' if phone else 'lab'
    if lab:
        s.css.append('.trk{letter-spacing:.1em}' + label_steps(fs, COL[v]))
    s.text(0, 26, [[('epistex-dev', 'hk600', p['ink3'])]], fs, ls=1.2, cls=f'{lab} trk' if lab else '')
    s.text(W, 26, [[('software engineer', 'hk500', p['ink3'])]], fs, anchor='end', cls=lab)
    # The blade: a hairline with a soft pink bloom, brightest toward the middle, fading out at both ends.
    s.add(f'<defs><linearGradient id="blade" gradientUnits="userSpaceOnUse" x1="0" x2="{W}">'
          f'<stop offset="0" stop-color="{p["acc"]}" stop-opacity="0"/><stop offset=".2" stop-color="{p["acc"]}"/>'
          f'<stop offset=".62" stop-color="{p["ink"]}"/><stop offset="1" stop-color="{p["ink"]}" stop-opacity="0"/></linearGradient></defs>'
          f'<line x1="0" y1="41" x2="{W}" y2="41" stroke="url(#blade)" stroke-width="7" stroke-opacity=".16"/>'
          f'<line x1="0" y1="41" x2="{W}" y2="41" stroke="url(#blade)" stroke-width="1.5"/>')
    if not phone:
        mark_w = wordmark(s, p, -8, 200, 172, -6)
        size, y0, lines = 28, 272, [tag2(p)]
        s.back += [blossom(COL[v] - 104, 124, 80, p, .95, 12)]
        # Petals fall only right of the text, so none passes behind a letter.
        text_w = max(mark_w - 8, sum(width(t, f, size) for t, f, _ in lines[0]))
        s.petals(PAD[v] + text_w + 24, COL[v] - 18, 56, 8, .9, (18, 28))
    else:
        size = 92
        while outline('nr500', 'Epistex', size, -3)[1] > W + 4:
            size -= 1
        wordmark(s, p, -4, 128, size, -3)
        size, y0 = 20, 172
        lines = wrap(tag2(p), size, W)
        s.petals(10, COL[v] - 10, 56, 6, .3, (12, 18))
    lh = size * 1.35
    end = s.text(0, y0, lines, size, lh=lh)
    i, x0, x1 = find_piece(lines, 'execution', size)
    pencil(s, x0, x1, y0 + i * lh + 9, p)
    s.h = end + 30
    if phone:
        s.back += [blossom(COL[v] - 22, s.h + 2 * s.py - 24, 52, p, .6, 12)]
    return s


def d2_principles(p, v):
    alt = 'Principles. ' + ' '.join(PRINCIPLES)
    s, phone, x, cw, y = d2_side_section(p, v, 'Principles', alt)
    size, lh, below, above = (19, 26, 17, 33) if phone else (23, 30, 19, 39)
    for i, line in enumerate(PRINCIPLES):
        end = s.text(x, y, wrap([(line, 'nr500', p['ink'])], size, cw), size, lh=lh)
        if i < len(PRINCIPLES) - 1:
            s.add(f'<line x1="{x}" y1="{end + below + .5:.1f}" x2="{x + cw}" y2="{end + below + .5:.1f}" stroke="{p["rule"]}"/>')
            y = end + below + above
    s.h = end + (32 if phone else 40)
    return s


# Shared so the colophon and the Say hi link sit on one baseline, with the same row height.
COLOPHON_BASE = 34


def d2_colophon(p, v):
    """One quiet line: a short pink rule, then the typefaces and how it is made, each family set in its own face.

    Desk is drawn at its natural width (it never shrinks, so 14 px stays 14 px) and the Say hi link sits right
    after it in the same row. Phone wraps the line and the link drops below it.
    """
    phone = v == 'phone'
    size, lh = 14, 21
    faces = ['nr400i', 'nr400', 'nr400i', 'pm400', 'nr400i']
    pieces = [(t, f, p['ink2'] if f in ('nr400', 'pm400') else p['ink3']) for t, f in zip(COLOPHON, faces)]
    W = COL[v] if phone else math.ceil(sum(width(t, f, size) for t, f, _ in pieces))
    s = Svg(W, 0, ''.join(COLOPHON))
    s.add(f'<line x1="0" y1=".5" x2="28" y2=".5" stroke="{p["acc"]}" stroke-width="1.5"/>')
    end = s.text(0, COLOPHON_BASE, wrap(pieces, size, W), size, lh=lh)
    s.h = end + (14 if phone else 12)
    return s


def d2_say_hi(p, v):
    """The mail link as the theme's suggested-action button: a pink fill, dark text, radius 10, an arrow."""
    size, base = 15, COLOPHON_BASE
    tw = width(SAY_HI, 'hk600', size)
    bw, bh, by = math.ceil(tw + 2 * 16 + 8 + 15), 34, 11
    s = Svg(bw, base + 12, f'{SAY_HI} \u2192')
    s.add(f'<rect x="0" y="{by}" width="{bw}" height="{bh}" rx="10" fill="{p["acc"]}"/>')
    s.text(16, base - 1, [[(SAY_HI, 'hk600', p['on_acc'])]], size)
    x, mid = 16 + tw + 8, by + bh / 2
    s.add(f'<path d="M{x:.1f} {mid:.1f}H{x + 15:.1f}M{x + 10:.1f} {mid - 4.5:.1f}L{x + 15:.1f} {mid:.1f}L{x + 10:.1f} {mid + 4.5:.1f}" '
          f'fill="none" stroke="{p["on_acc"]}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')
    return s


def d2_avatar():
    p = PALETTES['dark']
    s = Svg(460, 460, 'Epistex monogram')
    s.add('<rect width="460" height="460" fill="#000000"/>')
    s.add(f'<defs><radialGradient id="g" cx=".5" cy=".62" r=".6"><stop offset="0" stop-color="{p["acc"]}" stop-opacity=".28"/>'
          f'<stop offset="1" stop-color="{p["acc"]}" stop-opacity="0"/></radialGradient></defs><rect width="460" height="460" fill="url(#g)"/>')
    w = width('E', 'nr500', 320)
    s.text(230 - w / 2, 330, [[('E', 'nr500', p['ink'])]], 320)
    s.add(f'<path d="M140 362Q232 352 330 357" fill="none" stroke="{p["acc"]}" stroke-width="12" stroke-linecap="round"/>')
    return s


def build():
    base = 'assets/editorial'
    themed(f'{base}/masthead', d2_masthead, PALETTES, ['desk', 'phone'])
    themed(f'{base}/about', d2_about, PALETTES, ['desk', 'phone'])
    themed(f'{base}/focus', d2_focus, PALETTES, ['desk', 'phone'])
    themed(f'{base}/setup', d2_setup, PALETTES, ['desk', 'phone'])
    themed(f'{base}/principles', d2_principles, PALETTES, ['desk', 'phone'])
    themed(f'{base}/colophon', d2_colophon, PALETTES, ['desk', 'phone'])
    themed(f'{base}/say-hi', d2_say_hi, PALETTES, ['all'])
    save(f'{base}/avatar.svg', d2_avatar(), versioned=False)
    prune(base)
    readme = '\n'.join([
        f'<p>{pic(f"{base}/masthead", TAGLINE_ALT)}</p>',
        f'<p>{pic(f"{base}/about", f"About. {ABOUT}")}</p>',
        f'<p>{pic(f"{base}/focus", "Focus. " + " ".join(f"{i + 1}. {a}{b}" for i, (a, b) in enumerate(FOCUS)))}</p>',
        f'<p>{pic(f"{base}/setup", SETUP_ALT)}</p>',
        f'<p>{pic(f"{base}/principles", "Principles. " + " ".join(PRINCIPLES))}</p>',
        f'<p>{pic(f"{base}/colophon", "".join(COLOPHON))}{pic(f"{base}/say-hi", f"{SAY_HI} \u2192", "all", EMAIL_HREF)}</p>',
    ])
    with open(os.path.join(OUT, 'README.md'), 'w') as fh:
        fh.write(readme + '\n')


if __name__ == '__main__':
    build()
    size = sum(os.path.getsize(os.path.join(OUT, f)) for f in WRITTEN)
    print(f'{len(WRITTEN)} files, {size / 1024:.0f} KiB')
