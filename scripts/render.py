#!/usr/bin/env python3
"""Render every image the profile README uses, in a dark and a light theme.

    python3 scripts/render.py            # static art + live stats + blog list
    GITHUB_TOKEN=... python3 scripts/render.py

Static art (header, project cards, the VeriMem pipeline) is deterministic.
The activity card needs GITHUB_TOKEN; without one it is left as it was.
The blog list is read from the portfolio's RSS feed and written into README.md.
Standard library only, so the GitHub Action needs no install step.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
LOGIN = "Rahul5977"
FEED = "https://rahul5977.github.io/Its-me/feed.xml"

SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"

THEMES = {
    "dark": dict(
        bg0="#0B1117", bg1="#0F1B26", panel="#0D1117", panel2="#111A24", border="#1F2A37",
        text="#E6EDF3", muted="#8B949E", faint="#30363D", accent="#22D3EE", accent2="#A78BFA",
        good="#3FB950", grid="#FFFFFF", gridop="0.035", empty="#161B22",
    ),
    "light": dict(
        bg0="#FFFFFF", bg1="#F1F7FA", panel="#FFFFFF", panel2="#F6F8FA", border="#D0D7DE",
        text="#1F2328", muted="#57606A", faint="#D8DEE4", accent="#0891B2", accent2="#7C3AED",
        good="#1A7F37", grid="#0B1117", gridop="0.05", empty="#EBEEF1",
    ),
}


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def write(name: str, svg: str) -> None:
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / name).write_text(svg.strip() + "\n", encoding="utf-8")
    print(f"  wrote assets/{name}")


def wrap(text: str, width: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        if cur and len(cur) + 1 + len(word) > width:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    if cur:
        lines.append(cur)
    return lines


# ─────────────────────────────────────────────────────────────── header ──

def header(t: dict) -> str:
    W, H = 1000, 300
    # Terminal lines: (y, kind, content, begin seconds)
    prompt = f'<tspan fill="{t["accent"]}">❯</tspan>'

    def fade(inner: str, begin: float) -> str:
        return f"""<g opacity="0">{inner}
      <animate attributeName="opacity" from="0" to="1" dur="0.5s" begin="{begin}s" fill="freeze"/></g>"""

    def typed_clean(y: int, cmd: str, begin: float, ident: str) -> str:
        x0, cw = 64, 8.45
        n = len(cmd) + 3  # prompt + two spaces
        widths = [i * cw for i in range(n + 1)]
        vals = ";".join(f"{w:.1f}" for w in widths)
        kt = ";".join(f"{i / n:.3f}" for i in range(n + 1))
        return f"""
    <clipPath id="{ident}"><rect x="{x0 - 2}" y="{y - 16}" height="22" width="0">
      <animate attributeName="width" values="{vals}" keyTimes="{kt}" dur="{n * 0.05:.2f}s"
               begin="{begin}s" fill="freeze" calcMode="discrete"/></rect></clipPath>
    <text x="{x0}" y="{y}" clip-path="url(#{ident})" class="mono" font-size="14" fill="{t['text']}">{prompt}  {esc(cmd)}</text>"""

    # Neural net on the right: idea → … → production
    layers = [3, 5, 5, 2]
    xs = [690, 778, 866, 948]
    top, bot = 74, 246
    nodes = []
    for li, n in enumerate(layers):
        col = []
        for i in range(n):
            y = (top + bot) / 2 if n == 1 else top + (bot - top) * i / (n - 1)
            if n < 5:
                pad = (bot - top) * (1 - (n - 1) / 4) / 2
                y = top + pad + (bot - top - 2 * pad) * (i / (n - 1) if n > 1 else 0.5)
            col.append((xs[li], y))
        nodes.append(col)

    edges, sigs = [], []
    k = 0
    for li in range(len(layers) - 1):
        for a in nodes[li]:
            for b in nodes[li + 1]:
                edges.append(f'<line x1="{a[0]}" y1="{a[1]:.1f}" x2="{b[0]}" y2="{b[1]:.1f}"/>')
                if (k * 7) % 5 < 2:  # a deterministic, scattered subset carries signal
                    delay = (k * 0.37) % 3.2
                    sigs.append(
                        f'<line pathLength="100" x1="{a[0]}" y1="{a[1]:.1f}" x2="{b[0]}" y2="{b[1]:.1f}" '
                        f'style="animation-delay:{delay:.2f}s"/>'
                    )
                k += 1

    circles = []
    for li, col in enumerate(nodes):
        for i, (x, y) in enumerate(col):
            d = (li * 0.45 + i * 0.27) % 2.4
            fill = t["accent2"] if li in (0, len(layers) - 1) else t["accent"]
            circles.append(
                f'<circle cx="{x}" cy="{y:.1f}" r="6.5" fill="{t["panel"]}" stroke="{fill}" stroke-width="2"/>'
                f'<circle class="pulse" cx="{x}" cy="{y:.1f}" r="3" fill="{fill}" style="animation-delay:{d:.2f}s"/>'
            )

    in_labels = ["idea", "coffee", "bugs"]
    out_labels = ["prototype", "production"]
    labels = "".join(
        f'<text x="{x - 14}" y="{y + 4:.1f}" text-anchor="end" class="mono" font-size="11" fill="{t["muted"]}">{lab}</text>'
        for (x, y), lab in zip(nodes[0], in_labels)
    ) + "".join(
        f'<text x="{x}" y="{y + 24:.1f}" text-anchor="middle" class="mono" font-size="11" fill="{t["muted"]}">{lab}</text>'
        for (x, y), lab in zip(nodes[-1], out_labels)
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Rahul Raj: AI/ML + Full-Stack Engineer at IIT Bhilai">
  <title>Rahul Raj · AI/ML + Full-Stack Engineer</title>
  <style>
    .mono {{ font-family: {MONO}; }}
    .sans {{ font-family: {SANS}; }}
    .sig line {{ stroke: {t['accent']}; stroke-width: 2; stroke-linecap: round; fill: none;
                 stroke-dasharray: 10 90; stroke-dashoffset: 100; animation: flow 3.2s linear infinite; }}
    .pulse {{ animation: pulse 2.4s ease-in-out infinite; }}
    .cursor {{ animation: blink 1.05s steps(1) infinite; }}
    .live {{ animation: pulse 1.6s ease-in-out infinite; }}
    @keyframes flow  {{ to {{ stroke-dashoffset: 0; }} }}
    @keyframes pulse {{ 0%,100% {{ opacity: .3; }} 50% {{ opacity: 1; }} }}
    @keyframes blink {{ 0%,49% {{ opacity: 1; }} 50%,100% {{ opacity: 0; }} }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
  </style>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{t['bg0']}"/><stop offset="1" stop-color="{t['bg1']}"/>
    </linearGradient>
    <linearGradient id="name" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{t['accent']}"/><stop offset="1" stop-color="{t['accent2']}"/>
    </linearGradient>
    <radialGradient id="glow" cx="0.82" cy="0.5" r="0.45">
      <stop offset="0" stop-color="{t['accent']}" stop-opacity="0.14"/><stop offset="1" stop-color="{t['accent']}" stop-opacity="0"/>
    </radialGradient>
    <pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M24 0H0V24" fill="none" stroke="{t['grid']}" stroke-opacity="{t['gridop']}"/>
    </pattern>
    <clipPath id="frame"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18"/></clipPath>
  </defs>

  <g clip-path="url(#frame)">
    <rect width="{W}" height="{H}" fill="url(#bg)"/>
    <rect width="{W}" height="{H}" fill="url(#grid)"/>
    <rect width="{W}" height="{H}" fill="url(#glow)"/>
  </g>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="none" stroke="{t['border']}" stroke-width="1.5"/>

  <!-- terminal -->
  <rect x="36" y="30" width="580" height="240" rx="12" fill="{t['panel']}" fill-opacity="0.72" stroke="{t['border']}"/>
  <circle cx="58" cy="50" r="5.5" fill="#FF5F57"/><circle cx="76" cy="50" r="5.5" fill="#FEBC2E"/><circle cx="94" cy="50" r="5.5" fill="#28C840"/>
  <text x="326" y="54" text-anchor="middle" class="mono" font-size="12" fill="{t['muted']}">rahul@iit-bhilai: ~</text>
  <line x1="36" y1="66" x2="616" y2="66" stroke="{t['border']}"/>

  {typed_clean(94, "whoami", 0.4, "t1")}
  {fade(f'<text x="64" y="142" class="sans" font-size="46" font-weight="800" fill="url(#name)" letter-spacing="-0.5">Rahul Raj</text>', 1.0)}
  {fade(f'<text x="66" y="170" class="sans" font-size="16.5" fill="{t["muted"]}">AI/ML + Full-Stack Engineer  ·  Data Science &amp; AI @ IIT Bhilai</text>', 1.3)}
  {typed_clean(208, "cat status.log", 1.9, "t2")}
  {fade(f'<circle class="live" cx="69" cy="229" r="4.5" fill="{t["good"]}"/><text x="82" y="234" class="mono" font-size="13.5" fill="{t["text"]}">shipped <tspan fill="{t["accent"]}">MiniClaw v1.0</tspan>  ·  building <tspan fill="{t["accent2"]}">VeriMem</tspan></text>', 2.9)}
  {fade(f'<text x="64" y="258" class="mono" font-size="14" fill="{t["accent"]}">❯</text><rect class="cursor" x="80" y="246" width="9" height="16" fill="{t["text"]}"/>', 3.3)}

  <!-- network -->
  <g stroke="{t['muted']}" stroke-opacity="0.18" stroke-width="1">{''.join(edges)}</g>
  <g class="sig">{''.join(sigs)}</g>
  {''.join(circles)}
  {labels}
</svg>"""


