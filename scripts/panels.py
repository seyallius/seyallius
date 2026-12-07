"""Builds the profile SVGs (stdlib only).

hero.svg            terminal 1: typing intro, desk scene, about, stack
repos-header.svg    terminal title strip above the repo cards
repos/<name>.svg    one card per featured repo (the README wraps each in a link)
activity.svg        terminal 2: stats, commit rhythm, languages, snake
"""
import os
import re
from collections import Counter
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgkit import C, CW, FONT, esc, kt  # noqa: E402

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
W, PAD = 680, 32
IW = W - 2 * PAD          # inner width
CWX = 13 * CW             # glyph width at 13px
GAP = 64                  # space between sections
BOX_H = 270               # height of the snake box

# ----------------------------------------------------------------------------
# CONTENT
# ----------------------------------------------------------------------------
HERO_LINES = [
    # (segments, font size, baseline y, weight, seconds per char)
    ([("seyallius@github", C["green"]), (":", C["overlay0"]), ("~", C["blue"]), (" $ whoami", C["text"])], 13, 76, 400, 0.03),
    ([("Helleo~", C["mauve"])], 32, 124, 500, 0.07),
    ([("Systems and backend engineer · Go and Rust", C["text"])], 14, 158, 400, 0.02),
    ([("Building tools that make other developers' lives easier", C["subtext0"])], 13, 184, 400, 0.015),
    ([("# Benkyou wa tanoshii!", C["overlay0"])], 12, 210, 400, 0.025),
]
ABOUT = [
    ("role", "Go backend engineer. Scalable systems that don't fall over."),
    ("obsessed", "Rust: systems, CLI tools, memory safety and speed."),
    ("origin", "3+ years of Java and Spring Boot microservices."),
    ("creed", "Simplicity, concurrency and performance are not trade-offs."),
    ("routine", "4 AM to 7 AM is project time. Most days."),
]
SKILLS = [
    ("languages", ["go", "rust", "java"]),
    ("frameworks", ["gin", "beego", "fiber", "actix", "spring"]),
    ("infra", ["docker", "git", "actions", "linux"]),
    ("data", ["postgres", "redis", "kafka", "mongodb"]),
]
LANG_COLORS = {
    "Go": C["sapphire"], "Rust": C["peach"], "Java": C["red"], "TypeScript": C["blue"],
    "JavaScript": C["yellow"], "Python": C["green"], "Shell": C["teal"], "CSS": C["mauve"],
    "HTML": C["pink"], "Just": C["overlay0"],
}
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
def fade(base):
    return f'<animate attributeName="opacity" from="0" to="1" dur="0.5s" begin="{base:.2f}s" fill="freeze"/>'


def txt(x, y, s, fill, size=13, weight=400, anchor=None):
    a = f' text-anchor="{anchor}"' if anchor else ""
    w = f' font-weight="{weight}"' if weight != 400 else ""
    return f'<text x="{x}" y="{y}" font-size="{size}"{w}{a} fill="{fill}" xml:space="preserve">{esc(s)}</text>'


def prompt(y, cmd, comment="", x=PAD, base=0.3):
    s = (f'<text x="{x}" y="{y}" font-size="13" fill="{C["text"]}" opacity="0" xml:space="preserve">'
         f'<tspan fill="{C["green"]}">$</tspan> {esc(cmd)}')
    if comment:
        s += f'  <tspan fill="{C["overlay0"]}">{esc(comment)}</tspan>'
    return s + fade(base) + "</text>"


def pct(n, total):
    return 0 if not total else n / total * 100


def wrap(s, width, lines=None):
    words, out, cur = [], [], ""
    for w in " ".join((s or "").split()).split(" "):  # hard-split words longer than a line
        words += [w[i:i + width] for i in range(0, len(w), width)] or [w]
    for w in words:
        if not w:
            continue
        if len(cur) + len(w) + (1 if cur else 0) <= width:
            cur = f"{cur} {w}" if cur else w
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    if lines and len(out) > lines:
        last = out[lines - 1]
        while len(last) > width - 1:
            last = last.rsplit(" ", 1)[0]
        out = out[: lines - 1] + [last.rstrip(" ,.:;-") + "…"]
    return out


