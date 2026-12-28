#!/usr/bin/env python3
"""Generate custom dual-theme (dark & light) SVG components for rukundo-joe's GitHub profile README.

Reads live GitHub contribution stats from either:
  1. A local JSON file passed via --stats-json (e.g. /tmp/gh-contrib.json), or
  2. The GitHub GraphQL API when GITHUB_TOKEN is set in the environment.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = REPO_ROOT / "assets"

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "canvas": "#0D1117",
        "surface": "#121816",
        "surface_alt": "#161E1B",
        "border": "#222E28",
        "border_strong": "#2C3D34",
        "primary": "#2CBF82",
        "primary_soft": "#166350",
        "primary_tint": "rgba(44, 191, 130, 0.10)",
        "ink": "#F0F6FC",
        "muted": "#8F9F96",
        "subtle": "#5B6D64",
        "grid": "#1B2420",
        "pill_bg": "#18221E",
        "pill_border": "#26352E",
        "pill_ink": "#C9D8D0",
        "badge_bg": "#142921",
        "badge_ink": "#3DD696",
    },
    "light": {
        "canvas": "#E9F0E6",
        "surface": "#FFFFFF",
        "surface_alt": "#F4F8F2",
        "border": "#D7E3D9",
        "border_strong": "#C3D6C7",
        "primary": "#166350",
        "primary_soft": "#2CBF82",
        "primary_tint": "rgba(22, 99, 80, 0.08)",
        "ink": "#0F1F1A",
        "muted": "#52635B",
        "subtle": "#7B8F85",
        "grid": "#E2EBE4",
        "pill_bg": "#F4F8F2",
        "pill_border": "#D7E3D9",
        "pill_ink": "#1C352B",
        "badge_bg": "#E2F2EA",
        "badge_ink": "#166350",
    },
}

FONT_SANS = "ui-sans-serif, -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace"

SYSTEMS = [
    {
        "slug": "axk",
        "index": "01",
        "tag": "CO-FOUNDER / CTO",
        "title": "AXK Network",
        "url_label": "axk.org",
        "line1": "Programmable trust and verification layer",
        "line2": "for global commodity trade and finance.",
        "stack": "Frappe · Rust · XRPL · AI",
        "status": "ACTIVE",
    },
    {
        "slug": "ebuzima",
        "index": "02",
        "tag": "SYSTEMS & PERF",
        "title": "eBuzima EMR",
        "url_label": "spiderbit.rw",
        "line1": "National-scale hospital and clinic EMR",
        "line2": "infrastructure across Rwanda.",
        "stack": "Frappe · MariaDB · FHIR · k6",
        "status": "PRODUCTION",
    },
    {
        "slug": "nabuh",
        "index": "03",
        "tag": "FOUNDER / PRODUCT",
        "title": "Nabuh",
        "url_label": "nabuh.com",
        "line1": "Executive AI assistant and workflow",
        "line2": "automation engine built for operators.",
        "stack": "Vue 3 · Frappe · Agents",
        "status": "BUILDING",
    },
    {
        "slug": "capstone",
        "index": "04",
        "tag": "OPEN SOURCE",
        "title": "Trade Verification Core",
        "url_label": "github.com/rukundo-joe",
        "line1": "Open verification and settlement rails",
        "line2": "for cross-border agricultural trade.",
        "stack": "Soroban · Stellar · Frappe",
        "status": "PUBLIC",
    },
]

STACK_COLUMNS = [
    {
        "index": "01",
        "label": "PRODUCT & WEB",
        "items": [
            "TypeScript / Next.js",
            "Vue 3 / React Native",
            "Python / Frappe",
            "Swift / Expo",
        ],
    },
    {
        "index": "02",
        "label": "SYSTEMS & RAILS",
        "items": [
            "Rust / Axum / SeaORM",
            "Go / Kafka / gRPC",
            "XRPL / Soroban / EVM",
            "FHIR / REST / GraphQL",
        ],
    },
    {
        "index": "03",
        "label": "AI & LOCAL ML",
        "items": [
            "MLX / LoRA / Ollama",
            "RAG / Vector Search",
            "Multilingual NLP",
            "Autonomous Agents",
        ],
    },
    {
        "index": "04",
        "label": "DATA & INFRA",
        "items": [
            "PostgreSQL / MariaDB",
            "Redis / Docker / GCP",
            "Terraform / Ansible",
            "Grafana / Loki / k6",
        ],
    },
]

LINKS = [
    {"slug": "axk", "label": "axk.org", "kind": "WEB"},
    {"slug": "linkedin", "label": "LinkedIn", "kind": "NET"},
    {"slug": "x", "label": "@ruk_iam18", "kind": "X"},
    {"slug": "email", "label": "dev@axk.org", "kind": "MAIL"},
]


def esc(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def fetch_github_stats(username: str, token: str) -> dict[str, Any]:
    query = """
    query($login: String!) {
      user(login: $login) {
        repositories(privacy: PUBLIC) { totalCount }
        contributionsCollection {
          totalCommitContributions
          restrictedContributionsCount
          totalPullRequestContributions
          totalRepositoryContributions
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionCount
                date
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "rukundo-joe-profile-generator",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode())


def parse_stats(raw: dict[str, Any]) -> dict[str, Any]:
    user = raw["data"]["user"]
    contrib = user["contributionsCollection"]
    cal = contrib["contributionCalendar"]
    weeks = [
        sum(day["contributionCount"] for day in w["contributionDays"])
        for w in cal["weeks"]
    ]
    # Keep trailing 52 weeks for clean geometry
    weeks = weeks[-52:] if len(weeks) >= 52 else weeks
    public_repos = user.get("repositories", {}).get("totalCount", 35)
    return {
        "total_contributions": cal["totalContributions"],
        "public_repos": public_repos,
        "peak_week": max(weeks) if weeks else 0,
        "active_weeks": sum(1 for w in weeks if w > 0),
        "weeks": weeks,
        "updated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
    }


def render_hero(theme_name: str, stats: dict[str, Any]) -> str:
    t = THEMES[theme_name]
    total_fmt = f"{stats['total_contributions']:,}"
    is_light = theme_name == "light"
    outer_bg = t["canvas"]
    card_fill = t["surface"]

    # Subtle architectural dot matrix framed cleanly inside the right header band
    dots = []
    for row in range(5):
        for col in range(8):
            cx = 626 + col * 24
            cy = 88 + row * 26
            op = 0.20 if (row + col) % 3 == 0 else 0.08
            dots.append(f'<circle cx="{cx}" cy="{cy}" r="1.4" fill="{t["primary"]}" opacity="{op:.2f}"/>')
    dots_svg = "\n    ".join(dots)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="840" height="248" viewBox="0 0 840 248" fill="none" role="img" aria-label="Joseph B. Rukundo, Co-Founder and CTO at AXK Network">
  <style>
    .sans {{ font-family: {FONT_SANS}; }}
    .mono {{ font-family: {FONT_MONO}; }}
    @keyframes pulse {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.35; }}
    }}
    .live-dot {{ animation: pulse 2.6s ease-in-out infinite; }}
    @media (prefers-reduced-motion: reduce) {{
      .live-dot {{ animation: none; }}
    }}
  </style>

  <!-- Outer container -->
  <rect x="0.5" y="0.5" width="839" height="247" rx="16" fill="{outer_bg if is_light else card_fill}" stroke="{t['border']}"/>
  {f'<rect x="12.5" y="12.5" width="815" height="223" rx="12" fill="{card_fill}" stroke="{t["border"]}"/>' if is_light else ''}

  <!-- Architectural dot field -->
  <g>
    {dots_svg}
  </g>

  <!-- Top editorial bar -->
  <text x="36" y="44" class="mono" font-size="10.5" font-weight="600" letter-spacing="1.8" fill="{t['subtle']}">01 / PROFILE</text>

  <circle cx="634" cy="40.5" r="3.5" fill="{t['primary']}" class="live-dot"/>
  <text x="646" y="44" class="mono" font-size="10.5" font-weight="500" letter-spacing="1.2" fill="{t['muted']}">KIGALI, RWANDA · CAT</text>

  <!-- Hairline divider -->
  <line x1="36" y1="58" x2="804" y2="58" stroke="{t['border']}" stroke-width="1"/>

  <!-- Main identity block -->
  <text x="36" y="106" class="sans" font-size="34" font-weight="700" letter-spacing="-0.9" fill="{t['ink']}">Joseph B. Rukundo</text>
  <text x="36" y="132" class="sans" font-size="14.5" font-weight="600" fill="{t['primary']}">Co-Founder &amp; CTO, AXK Network</text>

  <text x="36" y="162" class="sans" font-size="13.5" font-weight="400" fill="{t['muted']}">Building verification rails for global commodity trade, national-scale health</text>
  <text x="36" y="182" class="sans" font-size="13.5" font-weight="400" fill="{t['muted']}">systems, and local-first AI software out of Kigali.</text>

  <!-- Bottom focus pills -->
  <g transform="translate(36, 200)">
    <rect x="0" y="0" width="128" height="24" rx="12" fill="{t['pill_bg']}" stroke="{t['pill_border']}"/>
    <text x="64" y="15.5" text-anchor="middle" class="mono" font-size="10" font-weight="500" letter-spacing="0.6" fill="{t['pill_ink']}">SYSTEMS ARCH</text>

    <rect x="136" y="0" width="126" height="24" rx="12" fill="{t['pill_bg']}" stroke="{t['pill_border']}"/>
    <text x="199" y="15.5" text-anchor="middle" class="mono" font-size="10" font-weight="500" letter-spacing="0.6" fill="{t['pill_ink']}">PRODUCT &amp; UI</text>

    <rect x="270" y="0" width="114" height="24" rx="12" fill="{t['pill_bg']}" stroke="{t['pill_border']}"/>
    <text x="327" y="15.5" text-anchor="middle" class="mono" font-size="10" font-weight="500" letter-spacing="0.6" fill="{t['pill_ink']}">LOCAL-FIRST AI</text>
  </g>

  <!-- Right stat panel -->
  <rect x="612" y="76" width="192" height="148" rx="12" fill="{t['surface_alt']}" stroke="{t['border']}"/>
  <text x="630" y="101" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.4" fill="{t['subtle']}">12M OUTPUT</text>
  <text x="630" y="142" class="sans" font-size="34" font-weight="700" letter-spacing="-1.2" fill="{t['ink']}">{total_fmt}</text>
  <text x="630" y="162" class="sans" font-size="12" font-weight="500" fill="{t['muted']}">GitHub contributions</text>
  <line x1="630" y1="178" x2="786" y2="178" stroke="{t['border']}" stroke-width="1"/>
  <text x="630" y="200" class="mono" font-size="10" font-weight="600" fill="{t['primary']}">{stats['active_weeks']}/52 WKS ACTIVE</text>