# ─────────────────────────────────────────────────────────── project cards ──

PROJECTS = [
    dict(
        slug="miniclaw", name="MiniClaw", hue=14, status="Shipped", year="2026",
        kicker="Security-first personal AI agent · v1.0.0",
        desc="A self-hosted agent on local models. Sandboxed tools, risk-scored approvals and "
             "taint tracking that stops prompt injection from reaching your shell.",
        metrics=[("0/20", "live injections run"), ("97%", "test coverage"), ("100%", "local inference")],
        stack=["TypeScript", "Bun", "Ollama", "SQLite", "Telegram"],
    ),
    dict(
        slug="codearena", name="CodeArena", hue=188, status="Live", year="2026",
        kicker="LeetCode-style competitive programming platform",
        desc="An online judge with sandboxed multi-language execution, hidden test cases, "
             "ICPC-style contests and live Socket.IO leaderboards.",
        metrics=[("5", "languages"), ("Live", "leaderboards"), ("AWS", "Lightsail + Caddy")],
        stack=["React 19", "Node.js", "Prisma", "PostgreSQL", "Socket.IO", "Docker"],
    ),
    dict(
        slug="ai-ppt", name="Kodexa AI-PPT", hue=258, status="Building", year="2026",
        kicker="A Gamma-class AI presentation SaaS",
        desc="Prompt in, designed and editable deck out. Durable worker fleet, multi-provider "
             "LLM fallback with circuit breakers, and a daily spend kill-switch.",
        metrics=[("Multi", "LLM fallback"), ("Async", "RabbitMQ workers"), ("PPTX", "export")],
        stack=["TanStack Start", "RabbitMQ", "Redis", "Prisma", "Gemini"],
    ),
    dict(
        slug="forthestudents", name="ForTheStudents", hue=84, status="Live", year="2026",
        kicker="JEE / JoSAA counselling · Predict → Plan → Talk",
        desc="A rank-to-seat companion: college predictor, a List Doctor that catches ordering "
             "mistakes, and mentor calls. Idles near $0, built for a 100× spike.",
        metrics=[("11,261", "official cutoffs"), ("<50ms", "p95 cache hit"), ("100×", "spike-ready")],
        stack=["Next.js 14", "AWS Lambda", "DynamoDB", "AWS CDK", "CloudFront"],
    ),
]