def chrome(title, h):
    return (
        f'<rect width="{W}" height="{h}" fill="{C["base"]}"/>'
        f'<rect width="{W}" height="30" fill="{C["mantle"]}"/>'
        f'<rect y="30" width="{W}" height="1" fill="{C["surface0"]}"/>'
        f'<circle cx="20" cy="15" r="5.5" fill="{C["red"]}"/><circle cx="39" cy="15" r="5.5" fill="{C["yellow"]}"/>'
        f'<circle cx="58" cy="15" r="5.5" fill="{C["green"]}"/>'
        f'<text x="{W / 2:g}" y="19.5" text-anchor="middle" font-size="12" fill="{C["overlay0"]}">{esc(title)}</text>'
    )


def window(title, desc, h, body, defs=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" font-family="{FONT}">'
        f"<title>{esc(title)}</title><desc>{esc(desc)}</desc>"
        f'<defs><clipPath id="win"><rect width="{W}" height="{h}" rx="10"/></clipPath>{defs}</defs>'
        f'<g clip-path="url(#win)">{chrome(title, h)}{body}</g>'
        f'<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="10" fill="none" stroke="{C["surface0"]}"/></svg>'
    )


def inset(x, y, w, h, fill=None):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill or C["mantle"]}" stroke="{C["surface0"]}"/>'


def blink(x, y):
    return (f'<rect x="{x:.1f}" y="{y - 12}" width="8" height="16" fill="{C["mauve"]}">'
            '<animate attributeName="opacity" values="1;0" keyTimes="0;.5" calcMode="discrete" dur="1.1s" repeatCount="indefinite"/></rect>')


# ----------------------------------------------------------------------------
# terminal 1
# ----------------------------------------------------------------------------
def typing(y0):
    """Types the intro once (fill=freeze), starting at baseline y0, then leaves a blinking cursor."""
    t, plan, off = 0.4, [], y0 - HERO_LINES[0][2]
    for segs, size, y, weight, dtc in HERO_LINES:
        n = sum(len(s) for s, _ in segs)
        plan.append(dict(segs=segs, size=size, y=y + off, weight=weight, dt=dtc, n=n, start=t))
        t += n * dtc + 0.25
    D = round(t, 2)
    clips, texts, ev = [], [], []
    f = plan[0]
    ev.append((0.0, PAD, f["y"] - round(f["size"] * 0.8), round(f["size"] * 0.95), round(CW * f["size"], 1)))
    for i, L in enumerate(plan):
        cw = CW * L["size"]
        times = [0.0] + [(L["start"] + k * L["dt"]) / D for k in range(L["n"])] + [1.0]
        widths = [0.0] + [round((k + 1) * cw, 1) for k in range(L["n"])] + [round(L["n"] * cw, 1)]
        clips.append(
            f'<clipPath id="h{i}"><rect x="{PAD}" y="{L["y"] - L["size"]}" width="0" height="{round(L["size"] * 1.5)}">'
            f'<animate attributeName="width" calcMode="discrete" dur="{D}s" fill="freeze" '
            f'keyTimes="{kt(times)}" values="{";".join(str(w) for w in widths)}"/></rect></clipPath>'
        )
        tsp = "".join(f'<tspan fill="{col}">{esc(s)}</tspan>' for s, col in L["segs"])
        wt = f' font-weight="{L["weight"]}"' if L["weight"] != 400 else ""
        texts.append(
            f'<text x="{PAD}" y="{L["y"]}" font-size="{L["size"]}"{wt} xml:space="preserve" '
            f'textLength="{round(L["n"] * cw, 1)}" lengthAdjust="spacing" clip-path="url(#h{i})">{tsp}</text>'
        )
        top, h, w = L["y"] - round(L["size"] * 0.8), round(L["size"] * 0.95), round(cw, 1)
        for k in range(L["n"]):
            ev.append(((L["start"] + k * L["dt"]) / D, round(PAD + (k + 1) * cw, 1), top, h, w))
    keys = kt([e[0] for e in ev] + [1.0])

    def vals(idx):
        return ";".join(str(e[idx]) for e in ev) + ";" + str(ev[-1][idx])

    cursor = (
        f'<rect x="{PAD}" y="{ev[0][2]}" width="{ev[0][4]}" height="{ev[0][3]}" fill="{C["mauve"]}">'
        + "".join(
            f'<animate attributeName="{a}" calcMode="discrete" dur="{D}s" fill="freeze" keyTimes="{keys}" values="{vals(i)}"/>'
            for a, i in (("x", 1), ("y", 2), ("height", 3), ("width", 4))
        )
        + '<animate attributeName="opacity" values="1;0" keyTimes="0;.5" calcMode="discrete" dur="1.1s" repeatCount="indefinite"/></rect>'
    )
    return "".join(texts) + cursor, "".join(clips), plan[-1]["y"]