</svg>
'''


def render_section_header(theme_name: str, index: str, title: str, right_label: str) -> str:
    t = THEMES[theme_name]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="840" height="36" viewBox="0 0 840 36" fill="none" role="img" aria-label="{esc(title)}">
  <style>
    .mono {{ font-family: {FONT_MONO}; }}
  </style>
  <text x="2" y="21" class="mono" font-size="10.5" font-weight="600" letter-spacing="1.8" fill="{t['primary']}">{esc(index)} / {esc(title)}</text>
  <text x="838" y="21" text-anchor="end" class="mono" font-size="10" font-weight="500" letter-spacing="1.2" fill="{t['subtle']}">{esc(right_label)}</text>
  <line x1="0" y1="32" x2="840" y2="32" stroke="{t['border']}" stroke-width="1"/>
</svg>
'''


def render_system_card(theme_name: str, item: dict[str, str], side: str) -> str:
    t = THEMES[theme_name]
    # 420px outer width with 6px inner gutter so two 49.8% cards align edge-to-edge with 840px rows
    x0 = 0.5 if side == "left" else 6.5
    card_w = 413
    ox = 0 if side == "left" else 6
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="420" height="156" viewBox="0 0 420 156" fill="none" role="img" aria-label="{esc(item['title'])}">
  <style>
    .sans {{ font-family: {FONT_SANS}; }}
    .mono {{ font-family: {FONT_MONO}; }}
  </style>
  <rect x="{x0}" y="0.5" width="{card_w}" height="155" rx="14" fill="{t['surface']}" stroke="{t['border']}"/>

  <!-- Header row -->
  <text x="{22 + ox}" y="29" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.3" fill="{t['subtle']}">{esc(item['index'])} · {esc(item['tag'])}</text>
  <rect x="{316 + ox}" y="15" width="76" height="20" rx="10" fill="{t['badge_bg']}"/>
  <text x="{354 + ox}" y="28.5" text-anchor="middle" class="mono" font-size="9" font-weight="600" letter-spacing="0.8" fill="{t['badge_ink']}">{esc(item['status'])}</text>

  <!-- Title -->
  <text x="{22 + ox}" y="62" class="sans" font-size="19" font-weight="700" letter-spacing="-0.4" fill="{t['ink']}">{esc(item['title'])}</text>

  <!-- Description -->
  <text x="{22 + ox}" y="88" class="sans" font-size="12.5" font-weight="400" fill="{t['muted']}">{esc(item['line1'])}</text>
  <text x="{22 + ox}" y="106" class="sans" font-size="12.5" font-weight="400" fill="{t['muted']}">{esc(item['line2'])}</text>

  <!-- Footer -->
  <line x1="{22 + ox}" y1="122" x2="{392 + ox}" y2="122" stroke="{t['border']}" stroke-width="1"/>
  <text x="{22 + ox}" y="141" class="mono" font-size="10" font-weight="500" fill="{t['subtle']}">{esc(item['stack'])}</text>
  <text x="{392 + ox}" y="141" text-anchor="end" class="mono" font-size="10" font-weight="600" fill="{t['primary']}">{esc(item['url_label'])} ↗</text>