STATUS = {"Live": "good", "Shipped": "accent", "Building": "accent2"}


def hsl(h: int, s: int, l: int) -> str:
    return f"hsl({h},{s}%,{l}%)"


def card(p: dict, t: dict, dark: bool) -> str:
    W, H = 480, 270
    hue = p["hue"]
    tint = hsl(hue, 85, 62 if dark else 40)
    sc = t[STATUS[p["status"]]]
    desc = wrap(p["desc"], 64)[:3]
    desc_svg = "".join(
        f'<text x="24" y="{112 + i * 19}" font-size="13" fill="{t["muted"]}">{esc(line)}</text>'
        for i, line in enumerate(desc)
    )
    mw, mg = 136, 12
    metrics = ""
    for i, (v, lab) in enumerate(p["metrics"]):
        x = 24 + i * (mw + mg)
        metrics += (
            f'<rect x="{x}" y="172" width="{mw}" height="48" rx="8" fill="{t["panel2"]}" stroke="{t["border"]}"/>'
            f'<text x="{x + 12}" y="193" font-size="16" font-weight="700" fill="{t["text"]}">{esc(v)}</text>'
            f'<text x="{x + 12}" y="210" font-size="10.5" fill="{t["muted"]}">{esc(lab)}</text>'
        )
    chips, cx = "", 24
    for s in p["stack"]:
        w = len(s) * 6.3 + 18
        if cx + w > W - 24:
            break
        chips += (
            f'<rect x="{cx}" y="234" width="{w:.0f}" height="20" rx="10" fill="{tint}" fill-opacity="0.12" stroke="{tint}" stroke-opacity="0.35"/>'
            f'<text x="{cx + w / 2:.0f}" y="248" text-anchor="middle" class="mono" font-size="10.5" fill="{t["text"]}">{esc(s)}</text>'
        )
        cx += w + 6
    pill_w = len(p["status"]) * 7.4 + 30
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(p['name'])}: {esc(p['kicker'])}">
  <title>{esc(p['name'])}</title>
  <style>
    text {{ font-family: {SANS}; }} .mono {{ font-family: {MONO}; }}
    .dot {{ animation: pulse 1.8s ease-in-out infinite; }}
    .sheen {{ animation: sheen 6s ease-in-out infinite; }}
    @keyframes pulse {{ 0%,100% {{ opacity: .35; }} 50% {{ opacity: 1; }} }}
    @keyframes sheen {{ 0%,100% {{ opacity: .55; }} 50% {{ opacity: 1; }} }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
  </style>
  <defs>
    <radialGradient id="g" cx="0" cy="0" r="1">
      <stop offset="0" stop-color="{tint}" stop-opacity="{0.22 if dark else 0.14}"/><stop offset="1" stop-color="{tint}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="{tint}"/><stop offset="1" stop-color="{tint}" stop-opacity="0"/></linearGradient>
    <clipPath id="c"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14"/></clipPath>
  </defs>
  <g clip-path="url(#c)">
    <rect width="{W}" height="{H}" fill="{t['panel']}"/>
    <rect class="sheen" width="{W}" height="{H}" fill="url(#g)"/>
    <rect width="{W}" height="3" fill="url(#bar)"/>
  </g>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14" fill="none" stroke="{t['border']}" stroke-width="1.2"/>

  <rect x="{W - 24 - pill_w:.0f}" y="24" width="{pill_w:.0f}" height="22" rx="11" fill="{sc}" fill-opacity="0.12" stroke="{sc}" stroke-opacity="0.45"/>
  <circle class="dot" cx="{W - 24 - pill_w + 13:.0f}" cy="35" r="3.5" fill="{sc}"/>
  <text x="{W - 24 - pill_w + 23:.0f}" y="39" class="mono" font-size="11" font-weight="700" fill="{sc}">{p['status'].upper()}</text>

  <text x="24" y="52" font-size="25" font-weight="800" fill="{t['text']}" letter-spacing="-0.3">{esc(p['name'])}</text>
  <text x="24" y="78" font-size="13" font-weight="600" fill="{tint}">{esc(p['kicker'])}</text>
  {desc_svg}
  {metrics}
  {chips}
</svg>"""


# ─────────────────────────────────────────────────────────── now building ──

def pipeline(t: dict) -> str:
    W, H = 1000, 190
    stages = [
        ("claim", "a real-world statement"),
        ("retrieve", "live web evidence"),
        ("grade", "CRAG: trust, then verify"),
        ("recall", "ExpRAG: learn from past runs"),
        ("verdict", "grounded, cited answer"),
    ]
    n = len(stages)
    bw, bh, y = 150, 54, 78
    gap = (W - 2 * 40 - n * bw) / (n - 1)
    xs = [40 + i * (bw + gap) for i in range(n)]
    cycle = 6.0
    boxes, links = "", ""
    for i, (name, cap) in enumerate(stages):
        x = xs[i]
        b0 = i / n
        b1 = min(b0 + 0.18, 1)
        col = t["accent2"] if i == n - 1 else t["accent"]
        boxes += f"""
    <rect x="{x:.0f}" y="{y}" width="{bw}" height="{bh}" rx="10" fill="{t['panel2']}" stroke="{t['border']}" stroke-width="1.5">
      <animate attributeName="stroke" dur="{cycle}s" repeatCount="indefinite"
               values="{t['border']};{col};{col};{t['border']};{t['border']}" keyTimes="0;{b0:.3f};{b1:.3f};{min(b1 + 0.08, 0.999):.3f};1"/>
    </rect>
    <text x="{x + 16:.0f}" y="{y + 22}" class="mono" font-size="11" fill="{t['muted']}">0{i + 1}</text>
    <text x="{x + 16:.0f}" y="{y + 41}" class="mono" font-size="16" font-weight="700" fill="{t['text']}">{name}</text>
    <text x="{x + bw / 2:.0f}" y="{y + bh + 24}" text-anchor="middle" font-size="12" fill="{t['muted']}">{esc(cap)}</text>"""
        if i < n - 1:
            x1, x2 = x + bw, xs[i + 1]
            links += f'<line x1="{x1:.0f}" y1="{y + bh / 2}" x2="{x2:.0f}" y2="{y + bh / 2}" stroke="{t["faint"]}" stroke-width="2" stroke-dasharray="4 5"/>'
            links += f'<path d="M{x2 - 7:.0f} {y + bh / 2 - 5} L{x2 - 1:.0f} {y + bh / 2} L{x2 - 7:.0f} {y + bh / 2 + 5}" fill="none" stroke="{t["faint"]}" stroke-width="2"/>'
    path = f"M{xs[0] + bw / 2:.0f} {y + bh / 2} H{xs[-1] + bw / 2:.0f}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Now building VeriMem: claim, retrieve, grade, recall, verdict">
  <title>Now building: VeriMem</title>
  <style>
    text {{ font-family: {SANS}; }} .mono {{ font-family: {MONO}; }}
    .live {{ animation: pulse 1.6s ease-in-out infinite; }}
    @keyframes pulse {{ 0%,100% {{ opacity: .35; }} 50% {{ opacity: 1; }} }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
  </style>
  <defs><filter id="blur"><feGaussianBlur stdDeviation="4"/></filter></defs>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="{t['panel']}" stroke="{t['border']}" stroke-width="1.5"/>
  <circle class="live" cx="48" cy="40" r="5" fill="{t['accent2']}"/>
  <text x="62" y="45" class="mono" font-size="12.5" font-weight="700" fill="{t['accent2']}" letter-spacing="1.5">NOW BUILDING</text>
  <text x="182" y="45" font-size="15" font-weight="800" fill="{t['text']}">VeriMem</text>
  <text x="256" y="45" font-size="13" fill="{t['muted']}">· a fact-checking agent that grades its evidence before it trusts it</text>
  {links}
  {boxes}
  <g>
    <circle r="9" fill="{t['accent']}" opacity="0.5" filter="url(#blur)"><animateMotion dur="{cycle}s" repeatCount="indefinite" path="{path}" keyPoints="0;1;1" keyTimes="0;0.85;1" calcMode="linear"/></circle>
    <circle r="4" fill="{t['accent']}"><animateMotion dur="{cycle}s" repeatCount="indefinite" path="{path}" keyPoints="0;1;1" keyTimes="0;0.85;1" calcMode="linear"/></circle>
  </g>
</svg>"""


# ───────────────────────────────────────────────────────────── activity ──

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}"""


def fetch_stats(token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-readme-renderer"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise RuntimeError(data["errors"])
    u = data["data"]["user"]
    repos = u["repositories"]
    # Each repo counts once: its weight of 1 is split across its languages by
    # their share of that repo's code, so one giant repo can't swamp the bar.
    skip = {"HTML", "CSS", "Jupyter Notebook", "Dockerfile", "Shell", "Makefile", "TeX"}
    langs: dict[str, list] = {}
    for node in repos["nodes"]:
        edges = [e for e in node["languages"]["edges"] if e["node"]["name"] not in skip]
        repo_total = sum(e["size"] for e in edges)
        for e in edges:
            name = e["node"]["name"]
            langs.setdefault(name, [0.0, e["node"]["color"] or "#8B949E"])[0] += e["size"] / repo_total
    days = [d for w in u["contributionsCollection"]["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    return dict(
        repos=repos["totalCount"],
        stars=sum(n["stargazerCount"] for n in repos["nodes"]),
        followers=u["followers"]["totalCount"],
        total=u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        weeks=u["contributionsCollection"]["contributionCalendar"]["weeks"],
        days=days,
        langs=sorted(langs.items(), key=lambda kv: -kv[1][0]),
    )


def streaks(days: list[dict]) -> tuple[int, int]:
    counts = [d["contributionCount"] for d in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    cur, i = 0, len(counts) - 1
    if i >= 0 and counts[i] == 0:  # today may simply not have started yet
        i -= 1
    while i >= 0 and counts[i]:
        cur += 1
        i -= 1
    return cur, longest


def activity(s: dict, t: dict, dark: bool) -> str:
    W, H = 1000, 300
    cur, longest = streaks(s["days"])
    busiest = max(s["days"], key=lambda d: d["contributionCount"])
    tiles = [
        (f"{s['total']:,}", "contributions · 12 mo"),
        (f"{cur}d", "current streak"),
        (f"{longest}d", "longest streak"),
        (f"{s['repos']}", "public repos"),
    ]
    tiles_svg = ""
    for i, (v, lab) in enumerate(tiles):
        x = 28 + (i % 2) * 178
        y = 64 + (i // 2) * 86
        tiles_svg += (
            f'<rect x="{x}" y="{y}" width="166" height="74" rx="10" fill="{t["panel2"]}" stroke="{t["border"]}"/>'
            f'<text x="{x + 16}" y="{y + 36}" font-size="26" font-weight="800" fill="{t["text"]}">{esc(v)}</text>'
            f'<text x="{x + 16}" y="{y + 58}" font-size="11.5" fill="{t["muted"]}">{esc(lab)}</text>'
        )

    # heatmap: last 52 weeks, swept in column by column
    weeks = s["weeks"][-52:]
    nonzero = sorted(d["contributionCount"] for w in weeks for d in w["contributionDays"] if d["contributionCount"])
    def q(p: float) -> int:
        return nonzero[min(len(nonzero) - 1, int(p * len(nonzero)))] if nonzero else 1
    th = [q(0.25), q(0.5), q(0.75)]
    ops = [0.28, 0.5, 0.75, 1.0]
    cell, gap = 9, 2.2
    x0, y0 = 400, 76
    cells = ""
    for wi, w in enumerate(weeks):
        for d in w["contributionDays"]:
            dow = dt.date.fromisoformat(d["date"]).isoweekday() % 7
            c = d["contributionCount"]
            x = x0 + wi * (cell + gap)
            y = y0 + dow * (cell + gap)
            if c == 0:
                fill, op = t["empty"], 1
            else:
                lvl = sum(c > v for v in th)
                fill, op = t["accent"], ops[lvl]
            cells += (
                f'<rect class="c" x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2" fill="{fill}" '
                f'fill-opacity="{op}" style="animation-delay:{wi * 0.025:.3f}s"><title>{d["date"]}: {c}</title></rect>'
            )
    months, last = "", None
    for wi, w in enumerate(weeks):
        m = dt.date.fromisoformat(w["contributionDays"][0]["date"]).strftime("%b")
        first = dt.date.fromisoformat(w["contributionDays"][0]["date"])
        if m != last:
            if wi < 50 and (wi > 0 or first.day < 14):  # skip a stub month at the left edge
                months += f'<text x="{x0 + wi * (cell + gap):.0f}" y="{y0 - 8}" font-size="10" fill="{t["muted"]}">{m}</text>'
            last = m
    hm_w = 52 * (cell + gap)
    legend = f'<text x="{x0}" y="{y0 + 7 * (cell + gap) + 16}" font-size="10.5" fill="{t["muted"]}">busiest day: {busiest["contributionCount"]} on {dt.date.fromisoformat(busiest["date"]).strftime("%d %b %Y")}</text>'
    lx = x0 + hm_w - 5 * (cell + 3) - 60
    legend += f'<text x="{lx - 6}" y="{y0 + 7 * (cell + gap) + 16}" text-anchor="end" font-size="10.5" fill="{t["muted"]}">less</text>'
    for i, (f, o) in enumerate([(t["empty"], 1)] + [(t["accent"], o) for o in ops]):
        legend += f'<rect x="{lx + i * (cell + 3)}" y="{y0 + 7 * (cell + gap) + 8}" width="{cell}" height="{cell}" rx="2" fill="{f}" fill-opacity="{o}"/>'
    legend += f'<text x="{lx + 5 * (cell + 3) + 4}" y="{y0 + 7 * (cell + gap) + 16}" font-size="10.5" fill="{t["muted"]}">more</text>'

    # language bar
    top = s["langs"][:6]
    other = sum(v[0] for _, v in s["langs"][6:])
    total = sum(v[0] for _, v in top) + other or 1
    segs = top + ([("Other", [other, t["faint"]])] if other else [])
    bar, lg = "", ""
    bx, bw, by = 28, W - 56, 248
    x = bx
    lgx = bx
    for name, (size, color) in segs:
        w = bw * size / total
        bar += f'<rect x="{x:.1f}" y="{by}" width="{max(w, 0.1):.1f}" height="10" fill="{color}"/>'
        x += w
        pct = 100 * size / total
        label = f"{name} {pct:.1f}%"
        lg += f'<circle cx="{lgx + 5}" cy="{by + 30}" r="5" fill="{color}"/><text x="{lgx + 15}" y="{by + 34}" font-size="11.5" fill="{t["muted"]}">{esc(label)}</text>'
        lgx += 22 + len(label) * 6.6
    updated = dt.datetime.now(dt.timezone.utc).strftime("%d %b %Y")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub activity for {LOGIN}: {s['total']} contributions in the last year">
  <title>GitHub activity · {LOGIN}</title>
  <style>
    text {{ font-family: {SANS}; }} .mono {{ font-family: {MONO}; }}
    .c {{ animation: in .5s ease-out both; }}
    @keyframes in {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
  </style>
  <defs><clipPath id="bar"><rect x="{bx}" y="{by}" width="{bw}" height="10" rx="5"/></clipPath></defs>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="{t['panel']}" stroke="{t['border']}" stroke-width="1.5"/>
  <text x="28" y="40" class="mono" font-size="12.5" font-weight="700" fill="{t['accent']}" letter-spacing="1.5">GITHUB ACTIVITY</text>
  <text x="{W - 28}" y="40" text-anchor="end" class="mono" font-size="11" fill="{t['muted']}">auto-updated daily · last run {updated}</text>
  {tiles_svg}
  {months}
  {cells}
  {legend}
  <g clip-path="url(#bar)">{bar}</g>
  {lg}
</svg>"""