def desk(y):
    src = open(os.path.join(ASSETS, "desk-scene.svg"), encoding="utf-8").read()
    inner = src[src.index("<defs>"): src.rindex("</svg>")]
    inner = re.sub(r'<rect width="680" height="28" fill="#181825"/>\n?', "", inner)
    inner = re.sub(r'<circle cx="18" cy="14"[^\n]*\n', "", inner)
    inner = re.sub(r'<text x="340" y="18"[^\n]*desk\.svg</text>\n?', "", inner)
    inner = inner.replace('<rect width="680" height="320" rx="8"/>', '<rect width="680" height="320"/>')
    for i in ("pc", "wc", "sc", "wp", "fl", "kp", "rp", "code"):
        inner = (inner.replace(f'id="{i}"', f'id="d-{i}"').replace(f"url(#{i})", f"url(#d-{i})")
                 .replace(f'href="#{i}"', f'href="#d-{i}"'))
    sy = y
    sh = round(IW * 292 / 680, 1)
    clip = f'<clipPath id="scene"><rect x="{PAD}" y="{sy}" width="{IW}" height="{sh}" rx="8"/></clipPath>'
    body = (f'<g clip-path="url(#scene)"><svg x="{PAD}" y="{sy}" width="{IW}" height="{sh}" viewBox="0 28 680 292">{inner}</svg></g>'
            + f'<rect x="{PAD}" y="{sy}" width="{IW}" height="{sh}" rx="8" fill="none" stroke="{C["surface0"]}"/>')
    return body, clip, sy + sh


def about(y):
    out = [prompt(y, "cat about.md", base=0.5)]
    col = PAD + 11 * CWX
    for i, (k, v) in enumerate(ABOUT):
        yy = y + 36 + i * 28
        out.append(f'<g opacity="0">{txt(PAD, yy, k, C["blue"])}{txt(round(col, 1), yy, v, C["text"])}{fade(0.6 + i * 0.1)}</g>')
    return "".join(out), "", y + 36 + (len(ABOUT) - 1) * 28


def stack(y):
    out = [prompt(y, "cat stack.toml", base=0.6)]
    toks, t = [], 0.6
    for r, (key, items) in enumerate(SKILLS):
        yy = y + 36 + r * 30
        toks.append((PAD, yy, key, C["blue"], t))
        x = PAD + 12 * CWX
        toks.append((x, yy, "= [", C["overlay0"], t + 0.1))
        x += 3 * CWX
        for j, it in enumerate(items):
            t += 0.18
            s = f'"{it}"'
            toks.append((x, yy, s, C["green"], t))
            x += len(s) * CWX
            if j < len(items) - 1:
                toks.append((x, yy, ", ", C["overlay0"], t))
                x += 2 * CWX
        toks.append((x, yy, "]", C["overlay0"], t))
        t += 0.3
    D = round(t + 6.0, 2)
    for x, yy, s, col, ta in toks:
        out.append(
            f'<text x="{round(x, 1)}" y="{yy}" font-size="13" fill="{col}" opacity="0" xml:space="preserve" '
            f'textLength="{round(len(s) * CWX, 1)}" lengthAdjust="spacing">{esc(s)}'
            f'<animate attributeName="opacity" calcMode="discrete" dur="{D}s" repeatCount="indefinite" '
            f'keyTimes="0;{ta / D:.4f};1" values="0;1;1"/></text>'
        )
    return "".join(out), "", y + 36 + (len(SKILLS) - 1) * 30


def hero_svg():
    parts, defs = [], []
    s, df, y = desk(30 + PAD)
    parts.append(s)
    defs.append(df)
    s, df, y = typing(y + GAP + 14)
    parts.append(s)
    defs.append(df)
    for fn in (about, stack):
        s, df, y = fn(y + GAP)
        parts.append(s)
        defs.append(df)
    h = round(y + 44)
    return window("seyallius — zsh", "A pixel-art animation of a developer coding from 4 AM until sunrise, a typed intro, about me and my tech stack.",
                  h, "".join(parts), "".join(defs))


# ----------------------------------------------------------------------------
# repo cards
# ----------------------------------------------------------------------------
CARD_W, CARD_H = 222, 148


def repos_header_svg(n):
    h = 74
    body = prompt(58, "ls ~/repos --featured", f"# {n} repos · click a card to open it", base=0.1)
    return window("~/repos — zsh", "Featured repositories.", h, body)


