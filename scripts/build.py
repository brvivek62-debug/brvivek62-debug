"""Draws every animated panel in the profile README.

  python scripts/build.py            redraw everything (activity from activity.json)
  python scripts/build.py activity   fetch fresh GitHub data, redraw activity only

Text is converted to outlines, so the panels look the same on every machine.
"""
import datetime as dt, json, os, random, sys, urllib.request
from collections import deque
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

USER = "brvivek62-debug"
NAME = "VIVEK"
TAGLINE = "AI agents, web apps and planning engines"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

BG, PANEL, GRID, EDGE = "#0a1531", "#10204a", "#1b3066", "#2b4a8f"
MUTED, TEXT = "#9db2e0", "#f1f5ff"
AMBER, SKY, MINT, CORAL = "#ffb84d", "#5ac8fa", "#6fe0b0", "#ff7d72"

# ---------- text as outlines ----------
_fonts = {}
def font(k):
    if k not in _fonts:
        f = {"m": "overpass-latin-500", "b": "overpass-latin-700", "x": "overpass-latin-900",
             "c": "overpass-mono-latin-500"}[k]
        t = TTFont(ROOT / "scripts/fonts" / f"{f}-normal.woff")
        _fonts[k] = (t, t.getGlyphSet(), t.getBestCmap(), t["head"].unitsPerEm)
    return _fonts[k]

def width(s, size, k="m"):
    _, gs, cm, u = font(k)
    return sum(gs[cm[ord(c)]].width for c in s) * size / u

def text(s, x, y, size, fill=TEXT, k="m", anchor="start", extra=""):
    _, gs, cm, u = font(k)
    x -= {"start": 0, "middle": .5, "end": 1}[anchor] * width(s, size, k)
    sc, d = size / u, []
    for c in s:
        g = gs[cm[ord(c)]]
        p = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        g.draw(TransformPen(p, (sc, 0, 0, -sc, x, y)))
        d.append(p.getCommands()); x += g.width * sc
    return f'<path fill="{fill}" d="{"".join(d)}" {extra}/>'