# ─────────────────────────────────────────────────────────────── blog ──

def update_blog() -> None:
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    start, end = "<!-- BLOG:START -->", "<!-- BLOG:END -->"
    if start not in text:
        return
    try:
        with urllib.request.urlopen(urllib.request.Request(FEED, headers={"User-Agent": "profile-readme-renderer"}), timeout=20) as r:
            root = ET.fromstring(r.read())
    except Exception as e:  # keep whatever is there if the feed is down
        print(f"  blog feed skipped: {e}")
        return
    items = []
    for it in root.iter("item"):
        title = it.findtext("title", "").strip()
        link = it.findtext("link", "").strip()
        date = it.findtext("pubDate", "").strip()
        summary = it.findtext("description", "").strip()
        try:
            d = dt.datetime.strptime(date[:16], "%a, %d %b %Y").strftime("%d %b %Y")
        except ValueError:
            d = ""
        items.append((title, link, d, summary))
    items = items[:5]
    if items:
        body = "\n".join(
            f"- **[{t}]({l})** &nbsp;<sub>{d}</sub><br/><sub>{html.escape(s, quote=False)}</sub>" for t, l, d, s in items
        )
    else:
        body = "- *First post coming soon.*"
    before, rest = text.split(start, 1)
    _, after = rest.split(end, 1)
    readme.write_text(f"{before}{start}\n{body}\n{end}{after}", encoding="utf-8")
    print(f"  blog: {len(items)} post(s)")


def main() -> None:
    for name, t in THEMES.items():
        dark = name == "dark"
        write(f"header-{name}.svg", header(t))
        write(f"now-building-{name}.svg", pipeline(t))
        for p in PROJECTS:
            write(f"card-{p['slug']}-{name}.svg", card(p, t, dark))
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        try:
            s = fetch_stats(token)
            for name, t in THEMES.items():
                write(f"activity-{name}.svg", activity(s, t, name == "dark"))
        except Exception as e:
            print(f"  activity skipped: {e}", file=sys.stderr)
    else:
        print("  activity skipped: no GITHUB_TOKEN")
    update_blog()


if __name__ == "__main__":
    main()