DESC_CHARS = 25  # characters per description line on a card


def desc_lines(r):
    return wrap(r.get("desc") or "no description yet", DESC_CHARS)


def card_height(n_lines):
    return 120 + (max(n_lines, 1) - 1) * 18


def repo_card_svg(r, n_lines=None):
    """n_lines: lines to reserve, so every card in a row shares one height."""
    lang = r.get("lang")
    col = LANG_COLORS.get(lang, C["overlay0"])
    lines = desc_lines(r)
    CARD_H = card_height(max(n_lines or 0, len(lines)))
    desc = "".join(txt(18, 58 + i * 18, ln, C["subtext0"], 12) for i, ln in enumerate(lines))
    meta, x = [], 18
    if lang:
        meta.append(f'<circle cx="{x + 4}" cy="{CARD_H - 23}" r="4.5" fill="{col}"/>{txt(x + 14, CARD_H - 19, lang.lower(), C["text"], 12)}')
        x += 14 + len(lang) * 7.2 + 14
    meta.append(txt(round(x, 1), CARD_H - 19, f"★ {r.get('stars', 0)}", C["yellow"], 12))
    name = r["name"] if len(r["name"]) <= 17 else r["name"][:16] + "…"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {CARD_W} {CARD_H}" width="{CARD_W}" height="{CARD_H}" role="img" font-family="{FONT}">'
        f"<title>{esc(r['name'])}</title><desc>{esc(r.get('desc') or '')}</desc>"
        f'<defs><clipPath id="c"><rect width="{CARD_W}" height="{CARD_H}" rx="10"/></clipPath></defs>'
        f'<g clip-path="url(#c)"><rect width="{CARD_W}" height="{CARD_H}" fill="{C["base"]}"/>'
        f'<rect width="{CARD_W}" height="3" fill="{col}"/></g>'
        f'<rect x=".5" y=".5" width="{CARD_W - 1}" height="{CARD_H - 1}" rx="10" fill="none" stroke="{C["surface0"]}"/>'
        f'<text x="18" y="32" font-size="14" font-weight="600" fill="{C["mauve"]}"><tspan fill="{C["overlay0"]}" font-weight="400">~/</tspan>{esc(name)}</text>'
        f'{desc}<rect x="18" y="{CARD_H - 40}" width="{CARD_W - 36}" height="1" fill="{C["surface0"]}"/>{"".join(meta)}'
        f'{txt(CARD_W - 18, CARD_H - 19, "open ↗", C["overlay0"], 11, anchor="end")}</svg>'
    )


# ----------------------------------------------------------------------------
# terminal 2
# ----------------------------------------------------------------------------
def stats(y, d):
    tiles = [("repos", d["repos"], C["mauve"]), ("stars", d["stars"], C["yellow"]),
             ("followers", d["user"].get("followers", 0), C["blue"]),
             ("commits", d["commits"], C["peach"]), ("pull requests", d["prs"], C["green"])]
    gap, top, th = 12, y + 22, 78
    tw = (IW - 4 * gap) / 5
    out = [prompt(y, f"gh api users/{d['login']} --summary", base=0.2)]
    for i, (label, val, col) in enumerate(tiles):
        x = PAD + i * (tw + gap)
        v = "n/a" if val is None else f"{val:,}"
        out.append(
            f'<g opacity="0">{inset(round(x, 1), top, round(tw, 1), th)}'
            f'<text x="{x + tw / 2:.1f}" y="{top + 40}" text-anchor="middle" font-size="24" font-weight="600" fill="{col}">{v}</text>'
            f'<text x="{x + tw / 2:.1f}" y="{top + 61}" text-anchor="middle" font-size="12" fill="{C["subtext0"]}">{esc(label)}</text>{fade(0.3 + i * 0.12)}</g>'
        )
    return "".join(out), top + th


def bar_row(x, y, label, color, value_px, track, value_text, i, lw=76):
    return (
        f'<g opacity="0">{fade(0.5 + i * 0.1)}'
        f'{txt(x, y, label, C["subtext0"], 12)}'
        f'<rect x="{x + lw}" y="{y - 11}" width="{track}" height="12" rx="3" fill="{C["surface0"]}"/>'
        f'<rect x="{x + lw}" y="{y - 11}" width="0" height="12" rx="3" fill="{color}">'
        f'<animate attributeName="width" from="0" to="{value_px:.0f}" dur="1.2s" begin="{0.6 + i * 0.12:.2f}s" fill="freeze"/></rect>'
        f'{txt(x + lw + track + 10, y, value_text, C["text"], 12)}</g>'
    )


