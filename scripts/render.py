#!/usr/bin/env python3
"""
Redraws every SVG in img/ for the github.com/AlyaanKhan profile README.

Static panels come from the constants below. The three data panels come from
the GitHub GraphQL API when GH_TOKEN is set, and draw an empty state when it
is not.

    python scripts/render.py
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fonts import face_css, text_width

LOGIN = "AlyaanKhan"
SITE = "my-portfolio-ebkl.vercel.app"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "img")

# ───────────────────────────── palette ─────────────────────────────
# Flat, high contrast. Change these and every panel restyles.
INK = "#0E0E11"      # card background
SURF = "#15151A"     # tiles, buttons, chips
LINE = "#26262D"     # hairline borders
YELLOW = "#FFF500"   # the accent
TEXT = "#F1F1EC"     # headline and body
MUTED = "#9A9AA3"    # secondary text
DIM = "#63636C"      # meta text
LIVE = "#4ADE80"     # the one non yellow signal colour

RAMP = [SURF, "#4D4A0C", "#938C00", "#D6CE00", YELLOW]
W = 1280


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def tw(s, size, fam="Mono", tr=0.0):
    return text_width(s, size, fam, tracking=tr)


BASE_CSS = (
    ".d{font-family:'Display',Inter,system-ui,sans-serif;font-weight:900}"
    ".m{font-family:'Mono',ui-monospace,Menlo,Consolas,monospace;font-weight:400}"
    ".b{font-family:'Mono',ui-monospace,Menlo,Consolas,monospace;font-weight:700}"
)


def defs(extra=""):
    return ("<defs><style>" + face_css() + BASE_CSS + "</style>"
            '<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">'
            f'<circle cx="2" cy="2" r="1.1" fill="{TEXT}" opacity="0.05"/></pattern>'
            + extra + "</defs>")


def svg(w, h, body, label, extra_defs="", r=18):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{esc(label)}"><title>{esc(label)}</title>'
            f'{defs(extra_defs)}{body}</svg>\n')


def card(w, h, dots=False, r=18, fill=INK):
    out = f'<rect width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'
    if dots:
        out += f'<rect width="{w}" height="{h}" rx="{r}" fill="url(#dots)"/>'
    return out


def edge(w, h, r=18, stroke=LINE):
    return f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="{r}" fill="none" stroke="{stroke}"/>'


def title(x, y, s, size=30, fill=TEXT):
    return f'<text x="{x}" y="{y}" class="d" font-size="{size}" fill="{fill}">{esc(s)}</text>'


def meta(x, y, s, size=12, fill=DIM, anchor="end", tr=0.6):
    return (f'<text x="{x}" y="{y}" class="m" font-size="{size}" fill="{fill}" '
            f'letter-spacing="{tr}" text-anchor="{anchor}">{s}</text>')


def pill(x, y, label, size=13, accent=False, h=34, pad=18):
    w = tw(label, size, tr=0.3) + pad * 2
    stroke = YELLOW if accent else LINE
    fill = YELLOW if accent else TEXT
    return (f'<g><rect x="{x}" y="{y}" width="{w:.0f}" height="{h}" rx="{h//2}" fill="{SURF}" '
            f'stroke="{stroke}" stroke-opacity="{0.9 if accent else 1}"/>'
            f'<text x="{x + w/2:.0f}" y="{y + h/2 + 4.5:.0f}" class="m" font-size="{size}" '
            f'fill="{fill}" letter-spacing="0.3" text-anchor="middle">{esc(label)}</text></g>'), w


def write(name, content):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  {name:<20} {len(content):>8,} bytes")


# ───────────────────────────── github data ─────────────────────────────
QUERY = """
query($login:String!,$from:DateTime!,$to:DateTime!){
  user(login:$login){
    followers{totalCount}
    repositories(first:100,ownerAffiliations:OWNER,isFork:false,orderBy:{field:STARGAZERS,direction:DESC}){
      totalCount nodes{ stargazerCount primaryLanguage{name} }
    }
    contributionsCollection(from:$from,to:$to){
      totalCommitContributions totalPullRequestContributions totalIssueContributions
      contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } }
    }
  }
}"""


def empty_data():
    today = datetime.now(timezone.utc).date()
    days = [{"date": (today - timedelta(days=i)).isoformat(), "count": 0} for i in range(364, -1, -1)]
    return {"ok": False, "days": days, "total": 0, "commits": 0, "prs": 0,
            "repos": 0, "stars": 0, "followers": 0}


def fetch():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("  no GH_TOKEN, drawing empty state")
        return empty_data()
    to = datetime.now(timezone.utc)
    body = json.dumps({"query": QUERY, "variables": {
        "login": LOGIN, "from": (to - timedelta(days=364)).isoformat(), "to": to.isoformat()}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body,
                                 headers={"Authorization": f"bearer {token}",
                                          "Content-Type": "application/json",
                                          "User-Agent": f"{LOGIN}-profile"})
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            raw = json.load(r)
    except Exception as e:
        print(f"  api error: {e}, drawing empty state")
        return empty_data()
    if "errors" in raw or not raw.get("data", {}).get("user"):
        print("  api returned errors, drawing empty state")
        return empty_data()
    u = raw["data"]["user"]
    cc = u["contributionsCollection"]
    days = [{"date": d["date"], "count": d["contributionCount"]}
            for wk in cc["contributionCalendar"]["weeks"] for d in wk["contributionDays"]]
    nodes = u["repositories"]["nodes"]
    return {"ok": True, "days": days,
            "total": cc["contributionCalendar"]["totalContributions"],
            "commits": cc["totalCommitContributions"],
            "prs": cc["totalPullRequestContributions"],
            "repos": u["repositories"]["totalCount"],
            "stars": sum(n["stargazerCount"] for n in nodes),
            "followers": u["followers"]["totalCount"]}


def streaks(days):
    best = run = 0
    for d in days:
        run = run + 1 if d["count"] > 0 else 0
        best = max(best, run)
    cur = 0
    for i, d in enumerate(reversed(days)):
        if d["count"] > 0:
            cur += 1
        elif i == 0:
            continue
        else:
            break
    return cur, best


MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def best_month(days):
    b = {}
    for d in days:
        dt = datetime.fromisoformat(d["date"]).date()
        b[(dt.year, dt.month)] = b.get((dt.year, dt.month), 0) + d["count"]
    if not b or max(b.values()) == 0:
        return 0, "no data yet"
    k = max(b, key=b.get)
    return b[k], f"{MON[k[1]-1]} {k[0]}"


def best_day(days):
    top = max(days, key=lambda d: d["count"]) if days else None
    if not top or top["count"] == 0:
        return 0, "no data yet"
    dt = datetime.fromisoformat(top["date"]).date()
    return top["count"], f"{dt.day} {MON[dt.month-1]} {dt.year}"


# ═══════════════════════════════ hero ═══════════════════════════════
def draw_hero():
    h = 320
    x = 176
    size = 54
    lead, name = "Hi, I'm ", "Alyaan"
    lw = tw(lead, size, "Display")
    nw = tw(name, size, "Display")
    mx = x + lw                      # marker block starts where the lead ends
    mw = nw + 32

    sub = "AI and Machine Learning Engineer. I build the environments frontier models train on."
    pills, px = [], x
    for i, p in enumerate(["machine learning engineer", "rl environments", "ships production backends"]):
        g, pw = pill(px, 244, p, accent=(i == 0))
        pills.append(g)
        px += pw + 12

    sticker = "open to work"
    sw = tw(sticker, 14, tr=1.2) + 34
    sx, sy = W - 72 - sw, 56

    body = f'''{card(W, h, dots=True)}
  <g>
    <rect x="56" y="104" width="88" height="114" rx="14" fill="none" stroke="{TEXT}" stroke-width="3"/>
    <rect x="72" y="122" width="56" height="9" rx="3" fill="{YELLOW}"/>
    <text x="100" y="196" class="d" font-size="54" fill="{TEXT}" text-anchor="middle">A</text>
  </g>
  <text x="{x}" y="164" class="d" font-size="{size}" fill="{TEXT}">{lead.replace(" ", "&#160;")}</text>
  <rect x="{mx:.0f}" y="118" width="{mw:.0f}" height="60" rx="7" fill="{YELLOW}"/>
  <text x="{mx + 16:.0f}" y="164" class="d" font-size="{size}" fill="{INK}">{name}</text>
  <text x="{x}" y="211" class="m" font-size="15.5" fill="{MUTED}">{esc(sub)}</text>
  {''.join(pills)}
  <g transform="rotate(-5 {sx + sw/2:.0f} {sy + 23})">
    <rect x="{sx:.0f}" y="{sy}" width="{sw:.0f}" height="46" rx="8" fill="{YELLOW}"/>
    <text x="{sx + sw/2:.0f}" y="{sy + 29}" class="b" font-size="14" fill="{INK}"
      letter-spacing="1.2" text-anchor="middle">{sticker}</text>
  </g>
  {edge(W, h)}'''
    return svg(W, h, body, "Hi, I'm Alyaan. AI and Machine Learning Engineer in Lahore, Pakistan. "
                           "I build the environments frontier models train on, and I'm open to work.")


# ═══════════════════════════════ buttons ═══════════════════════════════
def draw_button(label, secondary="", filled=False):
    h = 46
    lw = tw(label, 14, tr=0.8)
    sw = tw(secondary, 12.5, tr=0.3) if secondary else 0
    gap = 12 if secondary else 0
    w = int(20 + lw + gap + sw + 20)
    fill = YELLOW if filled else SURF
    lab = INK if filled else TEXT
    sec = "#5A5600" if filled else DIM
    out = [f'<rect width="{w}" height="{h}" rx="11" fill="{fill}"/>']
    if not filled:
        out.append(edge(w, h, 11))
    out.append(f'<text x="20" y="{h/2 + 5:.0f}" class="b" font-size="14" fill="{lab}" '
               f'letter-spacing="0.8">{esc(label)}</text>')
    if secondary:
        out.append(f'<text x="{20 + lw + gap:.0f}" y="{h/2 + 5:.0f}" class="m" font-size="12.5" '
                   f'fill="{sec}" letter-spacing="0.3">{esc(secondary)}</text>')
    return svg(w, h, "".join(out), f"{label} {secondary}".strip(), r=11)


# ═══════════════════════════════ stats ═══════════════════════════════
def draw_stats(d):
    h = 400
    cur, best = streaks(d["days"])
    bm, bmlabel = best_month(d["days"])
    bd, bdlabel = best_day(d["days"])
    today = datetime.now(timezone.utc).date()

    big = [(f'{d["total"]:,}', ["contributions in", "the last year"], True),
           (f'{bm:,}', ["my most productive month,", bmlabel], False),
           (f'{bd:,}', ["my record for a single day,", bdlabel], False)]
    gap, pad = 20, 48
    bw = (W - pad * 2 - gap * 2) / 3
    tiles = []
    for i, (val, caption, hot) in enumerate(big):
        tx = pad + i * (bw + gap)
        fill = YELLOW if hot else SURF
        num = INK if hot else TEXT
        cap = "#6B6700" if hot else MUTED
        tiles.append(f'<g><rect x="{tx:.0f}" y="104" width="{bw:.0f}" height="156" rx="14" fill="{fill}"/>'
                     + ("" if hot else f'<rect x="{tx+0.5:.0f}" y="104.5" width="{bw-1:.0f}" height="155" rx="14" '
                                       f'fill="none" stroke="{LINE}"/>')
                     + f'<text x="{tx+26:.0f}" y="186" class="d" font-size="52" fill="{num}">{val}</text>'
                     + f'<text x="{tx+26:.0f}" y="218" class="m" font-size="13" fill="{cap}">{esc(caption[0])}</text>'
                     + f'<text x="{tx+26:.0f}" y="238" class="m" font-size="13" fill="{cap}">{esc(caption[1])}</text></g>')

    small = [(f'{cur:,}', "day streak, right now"), (f'{best:,}', "longest streak"),
             (f'{d["commits"]:,}', "commits this year"), (f'{d["prs"]:,}', "pull requests")]
    sw = (W - pad * 2 - gap * 3) / 4
    for i, (val, cap) in enumerate(small):
        tx = pad + i * (sw + gap)
        tiles.append(f'<g><rect x="{tx:.0f}" y="280" width="{sw:.0f}" height="84" rx="12" fill="{SURF}"/>'
                     f'<rect x="{tx+0.5:.0f}" y="280.5" width="{sw-1:.0f}" height="83" rx="12" fill="none" stroke="{LINE}"/>'
                     f'<text x="{tx+22:.0f}" y="324" class="d" font-size="27" fill="{TEXT}">{val}</text>'
                     f'<text x="{tx+22:.0f}" y="346" class="m" font-size="12" fill="{MUTED}">{esc(cap)}</text></g>')

    body = (card(W, h) + title(48, 76, "On GitHub", 32)
            + meta(W - 48, 74, f'redrawn every night &#183; {today.day} {MON[today.month-1]} {today.year}')
            + "".join(tiles) + edge(W, h))
    return svg(W, h, body, f"On GitHub: {d['total']} contributions in the last year, "
                           f"best month {bmlabel}, best day {bdlabel}")


# ═══════════════════════════════ heatmap ═══════════════════════════════
def draw_heatmap(d):
    days = d["days"][-182:]
    cell, gap = 31, 7
    pitch = cell + gap
    cols = {}
    for day in days:
        dt = datetime.fromisoformat(day["date"]).date()
        wd = dt.isoweekday() % 7
        cols.setdefault((dt - timedelta(days=wd)).toordinal(), {})[wd] = day
    keys = sorted(cols)
    x0, y0 = 108, 132
    mx = max((x["count"] for x in days), default=0) or 1

    def lv(c):
        return 0 if c == 0 else min(4, 1 + int(3 * (c - 1) / max(mx - 1, 1)))

    rects, labels, seen = [], [], set()
    for ci, k in enumerate(keys):
        dt = datetime.fromordinal(k)
        if dt.month not in seen and ci < len(keys) - 1:
            seen.add(dt.month)
            labels.append(f'<text x="{x0 + ci*pitch}" y="{y0-16}" class="m" font-size="12" '
                          f'fill="{MUTED}">{MON[dt.month-1]}</text>')
        for wd in range(7):
            day = cols[k].get(wd)
            if not day:
                continue
            x, y = x0 + ci * pitch, y0 + wd * pitch
            rects.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="5" '
                         f'fill="{RAMP[lv(day["count"])]}">'
                         f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;0.35;1" '
                         f'dur="{0.5 + ci*0.016 + wd*0.009:.2f}s"/></rect>')
    for wd, nm in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        labels.append(f'<text x="{x0-16}" y="{y0 + wd*pitch + cell//2 + 4}" class="m" font-size="12" '
                      f'fill="{DIM}" text-anchor="end">{nm}</text>')

    ly = y0 + 7 * pitch + 34
    sq, sgap = 17, 7
    strip = 5 * sq + 4 * sgap
    more_x = W - 48
    strip_end = more_x - tw("more", 12) - 12
    strip_x = strip_end - strip
    legend = [f'<text x="{strip_x - 12:.0f}" y="{ly}" class="m" font-size="12" fill="{DIM}" '
              f'text-anchor="end">less</text>']
    for i, c in enumerate(RAMP):
        legend.append(f'<rect x="{strip_x + i*(sq+sgap):.0f}" y="{ly-13}" width="{sq}" height="{sq}" '
                      f'rx="4" fill="{c}"/>')
    legend.append(f'<text x="{more_x}" y="{ly}" class="m" font-size="12" fill="{DIM}" '
                  f'text-anchor="end">more</text>')

    h = ly + 40
    body = (card(W, h) + title(48, 76, "Every day, last six months", 30)
            + meta(W - 48, 74, f'busiest day &#183; {mx} contributions')
            + "".join(labels) + "".join(rects) + "".join(legend) + edge(W, h))
    return svg(W, h, body, "Contributions per day over the last six months")


# ═══════════════════════════════ months ═══════════════════════════════
def draw_months(d):
    h = 360
    b = {}
    for day in d["days"]:
        dt = datetime.fromisoformat(day["date"]).date()
        b[(dt.year, dt.month)] = b.get((dt.year, dt.month), 0) + day["count"]
    keys = sorted(b)[-12:]
    mx = max((b[k] for k in keys), default=0) or 1
    pad, gap = 48, 22
    bw = (W - pad * 2 - gap * 11) / 12
    base, top = 286, 134
    bars = []
    for i, k in enumerate(keys):
        v = b[k]
        bh = max(4, int((v / mx) * (base - top)))
        x = pad + i * (bw + gap)
        hot = v == mx and v > 0
        delay, dur = i * 0.06, i * 0.06 + 0.8
        kt = delay / dur if dur else 0
        bars.append(
            f'<rect x="{x:.0f}" y="{base-bh}" width="{bw:.0f}" height="{bh}" rx="8" '
            f'fill="{YELLOW if hot else "#1C1C23"}"'
            + ("" if hot else f' stroke="{LINE}"') + '>'
            f'<animate attributeName="height" values="0;0;{bh}" keyTimes="0;{kt:.3f};1" dur="{dur:.2f}s"/>'
            f'<animate attributeName="y" values="{base};{base};{base-bh}" keyTimes="0;{kt:.3f};1" dur="{dur:.2f}s"/></rect>'
            f'<text x="{x + bw/2:.0f}" y="{base-bh-14}" class="d" font-size="15" '
            f'fill="{YELLOW if hot else TEXT}" text-anchor="middle">{v}</text>'
            f'<text x="{x + bw/2:.0f}" y="{base+26}" class="m" font-size="12" fill="{MUTED}" '
            f'text-anchor="middle">{MON[k[1]-1].lower()}</text>'
            f'<text x="{x + bw/2:.0f}" y="{base+43}" class="m" font-size="10.5" fill="{DIM}" '
            f'text-anchor="middle">{str(k[0])[2:]}</text>')
    body = (card(W, h) + title(48, 76, "Every month, last year", 30)
            + meta(W - 48, 74, "the yellow one is my best month")
            + f'<rect x="{pad}" y="{base}" width="{W-pad*2}" height="1" fill="{LINE}"/>'
            + "".join(bars) + edge(W, h))
    return svg(W, h, body, "Contributions per month over the last twelve months")


# ═══════════════════════════════ call to action ═══════════════════════════════
def draw_cta(kicker, headline, sub, filled=False):
    w, h = 626, 150
    fill = YELLOW if filled else INK
    head = INK if filled else TEXT
    kick = "#6B6700" if filled else YELLOW
    body_c = "#5A5600" if filled else MUTED
    out = [card(w, h, dots=not filled, fill=fill)]
    if not filled:
        out.append(edge(w, h))
    out += [f'<text x="34" y="46" class="b" font-size="12" fill="{kick}" letter-spacing="2.4">{esc(kicker)}</text>',
            f'<text x="34" y="88" class="d" font-size="28" fill="{head}">{esc(headline)}</text>',
            f'<text x="34" y="116" class="m" font-size="13" fill="{body_c}">{esc(sub)}</text>',
            f'<g><text x="{w-34}" y="116" class="b" font-size="13" fill="{head if filled else YELLOW}" '
            f'text-anchor="end">open &#8594;</text>'
            f'<animateTransform attributeName="transform" type="translate" values="0 0; 6 0; 0 0" '
            f'dur="2.4s" repeatCount="indefinite"/></g>']
    return svg(w, h, "".join(out), f"{kicker}: {headline}. {sub}")


# ═══════════════════════════════ terminal ═══════════════════════════════
TERM = [("p", "whoami"),
        ("o", "Muhammad Alyaan Amir &#183; AI and Machine Learning Engineer"),
        ("d", "Lahore, Pakistan &#183; three years shipping LLM systems"),
        ("", ""),
        ("p", "cat what_i_do_now.md"),
        ("o", "I design long horizon coding tasks and reinforcement learning"),
        ("o", "environments used to train and evaluate frontier AI models."),
        ("o", "Every task ships with a reference solution and automated tests,"),
        ("o", "so the reward signal is backed by a verifier and not a vibe."),
        ("", ""),
        ("p", "history | grep built"),
        ("l", "RAG pipelines over Pinecone and ChromaDB"),
        ("l", "LangChain and LangGraph multi agent workflows"),
        ("l", "Model fine tuning and prompt systems for domain use"),
        ("l", "Django, DRF and FastAPI services in production"),
        ("l", "React and TypeScript interfaces on top of them"),
        ("", ""),
        ("p", "echo $PRINCIPLE"),
        ("o", "First solve the problem. Then write code worth maintaining.")]

FACTS = [("status", "Available for work", LIVE),
         ("experience", "3 years, 6 roles", TEXT),
         ("degree", "BS Computer Science", TEXT),
         ("university", "COMSATS Islamabad", TEXT),
         ("timezone", "PKT, UTC+5", TEXT),
         ("works", "Remote and onsite", TEXT)]


def draw_terminal():
    lh, y = 26, 142
    rows = []
    for kind, t in TERM:
        if kind == "p":
            rows.append(f'<text x="60" y="{y}" class="b" font-size="15" fill="{YELLOW}">$</text>'
                        f'<text x="84" y="{y}" class="b" font-size="15" fill="{TEXT}">{t}</text>')
        elif kind == "l":
            rows.append(f'<text x="60" y="{y}" class="m" font-size="15" fill="{YELLOW}">&#9656;</text>'
                        f'<text x="84" y="{y}" class="m" font-size="15" fill="{MUTED}">{t}</text>')
        elif kind == "o":
            rows.append(f'<text x="60" y="{y}" class="m" font-size="15" fill="{MUTED}">{t}</text>')
        elif kind == "d":
            rows.append(f'<text x="60" y="{y}" class="m" font-size="15" fill="{DIM}">{t}</text>')
        y += lh
    rows.append(f'<text x="60" y="{y}" class="b" font-size="15" fill="{YELLOW}">$</text>'
                f'<rect x="84" y="{y-13}" width="10" height="17" fill="{YELLOW}">'
                f'<animate attributeName="opacity" values="1;1;0;0" dur="1.1s" repeatCount="indefinite"/></rect>')
    h = y + 58

    fx, fy = 880, 142
    facts = []
    for lab, val, col in FACTS:
        dot = (f'<circle cx="{fx+6}" cy="{fy-5}" r="5" fill="{LIVE}">'
               f'<animate attributeName="opacity" values="1;0.25;1" dur="2.2s" repeatCount="indefinite"/></circle>'
               ) if col == LIVE else ""
        off = 20 if dot else 0
        facts.append(f'<text x="{fx}" y="{fy-20}" class="b" font-size="11" fill="{YELLOW}" '
                     f'letter-spacing="1.8">{lab}</text>{dot}'
                     f'<text x="{fx+off}" y="{fy}" class="m" font-size="15" fill="{col}">{val}</text>'
                     f'<rect x="{fx}" y="{fy+16}" width="300" height="1" fill="{LINE}"/>')
        fy += 62

    body = (card(W, h)
            + f'<rect width="{W}" height="48" rx="18" fill="{SURF}"/><rect y="30" width="{W}" height="18" fill="{SURF}"/>'
            + f'<rect y="47" width="{W}" height="1" fill="{LINE}"/>'
            + f'<circle cx="34" cy="24" r="6" fill="#3A3A42"/><circle cx="56" cy="24" r="6" fill="#3A3A42"/>'
            + f'<circle cx="78" cy="24" r="6" fill="{YELLOW}"/>'
            + f'<text x="{W//2}" y="29" class="m" font-size="12" fill="{DIM}" letter-spacing="1.2" '
            f'text-anchor="middle">alyaan@frontier: ~/profile</text>'
            + f'<rect x="840" y="76" width="1" height="{h-140}" fill="{LINE}"/>'
            + "".join(rows) + "".join(facts) + edge(W, h))
    return svg(W, h, body, "whoami: Muhammad Alyaan Amir, AI and Machine Learning Engineer in Lahore, "
                           "available for work")


# ═══════════════════════════════ now ═══════════════════════════════
def draw_now():
    h = 212
    pts = ["Long horizon coding tasks and RL environments for frontier model training",
           "Reference solutions and automated verifiers behind every single task",
           "Task review for realism, ambiguity and the ways they can fail"]
    rows = "".join(f'<rect x="60" y="{120 + i*30 - 9}" width="7" height="7" rx="1.5" fill="{YELLOW}"/>'
                   f'<text x="82" y="{120 + i*30}" class="m" font-size="13.5" fill="{MUTED}">{esc(t)}</text>'
                   for i, t in enumerate(pts))
    body = (card(W, h)
            + f'<rect x="0" y="18" width="5" height="{h-36}" rx="2.5" fill="{YELLOW}"/>'
            + f'<circle cx="54" cy="46" r="6" fill="{LIVE}">'
              f'<animate attributeName="opacity" values="1;0.25;1" dur="2.2s" repeatCount="indefinite"/></circle>'
            + f'<text x="72" y="51" class="b" font-size="12" fill="{YELLOW}" letter-spacing="2.6">RIGHT NOW</text>'
            + title(52, 95, "Machine Learning Expert at Tensium", 28)
            + meta(W - 52, 51, "Oct 2026 &#8594; present &#183; contract, remote", 13, MUTED)
            + rows + edge(W, h))
    return svg(W, h, body, "Right now: Machine Learning Expert at Tensium, contract and remote since "
                           "October 2026")


# ═══════════════════════════════ stack ═══════════════════════════════
STACK = [("AI and LLM engineering", ["LangChain", "LangGraph", "RAG", "OpenAI API", "Hugging Face",
                                     "Fine tuning", "Prompt engineering", "Embeddings", "Semantic search",
                                     "Agentic workflows", "RL environments", "NLP", "MCP"]),
         ("Backend and APIs", ["Python", "Django", "Django REST", "FastAPI", "Flask", "REST APIs",
                               "OAuth 2.0", "JWT", "Stripe", "Celery", "pytest", "WebSockets"]),
         ("Data and vector stores", ["PostgreSQL", "MongoDB", "Pinecone", "ChromaDB", "Redis",
                                     "Django ORM", "SQL", "Firebase"]),
         ("Infra and frontend", ["Docker", "Kubernetes", "AWS S3", "CI/CD", "GitHub Actions", "Linux",
                                 "Git", "React", "TypeScript", "Next.js", "Tailwind", "Streamlit"])]


def draw_stack():
    pad, gut = 48, 26
    colw = (W - pad * 2 - gut * 3) / 4
    out, maxy = [], 0
    for ci, (head, items) in enumerate(STACK):
        x0 = pad + ci * (colw + gut)
        out.append(f'<text x="{x0:.0f}" y="122" class="d" font-size="15" fill="{TEXT}">{esc(head)}</text>'
                   f'<rect x="{x0:.0f}" y="134" width="30" height="3" rx="1.5" fill="{YELLOW}"/>')
        cx, cy = x0, 158
        for it in items:
            cw = tw(it, 12) + 22
            if cx + cw > x0 + colw:
                cx, cy = x0, cy + 34
            out.append(f'<g><rect x="{cx:.0f}" y="{cy}" width="{cw:.0f}" height="27" rx="7" fill="{SURF}" '
                       f'stroke="{LINE}"/><text x="{cx + cw/2:.0f}" y="{cy+18}" class="m" font-size="12" '
                       f'fill="{MUTED}" text-anchor="middle">{esc(it)}</text></g>')
            cx += cw + 8
        maxy = max(maxy, cy + 27)
    h = maxy + 48
    body = card(W, h) + title(48, 76, "What I work with", 30) + "".join(out) + edge(W, h)
    return svg(W, h, body, "What I work with: LangChain, LangGraph, RAG, FastAPI, Django, PostgreSQL, "
                           "Pinecone, Docker, Kubernetes, React and TypeScript")


# ═══════════════════════════════ experience ═══════════════════════════════
ROLES = [("Oct 2026", "now", "Machine Learning Expert", "Tensium &#183; contract, remote",
          "Long horizon coding tasks and RL environments for frontier model training, each with a verifier backed reward."),
         ("Apr 2026", "Sep 2026", "Python Django Engineer", "Barq Dev &#183; Lahore",
          "Django services and REST APIs behind core product features, owning backend business logic end to end."),
         ("Feb 2026", "Apr 2026", "Senior Backend Developer", "Coder Crew LLC &#183; Lahore",
          "Production DRF and FastAPI APIs, PostgreSQL and MongoDB schema design, Docker and CI/CD to staging and production."),
         ("Oct 2025", "Feb 2026", "AI Developer and Team Lead", "Turing &#183; remote",
          "Led delivery across the team, ran LLM fine tuning workflows and built LangChain RAG agents grounded in real sources."),
         ("Oct 2024", "Nov 2025", "Associate Software Engineer, AI", "Hubble42 &#183; Lahore",
          "LangChain and LangGraph applications, RAG pipelines over vector databases, Flask and FastAPI shipped to production."),
         ("Feb 2024", "Oct 2024", "Python Django Developer", "Social Swirl &#183; remote",
          "First full time role. Django backend services and REST APIs with Django REST Framework and the Django ORM.")]


def draw_experience():
    spine, rh, y0 = 208, 110, 140
    rows = [f'<rect x="{spine}" y="{y0-16}" width="2" height="{len(ROLES)*rh - 48}" fill="{LINE}"/>']
    for i, (start, end, role, org, desc) in enumerate(ROLES):
        y = y0 + i * rh
        hot = i == 0
        rows.append(
            f'<text x="{spine-32}" y="{y-6}" class="b" font-size="13" fill="{TEXT}" text-anchor="end">{start}</text>'
            f'<text x="{spine-32}" y="{y+12}" class="m" font-size="12" fill="{"%s" % YELLOW if hot else DIM}" '
            f'text-anchor="end">{end}</text>'
            + (f'<circle cx="{spine+1}" cy="{y-4}" r="12" fill="{YELLOW}" opacity="0.18">'
               f'<animate attributeName="r" values="9;17;9" dur="2.4s" repeatCount="indefinite"/>'
               f'<animate attributeName="opacity" values="0.28;0;0.28" dur="2.4s" repeatCount="indefinite"/></circle>'
               if hot else "")
            + f'<circle cx="{spine+1}" cy="{y-4}" r="6.5" fill="{YELLOW if hot else SURF}" stroke="{LINE if not hot else YELLOW}"/>'
            f'<text x="{spine+36}" y="{y-2}" class="d" font-size="20" fill="{TEXT}">{esc(role)}</text>'
            f'<text x="{spine+36}" y="{y+20}" class="m" font-size="13" fill="{YELLOW}">{org}</text>'
            f'<text x="{spine+36}" y="{y+44}" class="m" font-size="13" fill="{MUTED}">{esc(desc)}</text>')
    h = y0 + len(ROLES) * rh + 20
    body = (card(W, h) + title(48, 76, "Where I have worked", 30)
            + meta(W - 48, 74, "six roles, three years") + "".join(rows) + edge(W, h))
    return svg(W, h, body, "Where I have worked: Tensium, Barq Dev, Coder Crew LLC, Turing, "
                           "Hubble42 and Social Swirl")


# ═══════════════════════════════ work ═══════════════════════════════
WORK = [("AI Model Recommender", "97% accuracy",
         ["Reads a dataset, picks the target column and ranks the",
          "top three models, then emits runnable code and plots."],
         "Python &#183; scikit-learn &#183; Streamlit"),
        ("DocuCraft AI", "93% accuracy",
         ["Detects what kind of content a block of text is and",
          "recommends a format across Word, PDF, Excel and CSV."],
         "Python &#183; NLP &#183; Streamlit"),
        ("Quran Sentiment and Guidance", "95% accuracy",
         ["Classifies the emotion behind free text and surfaces",
          "the Quranic verses that answer it, for real guidance."],
         "Python &#183; NLP &#183; React"),
        ("Dream Oracle Text-gram", "final year project",
         ["Text to image generation on a Stack GAN model, shipped",
          "as a product with Stripe payments and Firebase auth."],
         "React &#183; Flask &#183; Stack GAN &#183; Stripe")]


def draw_work():
    pad, gut = 48, 26
    cw = (W - pad * 2 - gut) / 2
    chh = 200
    cards = []
    for i, (name, badge, desc, tech) in enumerate(WORK):
        x = pad + (i % 2) * (cw + gut)
        y = 104 + (i // 2) * (chh + gut)
        bw = tw(badge, 12, tr=0.4) + 22
        lines = "".join(f'<text x="{x+26:.0f}" y="{y+114 + j*23}" class="m" font-size="12.5" '
                        f'fill="{MUTED}">{esc(l)}</text>' for j, l in enumerate(desc))
        cards.append(
            f'<g><rect x="{x:.0f}" y="{y}" width="{cw:.0f}" height="{chh}" rx="14" fill="{SURF}" stroke="{LINE}"/>'
            f'<text x="{x+26:.0f}" y="{y+50}" class="d" font-size="20" fill="{TEXT}">{esc(name)}</text>'
            f'<rect x="{x+26:.0f}" y="{y+66}" width="{bw:.0f}" height="25" rx="7" fill="{YELLOW}"/>'
            f'<text x="{x+26+bw/2:.0f}" y="{y+83}" class="b" font-size="12" fill="{INK}" '
            f'letter-spacing="0.4" text-anchor="middle">{esc(badge)}</text>'
            f'{lines}<text x="{x+26:.0f}" y="{y+172}" class="m" font-size="12" fill="{YELLOW}">{tech}</text></g>')
    h = 104 + 2 * chh + gut + 48
    body = (card(W, h) + title(48, 76, "Things I have built", 30)
            + meta(W - 48, 74, "four of them") + "".join(cards) + edge(W, h))
    return svg(W, h, body, "Things I have built: AI Model Recommender, DocuCraft AI, "
                           "Quran Sentiment and Guidance, Dream Oracle Text-gram")


# ═══════════════════════════════ footer ═══════════════════════════════
def draw_footer():
    h = 118
    line = ("drawn by hand in svg &#183; numbers redrawn every night by a github action "
            f"&#183; {SITE}")
    body = (card(W, h, dots=True)
            + f'<rect x="18" y="0" width="{W-36}" height="4" rx="2" fill="{YELLOW}"/>'
            + f'<text x="{W//2}" y="{h//2 + 5}" class="m" font-size="12.5" fill="{DIM}" '
              f'letter-spacing="1.6" text-anchor="middle">{line}</text>'
            + edge(W, h))
    return svg(W, h, body, "Drawn by hand in SVG, numbers redrawn every night by a GitHub Action")


# ═══════════════════════════════ main ═══════════════════════════════
def main():
    os.makedirs(OUT, exist_ok=True)
    print("fetching github data")
    d = fetch()
    print("drawing")
    write("hero.svg", draw_hero())
    write("btn-site.svg", draw_button(SITE, filled=True))
    write("btn-linkedin.svg", draw_button("LinkedIn"))
    write("btn-github.svg", draw_button("GitHub", f"@{LOGIN}"))
    write("btn-medium.svg", draw_button("Medium", "one article"))
    write("btn-email.svg", draw_button("Email"))
    write("stats.svg", draw_stats(d))
    write("heatmap.svg", draw_heatmap(d))
    write("months.svg", draw_months(d))
    write("cta-linkedin.svg", draw_cta("LET'S TALK", "LinkedIn",
                                       "Roles, contracts and collaborations", filled=True))
    write("cta-portfolio.svg", draw_cta("SEE THE WORK", "Portfolio",
                                        "Case studies, write ups and live demos"))
    write("terminal.svg", draw_terminal())
    write("now.svg", draw_now())
    write("stack.svg", draw_stack())
    write("experience.svg", draw_experience())
    write("work.svg", draw_work())
    write("footer.svg", draw_footer())
    print("done")


if __name__ == "__main__":
    main()
