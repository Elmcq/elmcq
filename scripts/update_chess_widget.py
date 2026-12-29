#!/usr/bin/env python3
"""Fetch El's Chess.com ratings from the public API and regenerate the widget SVG.

Runs in GitHub Actions (see update-chess-widget.yml). Output: Assets/chess-widget.svg
"""
import base64
import json
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ACCOUNTS = ["mcqnx", "el-mcqq"]
FORMATS = [("chess_blitz", "Blitz"), ("chess_rapid", "Rapid")]
W, H = 480, 190


def fetch_stats(username: str) -> dict:
    req = urllib.request.Request(
        f"https://api.chess.com/pub/player/{username}/stats",
        headers={"User-Agent": "elmcq-chess-widget (github.com/Elmcq)"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def fetch_avatar_data_uri(username: str) -> str:
    """Return the Chess.com profile picture as a base64 data URI ('' on failure)."""
    try:
        req = urllib.request.Request(
            f"https://api.chess.com/pub/player/{username}",
            headers={"User-Agent": "elmcq-chess-widget (github.com/Elmcq)"},
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            avatar_url = json.load(resp).get("avatar", "")
        if not avatar_url:
            return ""
        req = urllib.request.Request(
            avatar_url,
            headers={"User-Agent": "elmcq-chess-widget (github.com/Elmcq)"},
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
            mime = resp.headers.get_content_type() or "image/jpeg"
        return f"data:{mime};base64," + base64.b64encode(raw).decode()
    except Exception:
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
                cells_data.append((f"{display} {label}", int(last), int(best) if best else None))

    cells = []
    if cells_data:
        cw = (W - 48) / len(cells_data)
        for i, (name, rating, best) in enumerate(cells_data):
            x = 24 + i * cw
            sub = f"best {best}" if best else ""
            cells.append(f"""
  <text x="{x + cw/2:.0f}" y="112" class="label" text-anchor="middle">{escape(name)}</text>
  <text x="{x + cw/2:.0f}" y="142" class="rating" text-anchor="middle">{rating}</text>
  <text x="{x + cw/2:.0f}" y="162" class="sub" text-anchor="middle">{sub}</text>""")

    avatar_uri = fetch_avatar_data_uri("mcqnx")
    if avatar_uri:
        avatar_svg = (
            '<clipPath id="pp"><rect x="16" y="20" width="48" height="48" rx="12"/></clipPath>'
            f'<image href="{avatar_uri}" x="16" y="20" width="48" height="48" clip-path="url(#pp)" preserveAspectRatio="xMidYMid slice"/>'
        )
    else:
        avatar_svg = '<text x="24" y="58" class="piece">&#9822;</text>'

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Chess profile of Elmcq">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#0d1117"/>
      <stop offset="1" stop-color="#161b2e"/>
    </linearGradient>
  </defs>
  <style>
    .title {{ font: 700 22px 'Segoe UI', Ubuntu, sans-serif; fill: #e6edf3; }}
    .platform {{ font: 600 13px 'Segoe UI', Ubuntu, sans-serif; fill: #7ee787; }}
    .label {{ font: 600 12px 'Segoe UI', Ubuntu, sans-serif; fill: #8b949e; letter-spacing: 1px; }}
    .rating {{ font: 800 28px 'Segoe UI', Ubuntu, sans-serif; fill: #58a6ff; }}
    .sub {{ font: 12px 'Segoe UI', Ubuntu, sans-serif; fill: #8b949e; }}
    .piece {{ font-size: 44px; fill: #e6edf3; }}
  </style>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14" fill="url(#bg)" stroke="#30363d"/>
  {avatar_svg}
  <text x="76" y="46" class="title">Elmcq</text>
  <text x="76" y="68" class="platform">Chess.com</text>
  <line x1="24" y1="86" x2="{W-24}" y2="86" stroke="#30363d"/>
{''.join(cells)}
</svg>
"""
    out = Path("Assets/chess-widget.svg")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg, encoding="utf-8")
    print(f"wrote {out} with {len(cells_data)} ratings")


if __name__ == "__main__":
    main()