def save(name, w, h, title, css, body):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
           f'<title>{title}</title><style>{css}'
           '@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>'
           f'<clipPath id="c"><rect width="{w}" height="{h}" rx="14"/></clipPath>'
           f'<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="{BG}"/>{body}</g></svg>')
    (OUT / name).write_text(svg); print(name, len(svg) // 1024, "KB")

def poly(pts): return "M" + "L".join(f"{x:g} {y:g}" for x, y in pts)
def length(pts): return sum(abs(a[0]-b[0]) + abs(a[1]-b[1]) if a[0]==b[0] or a[1]==b[1]
                            else ((a[0]-b[0])**2+(a[1]-b[1])**2)**.5 for a, b in zip(pts, pts[1:]))

def bfs(start, open_, ):
    dist, prev, q = {start: 0}, {}, deque([start])
    while q:
        x, y = q.popleft()
        for n in ((x+1,y),(x,y-1),(x,y+1),(x-1,y)):
            if n in open_ and n not in dist:
                dist[n] = dist[(x, y)] + 1; prev[n] = (x, y); q.append(n)
    return dist, prev

def route(prev, end):
    p = [end]
    while p[-1] in prev: p.append(prev[p[-1]])
    return p[::-1]

# ---------- header: a real BFS threading through the name ----------
GLYPH = {"V": "10001 10001 10001 10001 10001 01010 00100", "I": "111 010 010 010 010 010 111",
         "E": "11111 10000 10000 11110 10000 10000 11111", "K": "10001 10010 10100 11000 10100 10010 10001"}

def hero():
    S, C, R, T = 12, 72, 27, 16
    letters, walls, x, top = set(), set(), 10, 6
    for i, ch in enumerate(NAME):
        rows = GLYPH[ch].split(); w = len(rows[0])
        for r, row in enumerate(rows):
            for c, v in enumerate(row):
                if v == "1":
                    letters |= {(x+c*2+a, top+r*2+b) for a in (0,1) for b in (0,1)}
        # a wall above or below each letter forces the route to weave between them
        if i % 2 == 0: walls |= {(x, r) for r in range(top)}
        else: walls |= {(x+w-1, r) for r in range(top+14, R)}
        x += w*2 + 2
    rnd = random.Random(11)
    for _ in range(26):
        a, b = rnd.randrange(3, C-4), rnd.choice([1, 2, 3, 22, 23, 24])
        walls |= {(a, b), (a+1, b)}
    walls -= letters
    start, goal = (1, 13), (C-2, 13)
    open_ = {(a, b) for a in range(C) for b in range(R)} - letters - walls
    dist, prev = bfs(start, open_)
    path = route(prev, goal); far = max(dist.values())
    sq = lambda a, b: f"M{a*S+1} {b*S+1}h{S-2}v{S-2}h-{S-2}z"
    ring = {}
    for p, d in dist.items(): ring.setdefault(d, []).append(p)
    delay = lambda d: d / far * 5
    b = [f'<path fill="{GRID}" d="{"".join(sq(*p) for p in sorted(walls))}"/>']
    for d, ps in sorted(ring.items()):
        b.append(f'<path class="w" style="animation-delay:{delay(d):.2f}s" d="{"".join(sq(*p) for p in ps)}"/>')
    lit = {}
    for (a, r) in letters:
        ds = [dist[(a+i, r+j)] for i in range(-2,3) for j in range(-2,3) if (a+i, r+j) in dist]
        lit.setdefault(min(ds) if ds else far//2, []).append((a, r))
    for d, ps in sorted(lit.items()):
        cells = "".join(f"M{a*S} {r*S}h{S+.8}v{S+.8}h-{S+.8}z" for a, r in ps)
        b.append(f'<path class="l" style="animation-delay:{delay(d):.2f}s" d="{cells}"/>')
    pts = [(a*S+S/2, r*S+S/2) for a, r in path]; L = length(pts); D = poly(pts)
    gx, gy = pts[-1]; sx, sy = pts[0]
    b += [f'<path d="{D}" fill="none" stroke="{BG}" stroke-width="9" stroke-linejoin="round" stroke-linecap="round" class="r"/>',
          f'<path d="{D}" fill="none" stroke="{AMBER}" stroke-width="4.5" stroke-linejoin="round" stroke-linecap="round" class="r"/>',
          f'<circle cx="{sx}" cy="{sy}" r="6" fill="{BG}" stroke="{AMBER}" stroke-width="3.5"/>',
          f'<circle cx="{gx}" cy="{gy}" r="7" fill="none" stroke="{AMBER}" stroke-width="2.5" class="p"/>',
          f'<circle cx="{gx}" cy="{gy}" r="7" fill="{AMBER}"/>',
          f'<g class="v"><circle r="14" fill="{AMBER}" opacity=".25"/><circle r="6.5" fill="#fff"/></g>',
          f'<rect y="{R*S}" width="{C*S}" height="66" fill="{PANEL}"/>',
          text(TAGLINE, 26, R*S+41, 23, TEXT, "b"),
          text(f"{len(dist):,} cells searched", C*S-26, R*S+29, 14, MUTED, "c", "end"),
          text(f"{len(path)-1} step route", C*S-26, R*S+49, 14, AMBER, "c", "end")]
    css = f"""
.w{{fill:#1d3673;animation:w {T}s linear infinite both}}
@keyframes w{{0%{{fill:#0e1c40}}1.2%{{fill:#5ac8fa}}7%{{fill:#1d3673}}82%{{fill:#1d3673}}86%,100%{{fill:#0e1c40}}}}
.l{{fill:{TEXT};animation:l {T}s linear infinite both}}
@keyframes l{{0%{{fill:#4a6fbd}}2%{{fill:#fff}}6%,82%{{fill:{TEXT}}}86%,100%{{fill:#4a6fbd}}}}
.r{{stroke-dasharray:{L:.0f};animation:r {T}s cubic-bezier(.5,0,.3,1) infinite}}
@keyframes r{{0%,31%{{stroke-dashoffset:{L:.0f};opacity:1}}58%,80%{{stroke-dashoffset:0;opacity:1}}84%{{stroke-dashoffset:0;opacity:0}}100%{{stroke-dashoffset:{L:.0f};opacity:0}}}}
.v{{offset-path:path('{D}');offset-rotate:0deg;offset-distance:100%;animation:v {T}s cubic-bezier(.5,0,.3,1) infinite}}
@keyframes v{{0%,31%{{offset-distance:0%;opacity:1}}58%,80%{{offset-distance:100%;opacity:1}}84%{{offset-distance:100%;opacity:0}}85%{{offset-distance:0%;opacity:0}}100%{{offset-distance:0%;opacity:1}}}}
.p{{transform-origin:{gx}px {gy}px;opacity:0;animation:p {T}s ease-out infinite}}
@keyframes p{{0%,57%{{transform:scale(1);opacity:0}}58%{{transform:scale(1);opacity:1}}67%{{transform:scale(4);opacity:0}}68%{{transform:scale(1);opacity:1}}77%,100%{{transform:scale(4);opacity:0}}}}"""
    save("header.svg", C*S, R*S+66, "Vivek: a breadth-first search finds its way through the letters", css, "".join(b))

# ---------- Meridian: the line agents can't cross ----------
def meridian():
    W, H, X = 864, 236, 560
    b = [text("Meridian", 28, 62, 40, TEXT, "x"),
         text("The spending line an", 28, 98, 19, MUTED), text("AI agent can't cross", 28, 122, 19, MUTED),
         text("Rust  NEAR  Next.js", 28, 206, 15, AMBER, "c")]
    lanes = [("paid-api.testnet", "allowed vendor", "PAID", MINT, "a"),
             ("attacker.testnet", "not on the allowlist", "BLOCKED", CORAL, "x"),
             ("over the threshold", "waits for the owner", "APPROVED", AMBER, "q")]
    css = ""
    for i, (t, sub, verdict, col, c) in enumerate(lanes):
        y = 44 + i*74
        b += [f'<path d="M300 {y}H836" stroke="{GRID}" stroke-width="2"/>',
              text(t, 304, y-15, 15, TEXT, "c"), text(sub, 304, y+24, 14, MUTED),
              text(verdict, 836, y-15, 16, col, "b", "end", f'class="t {c}t"'),
              f'<g class="{c}"><circle r="11" fill="{col}"/><circle r="6" fill="none" stroke="{BG}" stroke-width="2"/></g>']
    b += [f'<path d="M{X} 0V{H}" stroke="{AMBER}" stroke-width="4"/>',
          f'<path d="M{X} 98V138" stroke="{CORAL}" stroke-width="10" stroke-linecap="round" class="hit"/>',
          f'<circle cx="{X}" cy="118" r="10" fill="none" stroke="{CORAL}" stroke-width="3" class="boom"/>']
    P = lambda x, i: f"transform:translate({x}px,{44+i*74}px)"
    css = f"""
.a{{{P(822,0)};animation:a 7s ease-in-out infinite}}@keyframes a{{0%{{{P(314,0)};opacity:0}}5%{{{P(314,0)};opacity:1}}38%,90%{{{P(822,0)};opacity:1}}96%,100%{{{P(822,0)};opacity:0}}}}
.x{{{P(470,1)};animation:x 7s infinite}}@keyframes x{{0%,8%{{{P(314,1)};opacity:0;animation-timing-function:ease-in}}12%{{{P(314,1)};opacity:1;animation-timing-function:ease-in}}34%{{{P(544,1)};animation-timing-function:ease-out}}46%{{{P(452,1)}}}52%,90%{{{P(470,1)};opacity:1}}96%,100%{{{P(470,1)};opacity:0}}}}
.q{{{P(822,2)};animation:q 7s ease-in-out infinite}}@keyframes q{{0%,14%{{{P(314,2)};opacity:0}}18%{{{P(314,2)};opacity:1}}40%,62%{{{P(536,2)}}}80%,90%{{{P(822,2)};opacity:1}}96%,100%{{{P(822,2)};opacity:0}}}}
.t{{animation:7s infinite}}.at{{animation-name:at}}.xt{{animation-name:xt}}.qt{{animation-name:qt}}
@keyframes at{{0%,34%{{opacity:0}}38%,90%{{opacity:1}}96%,100%{{opacity:0}}}}
@keyframes xt{{0%,33%{{opacity:0}}35%,90%{{opacity:1}}96%,100%{{opacity:0}}}}
@keyframes qt{{0%,74%{{opacity:0}}79%,90%{{opacity:1}}96%,100%{{opacity:0}}}}
.hit{{opacity:0;animation:hit 7s infinite}}@keyframes hit{{0%,33%{{opacity:0}}34%{{opacity:1}}48%,100%{{opacity:0}}}}
.boom{{opacity:0;transform-origin:{X}px 118px;animation:boom 7s ease-out infinite}}@keyframes boom{{0%,33.9%{{opacity:0;transform:scale(1)}}34%{{opacity:1;transform:scale(1)}}48%,100%{{opacity:0;transform:scale(4)}}}}"""
    save("meridian.svg", W, H, "Meridian: an allowed payment passes the line, an attack bounces off it", css, "".join(b))

# ---------- SkillSetu: a bridge built week by week ----------
def skillsetu():
    W, H, T = 864, 236, 11
    x0, x1, deck = 340, 780, 160
    b = [text("SkillSetu", 28, 62, 40, TEXT, "x"),
         text("A bridge from where a", 28, 98, 19, MUTED), text("student is to the career", 28, 122, 19, MUTED),
         text("they want", 28, 146, 19, MUTED), text("Gemini  Next.js", 28, 206, 15, SKY, "c"),
         f'<path d="M290 {H}V{deck+5}H{x0}L{x0+14} {H}Z" fill="{EDGE}"/><path d="M{W} {H}V{deck+5}H{x1}L{x1-14} {H}Z" fill="{EDGE}"/>']
    n, step = 12, (x1-x0)/12
    arch = lambda x: deck - 104*(1-((x-(x0+x1)/2)/((x1-x0)/2))**2)
    A = f"M{x0} {deck}Q{(x0+x1)/2} {deck-208} {x1} {deck}"
    b.append(f'<path d="{A}" fill="none" stroke="{SKY}" stroke-width="5" pathLength="100" class="arch"/>')
    at = lambda i: 5 + i*3.8
    for i in range(n):
        x = x0 + i*step
        b.append(f'<g class="s s{i}"><rect x="{x+1.5:.1f}" y="{deck}" width="{step-3:.1f}" height="9" rx="2" fill="{TEXT}"/>'
                 + (f'<path d="M{x:.1f} {deck}V{arch(x):.1f}" stroke="{SKY}" stroke-width="2"/>' if i else "") + "</g>")
    for i, lab in ((2, "week 3"), (5, "week 6"), (8, "week 9")):
        b.append(text(lab, x0+(i+.5)*step, deck+34, 14, MUTED, "c", "middle", f'class="s s{i}"'))
    b += [text("today", 296, deck+30, 16, TEXT, "b"), text("career", W-24, deck+30, 16, TEXT, "b", "end"),
          f'<g class="flag"><path d="M822 {deck+5}V{deck-46}" stroke="{TEXT}" stroke-width="3"/><path d="M822 {deck-46}l26 9l-26 9z" fill="{AMBER}"/></g>',
          f'<g class="walk"><circle r="8" fill="{AMBER}"/></g>']
    css = f"""
.arch{{stroke-dasharray:100;animation:arch {T}s ease-in-out infinite}}@keyframes arch{{0%{{stroke-dashoffset:100;opacity:1}}50%,92%{{stroke-dashoffset:0;opacity:1}}97%,100%{{stroke-dashoffset:0;opacity:0}}}}
.s{{animation:{T}s ease-out infinite}}
.walk{{transform:translate(806px,{deck-5}px);animation:walk {T}s infinite}}
@keyframes walk{{0%,14%{{animation-timing-function:linear;transform:translate(312px,{deck-5}px);opacity:1}}66%{{transform:translate(790px,{deck-5}px)}}69%,92%{{transform:translate(806px,{deck-5}px);opacity:1}}97%,100%{{transform:translate(806px,{deck-5}px);opacity:0}}}}
.flag{{transform-origin:822px {deck+5}px;animation:flag {T}s ease-out infinite}}@keyframes flag{{0%,67%{{transform:scaleY(0)}}71%{{transform:scaleY(1.15)}}74%,92%{{transform:none;opacity:1}}97%,100%{{opacity:0}}}}"""
    css += "".join(f".s{i}{{animation-name:s{i}}}@keyframes s{i}{{0%,{at(i):.1f}%{{opacity:0;transform:translateY(-14px)}}"
                   f"{at(i)+4:.1f}%,92%{{opacity:1;transform:none}}97%,100%{{opacity:0;transform:none}}}}" for i in range(n))
    save("skillsetu.svg", W, H, "SkillSetu: a bridge is built week by week and a student walks across", css, "".join(b))

# ---------- Parking: the project's own map and BFS ----------
def parking():
    LAYOUT = ["#CCCCCCCCCC#", "ERRRRRRRRRRR", "#CCCCCCCCCCR", "#BBBBBBBBBBR", "XRRRRRRRRRRR", "#CCCCCCCCCC#"]
    W, H, S, ox, oy, T = 424, 300, 31, 26, 92, 8
    b = [text("Smart Parking", 26, 46, 28, TEXT, "x"), text("Nearest free slot, shortest route", 26, 72, 16, MUTED)]
    slot = (7, 5); rnd = random.Random(4)
    cx = lambda c: ox+c*S+S/2; cy = lambda r: oy+r*S+S/2
    b.append(f'<rect x="{ox}" y="{oy}" width="{12*S}" height="{6*S}" rx="6" fill="{PANEL}"/>')
    for r, row in enumerate(LAYOUT):
        for c, v in enumerate(row):
            if v in "CB":
                # everything nearer than the target slot is already taken
                taken = (r in (0, 2)) or (r == 3 and rnd.random() < .5) or (r == 5 and c > 7)
                f = EDGE if (c, r) != slot and taken else "none"
                b.append(f'<rect x="{ox+c*S+3}" y="{oy+r*S+3}" width="{S-6}" height="{S-6}" rx="4" fill="{f}" stroke="{EDGE}" stroke-width="1.5"/>')
    roads = {(c, r) for r, row in enumerate(LAYOUT) for c, v in enumerate(row) if v in "ERX"} | {slot}
    _, prev = bfs((0, 1), roads)
    pts = [(cx(c), cy(r)) for c, r in route(prev, slot)]; D = poly(pts); L = length(pts)
    sx, sy = ox+slot[0]*S+3, oy+slot[1]*S+3
    b += [f'<rect x="{sx}" y="{sy}" width="{S-6}" height="{S-6}" rx="4" fill="{MINT}" class="g"/>',
          f'<path d="{D}" fill="none" stroke="{MINT}" stroke-width="3" stroke-linejoin="round" class="r"/>',
          f'<g class="v"><rect x="-10" y="-6.5" width="20" height="13" rx="4" fill="#fff"/><rect x="2" y="-4.5" width="4" height="9" rx="1" fill="{BG}"/></g>']
    css = f"""
.r{{stroke-dasharray:{L:.0f};animation:r {T}s ease-in-out infinite}}@keyframes r{{0%,3%{{stroke-dashoffset:{L:.0f};opacity:1}}25%,88%{{stroke-dashoffset:0;opacity:1}}94%,100%{{stroke-dashoffset:0;opacity:0}}}}
.g{{opacity:.45;animation:g {T}s infinite}}@keyframes g{{0%,22%{{opacity:.1}}26%{{opacity:1}}32%{{opacity:.3}}38%,90%{{opacity:.6}}96%,100%{{opacity:.1}}}}
.v{{offset-path:path('{D}');offset-distance:100%;animation:v {T}s cubic-bezier(.45,0,.35,1) infinite}}@keyframes v{{0%,26%{{offset-distance:0%;opacity:1}}78%,90%{{offset-distance:100%;opacity:1}}95%{{offset-distance:100%;opacity:0}}96%{{offset-distance:0%;opacity:0}}100%{{offset-distance:0%;opacity:1}}}}"""
    save("parking.svg", W, H, "Smart Parking: a car follows the shortest route to a free slot", css, "".join(b))

# ---------- Supply planning: catch the shortage, fix it ----------
def supply():
    W, H, T = 424, 300, 8
    b = [text("Supply Planning", 26, 46, 28, TEXT, "x"), text("Spots shortages weeks ahead", 26, 72, 16, MUTED)]
    x0, x1, base, safe = 26, 398, 262, 204
    bal = [150, 134, 146, 132, 150, 168, 182, 204, 226, 244, 236]
    fix = [226, 168, 142, 156]; dx = (x1-x0)/12
    A = [(x0+i*dx, y) for i, y in enumerate(bal[:9])]
    bad = A[-1:] + [(x0+9*dx, 242), (x0+10*dx, 250), (x0+11*dx, 254), (x1, 256)]
    good = A[-2:-1] + [(x0+8*dx, 172), (x0+9*dx, 146), (x0+10*dx, 158), (x0+11*dx, 138), (x1, 148)]
    b += [f'<rect x="{x0}" y="{safe}" width="{x1-x0}" height="{base-safe}" fill="{CORAL}" opacity=".12"/>',
          f'<path d="M{x0} {base}H{x1}" stroke="{EDGE}" stroke-width="2"/>',
          f'<path d="M{x0} {safe}H{x1}" stroke="{CORAL}" stroke-width="2" stroke-dasharray="6 5"/>',
          text("safety stock", x0+6, safe+20, 14, CORAL, "c"),
          f'<path d="{poly(A)}" pathLength="100" class="a" fill="none" stroke="{TEXT}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>',
          f'<path d="{poly(bad)}" pathLength="100" class="b" fill="none" stroke="{CORAL}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>',
          f'<path d="{poly(good)}" pathLength="100" class="d" fill="none" stroke="{MINT}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>',
          f'<circle cx="{A[7][0]:.1f}" cy="{A[7][1]}" r="7" fill="{BG}" stroke="{AMBER}" stroke-width="4" class="k"/>',
          text("expedite order", A[7][0]+14, 122, 14, MINT, "c", "start", 'class="e"')]
    css = f"""
.a,.b,.d{{stroke-dasharray:100 200}}
.a{{animation:a {T}s linear infinite}}@keyframes a{{0%{{stroke-dashoffset:100;opacity:1}}30%,92%{{stroke-dashoffset:0;opacity:1}}97%,100%{{stroke-dashoffset:0;opacity:0}}}}
.b{{opacity:.35;animation:b {T}s linear infinite}}@keyframes b{{0%,30%{{stroke-dashoffset:101;opacity:1}}42%,54%{{stroke-dashoffset:0;opacity:1}}60%,92%{{stroke-dashoffset:0;opacity:.35}}97%,100%{{stroke-dashoffset:0;opacity:0}}}}
.k{{transform-origin:{A[7][0]:.1f}px {A[7][1]}px;animation:k {T}s ease-out infinite}}@keyframes k{{0%,42%{{transform:scale(0)}}46%{{transform:scale(1.7)}}51%,92%{{transform:none;opacity:1}}97%,100%{{opacity:0}}}}
.d{{animation:d {T}s ease-out infinite}}@keyframes d{{0%,54%{{stroke-dashoffset:101;opacity:1}}72%,92%{{stroke-dashoffset:0;opacity:1}}97%,100%{{stroke-dashoffset:0;opacity:0}}}}
.e{{animation:e {T}s infinite}}@keyframes e{{0%,54%{{opacity:0}}60%,92%{{opacity:1}}97%,100%{{opacity:0}}}}"""
    save("supply.svg", W, H, "Supply Planning: projected stock dips below safety stock, then an order fixes it", css, "".join(b))

# ---------- stack as a metro map ----------
def stack():
    W, H = 864, 424
    TR = 206
    trunk = [("TypeScript", 316), ("Next.js", 430), ("React", 530), ("Tailwind", 630)]
    lines = {
        "Meridian": (AMBER, [(40,128),(196,128),(268,TR-5),(652,TR-5),(728,128),(824,128)]),
        "SkillSetu": (SKY, [(40,286),(196,286),(268,TR+5),(652,TR+5),(728,286),(824,286)]),
        "Supply Planning": (CORAL, [(200,58),(824,58)]),
        "Smart Parking": (MINT, [(200,362),(630,362)]),
    }
    b, css = [], ""
    for x in (316, 630):  # walking transfers between related stations
        b.append(f'<path d="M{x} 226V350" stroke="{MUTED}" stroke-width="3" stroke-dasharray="1 8" stroke-linecap="round"/>')
    for i, (n, (col, pts)) in enumerate(lines.items()):
        D = poly(pts); dur = 9 + i*2
        b.append(f'<path d="{D}" fill="none" stroke="{col}" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" pathLength="100" class="ln" style="animation-delay:{i*.25}s"/>')
        css += (f".t{i}{{offset-path:path('{D}');offset-distance:{18+i*17}%;animation:go {dur}s ease-in-out {-i*2.3}s infinite alternate}}")
    def st(n, x, y, col, up=True):
        b.append(f'<circle cx="{x}" cy="{y}" r="7.5" fill="{BG}" stroke="{TEXT}" stroke-width="3.5"/>')
        b.append(text(n, x, y-19 if up else y+31, 16, TEXT, "m", "middle"))
    for n, x in trunk:
        b.append(f'<rect x="{x-8}" y="{TR-14}" width="16" height="28" rx="8" fill="{BG}" stroke="{TEXT}" stroke-width="3.5"/>')
        b.append(text(n, x, TR-25, 16, TEXT, "b", "middle"))
    for n, x in (("Rust", 60), ("NEAR", 166)): st(n, x, 128, AMBER, False)
    st("OpenAI SDK", 772, 128, AMBER, False)
    for n, x in (("Gemini", 66), ("Zod", 166)): st(n, x, 286, SKY, True)
    for n, x in (("Motion", 738), ("Recharts", 808)): st(n, x, 286, SKY, False)
    for n, x in (("Python", 316), ("NumPy", 440), ("pandas", 564), ("PyArrow", 688), ("pytest", 806)): st(n, x, 58, CORAL, False)
    for n, x in (("JavaScript", 316), ("HTML", 473), ("CSS", 630)): st(n, x, 362, MINT, False)
    def pill(n, x, y, col, ):
        w = width(n, 16, "b") + 24
        b.append(f'<rect x="{x}" y="{y-15}" width="{w:.1f}" height="28" rx="6" fill="{col}"/>'); b.append(text(n, x+12, y+5, 16, BG, "b"))
    pill("Meridian", 28, 88, AMBER); pill("SkillSetu", 28, 330, SKY)
    pill("Supply Planning", 134, 58, CORAL); pill("Smart Parking", 150, 362, MINT)
    for i in range(4):
        b.append(f'<g class="t{i}"><rect x="-17" y="-6.5" width="34" height="13" rx="5" fill="#fff"/><path d="M-10 0h4M-2 0h4M6 0h4" stroke="{BG}" stroke-width="4"/></g>')
    css += """.ln{stroke-dasharray:100;animation:ln 2.2s ease-in-out both}@keyframes ln{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}
@keyframes go{0%,4%{offset-distance:0%}96%,100%{offset-distance:100%}}"""
    save("stack.svg", W, H, "Metro map of the tools used in each project", css, "".join(b))

# ---------- activity ----------
def fetch():
    q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions
        weeks{contributionDays{date contributionCount}}}}
        repositories(ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false){totalCount}}}"""
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": q, "variables": {"u": USER}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": USER})
    r = json.load(urllib.request.urlopen(req, timeout=30))
    if "errors" in r: raise SystemExit(r["errors"])
    u = r["data"]["user"]; cal = u["contributionsCollection"]["contributionCalendar"]
    days = {d["date"]: d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]}
    return {"label": "contributions in the last year", "total": cal["totalContributions"],
            "repos": u["repositories"]["totalCount"], "end": max(days), "days": {k: v for k, v in days.items() if v}}

def activity(data):
    W, H, S, ox, oy, T = 864, 232, 15.4, 24, 100, 14
    days, end = data["days"], dt.date.fromisoformat(data["end"])
    first = end - dt.timedelta(days=(end.weekday()+1) % 7 + 52*7)
    top = max(days.values(), default=1)
    # longest run of consecutive active days
    best = run = 0; d = first
    while d <= end:
        run = run+1 if days.get(d.isoformat()) else 0; best = max(best, run); d += dt.timedelta(days=1)
    b, empty, act, d, month = [], [], [], first, None
    while d <= end:
        i = (d-first).days; x, y = ox+i//7*S, oy+i%7*S; v = days.get(d.isoformat(), 0)
        if i % 7 == 0 and d.month != month:
            if month is not None or d.day < 8: b.append(text(d.strftime("%b"), x, oy-9, 13, MUTED))
            month = d.month
        (act.append((x, y, v)) if v else empty.append(f"M{x:.1f} {y:.1f}h12.4v12.4h-12.4z"))
        d += dt.timedelta(days=1)
    b.append(f'<path fill="{PANEL}" d="{"".join(empty)}"/>')
    x = 24
    for n, lab, col in ((data["total"], data["label"], AMBER), (data["repos"], "public repos", SKY), (best, "day best streak", MINT)):
        b.append(text(str(n), x, 52, 36, col, "x")); x += width(str(n), 36, "x") + 9
        b.append(text(lab, x, 52, 17, TEXT)); x += width(lab, 17) + 34
    css = ""
    if act:
        pts = [(ox-20, oy+3*S+6)]
        for x, y, _ in act:
            px, py = pts[-1]; c = (x+6.2, y+6.2)
            if px != c[0] and py != c[1]: pts.append((c[0], py))
            pts.append(c)
        L = length(pts); D = poly(pts); acc = 0; at = {}
        for p, q in zip(pts, pts[1:]): acc += length([p, q]); at[q] = acc
        for x, y, v in act:
            t = at[(x+6.2, y+6.2)] / L
            col = ["#31549f", "#3f7fd0", SKY, "#c4ecff"][min(3, int(4*(v-1)/max(top, 1)))]
            b.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="12.4" height="12.4" fill="{col}" class="d" style="animation-delay:{t*T*.6:.2f}s"/>')
        b.append(f'<g class="v"><circle r="11" fill="{AMBER}" opacity=".3"/><circle r="5.5" fill="{AMBER}"/></g>')
        css = f"""
.d{{transform-box:fill-box;transform-origin:center;animation:d {T}s ease-out infinite both}}@keyframes d{{0%{{fill:{EDGE};opacity:.45;transform:none}}2%{{fill:{AMBER};opacity:1;transform:scale(1.7)}}7%,60%{{opacity:1;transform:none}}100%{{opacity:1}}}}
.v{{offset-path:path('{D}');offset-rotate:0deg;offset-distance:100%;animation:v {T}s linear infinite}}@keyframes v{{0%{{offset-distance:0%;opacity:1}}60%,90%{{offset-distance:100%;opacity:1}}96%,100%{{offset-distance:100%;opacity:0}}}}"""
    save("activity.svg", W, H, f'{data["total"]} {data["label"]}', css, "".join(b))

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True); store = ROOT / "scripts/activity.json"
    if sys.argv[1:] == ["activity"]:
        store.write_text(json.dumps(fetch(), indent=1) + "\n")
    else:
        for f in (hero, meridian, skillsetu, parking, supply, stack): f()
    activity(json.loads(store.read_text()))