</svg>
'''


def render_stack(theme_name: str) -> str:
    t = THEMES[theme_name]
    col_width = 196
    start_x = 28
    cols_svg = []

    for i, col in enumerate(STACK_COLUMNS):
        x = start_x + i * col_width
        if i > 0:
            div_x = x - 14
            cols_svg.append(
                f'<line x1="{div_x}" y1="68" x2="{div_x}" y2="190" stroke="{t["border"]}" stroke-width="1"/>'
            )
        cols_svg.append(
            f'<text x="{x}" y="82" class="mono" font-size="10" font-weight="600" letter-spacing="1.2" fill="{t["primary"]}">{esc(col["index"])} · {esc(col["label"])}</text>'
        )
        for j, item in enumerate(col["items"]):
            y = 110 + j * 24
            cols_svg.append(
                f'<text x="{x}" y="{y}" class="sans" font-size="13" font-weight="500" fill="{t["ink"] if j == 0 else t["muted"]}">{esc(item)}</text>'
            )

    body = "\n  ".join(cols_svg)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="840" height="212" viewBox="0 0 840 212" fill="none" role="img" aria-label="Engineering Stack">
  <style>
    .sans {{ font-family: {FONT_SANS}; }}
    .mono {{ font-family: {FONT_MONO}; }}
  </style>
  <rect x="0.5" y="0.5" width="839" height="211" rx="16" fill="{t['surface']}" stroke="{t['border']}"/>

  <text x="28" y="34" class="mono" font-size="10.5" font-weight="600" letter-spacing="1.8" fill="{t['subtle']}">03 / ENGINEERING STACK</text>
  <text x="812" y="34" text-anchor="end" class="mono" font-size="10" font-weight="500" letter-spacing="1.2" fill="{t['subtle']}">END-TO-END OWNERSHIP</text>
  <line x1="28" y1="48" x2="812" y2="48" stroke="{t['border']}" stroke-width="1"/>

  {body}
</svg>
'''


