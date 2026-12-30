import json
import os
import urllib.request
from collections import defaultdict

USER = os.environ.get("GITHUB_USER", "Sayed-jibril")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

LANG_COLORS = {
    "Python": "#3572A5",
    "TypeScript": "#3178C6",
    "JavaScript": "#F1E05A",
    "PHP": "#4F5D95",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "Jupyter Notebook": "#DA5B0B",
    "Shell": "#89E051",
    "SQL": "#E38C00",
    "C": "#555555",
    "C++": "#F34B7D",
    "Java": "#B07219",
}


def api_get(url: str):
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "sayed-jibril-stats-generator")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_metrics():
    user_data = api_get(f"https://api.github.com/users/{USER}")
    repos = []
    page = 1
    while True:
        batch = api_get(
            f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}&type=owner"
        )
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1

    owned_repos = [r for r in repos if not r.get("fork")]
    total_stars = sum(r.get("stargazers_count", 0) for r in owned_repos)
    total_forks = sum(r.get("forks_count", 0) for r in owned_repos)
    lang_bytes = defaultdict(int)

    for r in owned_repos:
        lang = r.get("language")
        if lang:
            lang_bytes[lang] += max(r.get("size", 1), 1)

    total_size = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)[:6]
    lang_pcts = [
        (name, round((size / total_size) * 100, 1), LANG_COLORS.get(name, "#6366f1"))
        for name, size in top_langs
    ]

    return {
        "public_repos": user_data.get("public_repos", len(owned_repos)),
        "owned_repos": len(owned_repos),
        "stars": total_stars,
        "forks": total_forks,
        "followers": user_data.get("followers", 0),
        "langs": lang_pcts,
    }


def build_svg(metrics: dict, theme: str) -> str:
    dark = theme == "dark"
    bg = "#0f172a" if dark else "#ffffff"
    border = "#1e293b" if dark else "#cbd5e1"
    title_c = "#f8fafc" if dark else "#0f172a"
    text_c = "#cbd5e1" if dark else "#334155"
    muted_c = "#94a3b8" if dark else "#64748b"
    track_c = "#1e293b" if dark else "#e2e8f0"
    accent_c = "#38bdf8" if dark else "#4f46e5"

    # Build stacked bar segments
    bar_x = 0
    bar_w = 400
    segments = []
    for name, pct, color in metrics["langs"]:
        seg_w = max(4.0, (pct / 100.0) * bar_w)
        segments.append(
            f'<rect x="{bar_x:.1f}" y="0" width="{seg_w:.1f}" height="10" fill="{color}" />'
        )
        bar_x += seg_w

    # Build 2x3 language legend
    legend_items = []
    for idx, (name, pct, color) in enumerate(metrics["langs"]):
        col = idx % 2
        row = idx // 2
        lx = col * 205
        ly = row * 26
        legend_items.append(
            f'<g transform="translate({lx}, {ly})">'
            f'<circle cx="5" cy="5" r="4.5" fill="{color}"/>'
            f'<text x="16" y="9" class="legend">{name}</text>'
            f'<text x="188" y="9" text-anchor="end" class="pct">{pct}%</text>'
            f"</g>"
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 185" width="900" height="185" role="img" aria-label="GitHub Engineering Statistics">
  <style>
    .hdr {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-weight: 700; font-size: 15px; fill: {title_c}; }}
    .k {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 13px; fill: {text_c}; }}
    .v {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-weight: 700; font-size: 14px; fill: {accent_c}; }}
    .legend {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 12px; font-weight: 600; fill: {text_c}; }}
    .pct {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 11.5px; fill: {muted_c}; }}
    @keyframes growBar {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
    .bar-anim {{ transform-origin: left center; animation: growBar 1.1s cubic-bezier(0.16, 1, 0.3, 1) forwards; }}
  </style>

  <!-- Left Card: Repository Overview -->
  <rect x="0" y="0" width="435" height="185" rx="14" fill="{bg}" stroke="{border}" stroke-width="1.5"/>
  <text x="24" y="34" class="hdr">GitHub Engineering Overview</text>
  <line x1="24" y1="48" x2="411" y2="48" stroke="{border}" stroke-width="1"/>

  <text x="24" y="78" class="k">Public Repositories</text>
  <text x="411" y="78" text-anchor="end" class="v">{metrics['public_repos']}</text>

  <text x="24" y="106" class="k">Original Owned Repositories</text>
  <text x="411" y="106" text-anchor="end" class="v">{metrics['owned_repos']}</text>

  <text x="24" y="134" class="k">Total Stars &amp; Forks</text>
  <text x="411" y="134" text-anchor="end" class="v">{metrics['stars']} stars · {metrics['forks']} forks</text>

  <text x="24" y="162" class="k">GitHub Followers</text>
  <text x="411" y="162" text-anchor="end" class="v">{metrics['followers']}</text>

  <!-- Right Card: Top Languages -->
  <rect x="455" y="0" width="445" height="185" rx="14" fill="{bg}" stroke="{border}" stroke-width="1.5"/>
  <text x="479" y="34" class="hdr">Primary Engineering Languages</text>
  <line x1="479" y1="48" x2="876" y2="48" stroke="{border}" stroke-width="1"/>

  <g transform="translate(479, 64)">
    <rect x="0" y="0" width="400" height="10" rx="5" fill="{track_c}"/>
    <clipPath id="barClip"><rect x="0" y="0" width="400" height="10" rx="5"/></clipPath>
    <g clip-path="url(#barClip)" class="bar-anim">
      {''.join(segments)}
    </g>
  </g>

  <g transform="translate(479, 94)">
    {''.join(legend_items)}
  </g>
</svg>
"""


def main():
    metrics = fetch_metrics()
    os.makedirs("assets", exist_ok=True)
    for theme in ("dark", "light"):
        svg = build_svg(metrics, theme)
        with open(f"assets/stats-{theme}.svg", "w", encoding="utf-8") as f:
            f.write(svg)


if __name__ == "__main__":
    main()