def insights(y, d):
    total, track = d["commits"], 128
    buckets = [
        ("morning", C["yellow"], sum(d["hours"][h] for h in range(6, 12))),
        ("daytime", C["peach"], sum(d["hours"][h] for h in range(12, 18))),
        ("evening", C["mauve"], sum(d["hours"][h] for h in range(18, 24))),
        ("night", C["blue"], sum(d["hours"][h] for h in range(0, 6))),
    ]
    top = max((b[2] for b in buckets), default=1) or 1
    xl, xr, step = PAD, 362, 32
    out = [prompt(y, "commits --by-hour", x=xl, base=0.4), prompt(y, "repos --by-lang", x=xr, base=0.4)]
    for i, (label, col, n) in enumerate(buckets):
        out.append(bar_row(xl, y + 40 + i * step, label, col, track * n / top, track, f"{pct(n, total):.1f}%", i))
    langs = d["langs"].most_common(4)
    ltop = max((n for _, n in langs), default=1)
    for i, (lang, n) in enumerate(langs):
        out.append(bar_row(xr, y + 40 + i * step, lang.lower(), LANG_COLORS.get(lang, C["overlay0"]),
                           track * n / ltop, track, f"{n} repos" if n != 1 else "1 repo", i))
    peak = max(range(7), key=lambda k: d["days"][k]) if d["days"] else 0
    fy = y + 40 + 4 * step + 4
    out.append(txt(xl, fy, f"# peak day: {DAYS[peak].lower()}", C["overlay0"], 12))
    out.append(txt(xr, fy, f"# across {d['repos']} repositories", C["overlay0"], 12))
    out.append(f'<rect x="340" y="{y + 20}" width="1" height="{fy - y - 26}" fill="{C["surface0"]}"/>')
    return "".join(out), fy


