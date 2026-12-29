#!/usr/bin/env python3
"""Fetch El's Chess.com ratings from the public API and regenerate the widget SVG.

Runs in GitHub Actions (see update-chess-widget.yml). Output: Assets/chess-widget.svg
"""
import base64
import datetime
import json
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ACCOUNTS = ["mcqnx", "el-mcqq"]
FORMATS = [("chess_blitz", "Blitz"), ("chess_rapid", "Rapid")]
W, H = 480, 258


def fetch_stats(username: str) -> dict:
    req = urllib.request.Request(
        f"https://api.chess.com/pub/player/{username}/stats",
        headers={"User-Agent": "elmcq-chess-widget (github.com/Elmcq)"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


MONTHS = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def fetch_profile(username: str) -> dict:
    """Return avatar data URI plus joined / last-seen labels from the Chess.com API."""
    result = {"avatar_uri": "", "joined": "", "last_seen": "", "league": ""}
    try:
        req = urllib.request.Request(
            f"https://api.chess.com/pub/player/{username}",
            headers={"User-Agent": "elmcq-chess-widget (github.com/Elmcq)"},
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            profile = json.load(resp)
        result["league"] = profile.get("league", "")
        if profile.get("joined"):
            d = datetime.datetime.fromtimestamp(profile["joined"], datetime.timezone.utc)
            result["joined"] = f"Joined: {MONTHS[d.month - 1]} {d.year}"
        if profile.get("last_online"):
            d = datetime.datetime.fromtimestamp(profile["last_online"], datetime.timezone.utc)
            result["last_seen"] = f"Last seen: {d.day} {MONTHS[d.month - 1]} {d.year}"
        avatar_url = profile.get("avatar", "")
        if avatar_url:
            req = urllib.request.Request(
                avatar_url,
                headers={"User-Agent": "elmcq-chess-widget (github.com/Elmcq)"},
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                mime = resp.headers.get_content_type() or "image/jpeg"
            result["avatar_uri"] = f"data:{mime};base64," + base64.b64encode(raw).decode()
    except Exception:
        pass
    return result

def icon_svg(cx: float, cy: float, label: str) -> str:
    """Chess.com-style format icon, centered at (cx, cy)."""
    if label == "Blitz":
        # yellow lightning bolt
        pts = [(2, -8), (-4, 1), (-0.5, 1), (-2, 8), (4, -1), (0.5, -1)]
        points = " ".join(f"{cx + dx:.1f},{cy + dy:.1f}" for dx, dy in pts)
        return f'<polygon points="{points}" fill="#f7c948"/>'
    if label == "Rapid":
        # green stopwatch
        return (
            f'<rect x="{cx - 2:.1f}" y="{cy - 10:.1f}" width="4" height="3" rx="1" fill="#81b64c"/>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7.5" fill="#81b64c"/>'
            f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{cx:.1f}" y2="{cy - 4.5:.1f}" stroke="#ffffff" stroke-width="1.8" stroke-linecap="round"/>'
            f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{cx + 3.5:.1f}" y2="{cy + 1:.1f}" stroke="#ffffff" stroke-width="1.8" stroke-linecap="round"/>'
        )
    return ""



def main() -> None:
    cells_data = []
    for username in ACCOUNTS:
        stats = fetch_stats(username)
        display = "mcqnx" if username == "mcqnx" else "El-mcqq"
        for key, label in FORMATS:
            section = stats.get(key) or {}
            last = (section.get("last") or {}).get("rating")
            best = (section.get("best") or {}).get("rating")
            if last:
                record = section.get("record") or {}
                cells_data.append((display, label, int(last), int(best) if best else int(last),
                                   (int(record.get("win", 0)), int(record.get("draw", 0)), int(record.get("loss", 0)))))

    cells = []
    if cells_data:
        card_w, gap, y0, card_h = 106, 8, 92, 150
        for i, (account, label, rating, best, record) in enumerate(cells_data):
            x = 16 + i * (card_w + gap)
            cx = x + card_w / 2
            label_w = 34 if label == "Blitz" else 38
            icon_cx = cx - label_w / 2 - 6
            win, draw, loss = record
            cells.append(f"""
  <rect x="{x}" y="{y0}" width="{card_w}" height="{card_h}" rx="10" fill="#363636"/>
  <text x="{cx:.0f}" y="{y0 + 22}" class="sub" text-anchor="middle">{escape(account)}</text>
  {icon_svg(icon_cx, y0 + 44, label)}
  <text x="{cx + 8:.0f}" y="{y0 + 48}" class="label" text-anchor="middle">{escape(label)}</text>
  <text x="{cx:.0f}" y="{y0 + 88}" class="rating" text-anchor="middle">{rating}</text>
  <text x="{cx:.0f}" y="{y0 + 112}" class="sub" text-anchor="middle">Highest {best}</text>
  <text x="{cx:.0f}" y="{y0 + 134}" class="record" text-anchor="middle"><tspan fill="#81b64c">{win}</tspan><tspan fill="#ffffff"> / </tspan><tspan fill="#a7a6a2">{draw}</tspan><tspan fill="#ffffff"> / </tspan><tspan fill="#fa412d">{loss}</tspan></text>""")

    profile = fetch_profile("mcqnx")
    avatar_uri = profile["avatar_uri"]
    if avatar_uri:
        avatar_svg = (
            '<clipPath id="pp"><rect x="16" y="20" width="48" height="48" rx="12"/></clipPath>'
            f'<image href="{avatar_uri}" x="16" y="20" width="48" height="48" clip-path="url(#pp)" preserveAspectRatio="xMidYMid slice"/>'
        )
    else:
        avatar_svg = '<text x="24" y="58" class="piece">&#9822;</text>'

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Chess profile of Elmcq">
  <style>
    .title {{ font: 700 22px 'Segoe UI', Ubuntu, sans-serif; fill: #ffffff; }}
    .platform {{ font: 600 13px 'Segoe UI', Ubuntu, sans-serif; fill: #ffffff; }}
    .label {{ font: 600 12px 'Segoe UI', Ubuntu, sans-serif; fill: #ffffff; letter-spacing: 1px; }}
    .rating {{ font: 800 28px 'Segoe UI', Ubuntu, sans-serif; fill: #ffffff; }}
    .sub {{ font: 12px 'Segoe UI', Ubuntu, sans-serif; fill: #ffffff; }}
    .piece {{ font-size: 44px; fill: #ffffff; }}
    .record {{ font: 700 12px 'Segoe UI', Ubuntu, sans-serif; }}
  </style>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14" fill="#0d1117" stroke="#30363d"/>
  {avatar_svg}
  <text x="76" y="46" class="title">Elmcq</text>
  <g fill="#c0c0c0"><path d="M78 54 h14 l-1.5 7 a5.5 5.5 0 0 1 -11 0 z"/><path d="M78 55 h-3 a3.5 3.5 0 0 0 3.8 4.6 l.7-2.2 a1.6 1.6 0 0 1 -1.5-2.4 z"/><path d="M92 55 h3 a3.5 3.5 0 0 1 -3.8 4.6 l-.7-2.2 a1.6 1.6 0 0 0 1.5-2.4 z"/><rect x="83.5" y="65" width="3" height="3"/><rect x="80" y="68" width="10" height="2.5" rx="1"/></g>
  <text x="100" y="66" class="sub">{(escape(profile["league"]) + " league") if profile["league"] else "League"}</text>
  <clipPath id="flag"><rect x="44" y="52" width="24" height="16" rx="3"/></clipPath>
  <g clip-path="url(#flag)"><rect x="44" y="52" width="24" height="8" fill="#e70011"/><rect x="44" y="60" width="24" height="8" fill="#ffffff"/></g>
  <rect x="44" y="52" width="24" height="16" rx="3" fill="none" stroke="#0d1117" stroke-width="2"/>
  <text x="{W-24}" y="44" class="sub" text-anchor="end">{escape(profile["joined"])}</text>
  <text x="{W-24}" y="64" class="sub" text-anchor="end">{escape(profile["last_seen"])}</text>
{''.join(cells)}
</svg>
"""
    out = Path("Assets/chess-widget.svg")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg, encoding="utf-8")
    print(f"wrote {out} with {len(cells_data)} ratings")


if __name__ == "__main__":
    main()