def render_telemetry(theme_name: str, stats: dict[str, Any]) -> str:
    t = THEMES[theme_name]
    weeks = stats["weeks"] or [0] * 52
    max_w = max(weeks) or 1

    # Chart bounding box (right panel)
    chart_x = 286
    chart_y = 74
    chart_w = 524
    chart_h = 92
    n = len(weeks)
    step_x = chart_w / max(n - 1, 1)

    pts = []
    for idx, val in enumerate(weeks):
        px = chart_x + idx * step_x
        # Sqrt scaling keeps both high-velocity spikes and regular weeks legible
        norm = (val / max_w) ** 0.65 if val > 0 else 0.0
        py = chart_y + chart_h - norm * (chart_h - 8)
        pts.append((px, py))

    line_d = " ".join(
        f"{'M' if i == 0 else 'L'} {x:.1f} {y:.1f}" for i, (x, y) in enumerate(pts)
    )
    area_d = (
        line_d
        + f" L {pts[-1][0]:.1f} {chart_y + chart_h:.1f} L {pts[0][0]:.1f} {chart_y + chart_h:.1f} Z"
    )
    last_x, last_y = pts[-1]

    # Subtle horizontal gridlines
    grid_lines = "\n  ".join(
        f'<line x1="{chart_x}" y1="{chart_y + i * (chart_h / 3):.1f}" x2="{chart_x + chart_w}" y2="{chart_y + i * (chart_h / 3):.1f}" stroke="{t["grid"]}" stroke-width="1"/>'
        for i in range(4)
    )

    total_fmt = f"{stats['total_contributions']:,}"
    peak_fmt = f"{stats['peak_week']:,}"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="840" height="200" viewBox="0 0 840 200" fill="none" role="img" aria-label="Commit velocity across the last 52 weeks">
  <defs>
    <linearGradient id="areaGrad-{theme_name}" x1="0" y1="{chart_y}" x2="0" y2="{chart_y + chart_h}" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['primary']}" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="{t['primary']}" stop-opacity="0.00"/>
    </linearGradient>
  </defs>
  <style>
    .sans {{ font-family: {FONT_SANS}; }}
    .mono {{ font-family: {FONT_MONO}; }}
    @keyframes pulseDot {{
      0%, 100% {{ r: 4; opacity: 1; }}
      50% {{ r: 5.5; opacity: 0.6; }}
    }}
    .end-dot {{ animation: pulseDot 2.4s ease-in-out infinite; }}
    @media (prefers-reduced-motion: reduce) {{
      .end-dot {{ animation: none; }}
    }}
  </style>

  <rect x="0.5" y="0.5" width="839" height="199" rx="16" fill="{t['surface']}" stroke="{t['border']}"/>

  <!-- Header -->
  <text x="28" y="34" class="mono" font-size="10.5" font-weight="600" letter-spacing="1.8" fill="{t['subtle']}">04 / COMMIT VELOCITY</text>
  <text x="812" y="34" text-anchor="end" class="mono" font-size="10" font-weight="500" letter-spacing="1.2" fill="{t['subtle']}">TRAILING 52 WEEKS · UPDATED {esc(stats['updated_at'])}</text>
  <line x1="28" y1="48" x2="812" y2="48" stroke="{t['border']}" stroke-width="1"/>

  <!-- Left metric column -->
  <text x="28" y="84" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.2" fill="{t['subtle']}">CONTRIBUTIONS (12M)</text>
  <text x="28" y="120" class="sans" font-size="32" font-weight="700" letter-spacing="-1.0" fill="{t['ink']}">{total_fmt}</text>

  <text x="28" y="152" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.0" fill="{t['subtle']}">PEAK WEEK</text>
  <text x="28" y="172" class="sans" font-size="16" font-weight="700" fill="{t['primary']}">{peak_fmt}</text>

  <text x="142" y="152" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.0" fill="{t['subtle']}">PUBLIC REPOS</text>
  <text x="142" y="172" class="sans" font-size="16" font-weight="700" fill="{t['ink']}">{stats['public_repos']}</text>

  <!-- Vertical separator -->
  <line x1="258" y1="68" x2="258" y2="176" stroke="{t['border']}" stroke-width="1"/>

  <!-- Sparkline chart -->
  {grid_lines}
  <path d="{area_d}" fill="url(#areaGrad-{theme_name})"/>
  <path d="{line_d}" stroke="{t['primary']}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>
  <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="4" fill="{t['primary']}" class="end-dot"/>
  <text x="{chart_x}" y="182" class="mono" font-size="9" fill="{t['subtle']}">52W AGO</text>
  <text x="{chart_x + chart_w}" y="182" text-anchor="end" class="mono" font-size="9" fill="{t['subtle']}">NOW</text>