def tiles(y, cmd, comment, items, base=0.3, cols=None):
    cols = cols or len(items)
    gap, top0, th = 12, y + 22, 78
    tw = (IW - (cols - 1) * gap) / cols
    out = [prompt(y, cmd, comment, base=base)]
    for i, (label, val, col) in enumerate(items):
        x = PAD + (i % cols) * (tw + gap)
        top = top0 + (i // cols) * (th + gap)
        out.append(
            f'<g opacity="0">{inset(round(x, 1), top, round(tw, 1), th)}'
            f'<text x="{x + tw / 2:.1f}" y="{top + 40}" text-anchor="middle" font-size="22" font-weight="600" fill="{col}">{esc(val)}</text>'
            f'<text x="{x + tw / 2:.1f}" y="{top + 61}" text-anchor="middle" font-size="12" fill="{C["subtext0"]}">{esc(label)}</text>{fade(base + 0.1 + i * 0.12)}</g>'
        )
    return "".join(out), top0 + ((len(items) - 1) // cols + 1) * (th + gap) - gap


def year(y, d):
    k = d.get("contrib")
    if not k or "year_total" not in k:
        return "", y - GAP
    date, n = k["best_day"]
    best = dt_label(date)
    return tiles(y, "git log --stat", "# since day one, and the last 365 days", [
        ("contributions, all time", f"{k['total']:,}", C["pink"]),
        ("contributions, last year", f"{k['year_total']:,}", C["peach"]),
        ("active days", f"{k['active_days']}", C["green"]),
        ("current streak", f"{k['day_streak']}d", C["mauve"]),
        ("longest streak", f"{k['longest_day_streak']}d", C["blue"]),
        (f"best day · {best}", f"{n}", C["yellow"]),
    ], base=0.4, cols=3)


def dt_label(iso):
    m = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
    y_, mo, da = iso.split("-")
    return f"{m[int(mo) - 1]} {int(da)}"


TYPE_COLORS = {"feat": C["green"], "fix": C["red"], "refactor": C["mauve"], "docs": C["blue"], "chore": C["overlay0"],
               "test": C["yellow"], "perf": C["peach"], "ci": C["teal"], "build": C["sapphire"], "style": C["pink"], "other": C["surface2"]}


def repos_and_types(y, d):
    per_repo = (d.get("per_repo") or Counter()).most_common(5)
    types = (d.get("types") or Counter())
    if not per_repo:
        return "", y - GAP
    xl, xr, step, track, lw = PAD, 362, 32, 104, 96
    out = [prompt(y, "top --repos", "# by my commits", x=xl, base=0.5), prompt(y, "git log --types", x=xr, base=0.5)]
    rmax = per_repo[0][1] or 1
    pal = [C["mauve"], C["blue"], C["teal"], C["green"], C["yellow"]]
    for i, (name, n) in enumerate(per_repo):
        label = name if len(name) <= 12 else name[:11] + "…"
        out.append(bar_row(xl, y + 40 + i * step, label, pal[i], track * n / rmax, track, f"{n:,}", i, lw))
    tot = sum(types.values()) or 1
    top_t = [t for t in types.most_common() if t[0] != "other"][:4] + ([("other", types["other"])] if types.get("other") else [])
    tmax = max((n for _, n in top_t), default=1) or 1
    for i, (t, n) in enumerate(top_t):
        out.append(bar_row(xr, y + 40 + i * step, t, TYPE_COLORS.get(t, C["overlay0"]), track * n / tmax, track, f"{pct(n, tot):.0f}%", i, lw - 20))
    rows = max(len(per_repo), len(top_t))
    fy = y + 40 + rows * step + 4
    out.append(txt(xl, fy, f"# {sum(n for _, n in per_repo) * 100 // max(d['commits'], 1)}% of my commits live here", C["overlay0"], 12))
    out.append(txt(xr, fy, "# conventional-commit prefixes", C["overlay0"], 12))
    out.append(f'<rect x="340" y="{y + 20}" width="1" height="{fy - y - 26}" fill="{C["surface0"]}"/>')
    return "".join(out), fy


def snake(y, path):
    out = [prompt(y, "./snake.sh", "# eats my contribution graph, square by square", base=0.5)]
    top = y + 22
    if path and os.path.exists(path):
        raw = re.sub(r"^\s*<\?xml[^>]*\?>", "", open(path, encoding="utf-8").read())
        m = re.search(r"<svg\b[^>]*>", raw)
        minx, miny, vw, vh = [float(v) for v in re.search(r'viewBox="([\d.\s-]+)"', m.group(0)).group(1).split()]
        inner = raw[m.end(): raw.rindex("</svg>")]
        sc = min((IW - 32) / vw, (BOX_H - 32) / vh)
        aw, ah = vw * sc, vh * sc
        out.append(inset(PAD, top, IW, BOX_H))
        out.append(f'<svg x="{PAD + (IW - aw) / 2:.1f}" y="{top + (BOX_H - ah) / 2:.1f}" width="{aw:.1f}" height="{ah:.1f}" '
                   f'viewBox="{minx} {miny} {vw} {vh}">{inner}</svg>')
        return "".join(out), top + BOX_H
    out.append(inset(PAD, top, IW, BOX_H))
    out.append(txt(W / 2, top + BOX_H / 2 + 4, "the snake appears after the first workflow run", C["overlay0"], 12, anchor="middle"))
    return "".join(out), top + BOX_H


def footer(y):
    s = "$ exit  # bye-bye!"
    line = (f'<text x="{PAD}" y="{y}" font-size="13" fill="{C["text"]}" xml:space="preserve"><tspan fill="{C["green"]}">$</tspan> exit  '
            f'<tspan fill="{C["overlay0"]}"># bye-bye!</tspan></text>')
    return line + blink(PAD + len(s) * CWX + 6, y), y


def activity_svg(d, snake_path=None):
    parts, defs = [], []
    y = 70
    for fn in (lambda y: year(y, d), lambda y: insights(y, d),
               lambda y: repos_and_types(y, d), lambda y: snake(y, snake_path), footer):
        res = fn(y)
        parts.append(res[0])
        if len(res) > 2:
            defs.append(res[2])
        y = res[1] + GAP
    h = round(y - GAP + 40)
    return window("activity — zsh", "GitHub stats, the last year, commit rhythm, a punch card, top repos, commit types "
                  "and the contribution snake.", h, "".join(parts), "".join(defs))


def build_all(d, snake_path=None):
    files = {"hero.svg": hero_svg(), "repos-header.svg": repos_header_svg(len(d["featured"])),
             "activity.svg": activity_svg(d, snake_path)}
    feat = d["featured"]
    for i in range(0, len(feat), 3):  # three cards per README row
        row = feat[i:i + 3]
        n = max(len(desc_lines(r)) for r in row)
        for r in row:
            files[f"repos/{r['name']}.svg"] = repo_card_svg(r, n)
    return files