</svg>
'''


def render_link_pill(theme_name: str, link: dict[str, str], idx: int) -> str:
    t = THEMES[theme_name]
    # 210px outer width with balanced gutters so 4 x 25% pills span 840px cleanly
    x0 = 0.5 if idx == 0 else (4.5 if idx in (1, 2) else 8.5)
    w = 201
    ox = x0 - 0.5
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="210" height="40" viewBox="0 0 210 40" fill="none" role="img" aria-label="{esc(link['label'])}">
  <style>
    .sans {{ font-family: {FONT_SANS}; }}
    .mono {{ font-family: {FONT_MONO}; }}
  </style>
  <rect x="{x0}" y="0.5" width="{w}" height="39" rx="10" fill="{t['surface']}" stroke="{t['border']}"/>
  <text x="{16 + ox}" y="23.5" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.2" fill="{t['primary']}">{esc(link['kind'])}</text>
  <text x="{58 + ox}" y="24" class="sans" font-size="12.5" font-weight="600" fill="{t['ink']}">{esc(link['label'])}</text>
  <text x="{185 + ox}" y="24" text-anchor="end" class="mono" font-size="11" fill="{t['subtle']}">↗</text>
</svg>
'''


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stats-json", type=Path, default=None)
    parser.add_argument("--username", default="rukundo-joe")
    args = parser.parse_args()

    if args.stats_json and args.stats_json.exists():
        raw = json.loads(args.stats_json.read_text())
    else:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if not token:
            raise SystemExit("Provide --stats-json or set GITHUB_TOKEN")
        raw = fetch_github_stats(args.username, token)

    stats = parse_stats(raw)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    for theme in ("dark", "light"):
        (ASSETS_DIR / f"hero-{theme}.svg").write_text(render_hero(theme, stats))
        (ASSETS_DIR / f"header-systems-{theme}.svg").write_text(
            render_section_header(theme, "02", "ACTIVE SYSTEMS", "LIVE PRODUCTS & INFRA")
        )
        for idx, item in enumerate(SYSTEMS):
            side = "left" if idx % 2 == 0 else "right"
            (ASSETS_DIR / f"card-{item['slug']}-{theme}.svg").write_text(
                render_system_card(theme, item, side)
            )
        (ASSETS_DIR / f"stack-{theme}.svg").write_text(render_stack(theme))
        (ASSETS_DIR / f"telemetry-{theme}.svg").write_text(render_telemetry(theme, stats))
        for idx, link in enumerate(LINKS):
            (ASSETS_DIR / f"link-{link['slug']}-{theme}.svg").write_text(
                render_link_pill(theme, link, idx)
            )

    print(
        f"Generated SVGs in {ASSETS_DIR} "
        f"(total={stats['total_contributions']}, peak={stats['peak_week']}, repos={stats['public_repos']})"
    )


if __name__ == "__main__":
    main()
