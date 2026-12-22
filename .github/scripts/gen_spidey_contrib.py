import json
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET

USERNAME = os.environ.get("GITHUB_OWNER") or "fahruy72"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join("dist", "spidey-contribution.svg")

LEVEL_COLORS = {
    "NONE": "#161b22",
    "FIRST_QUARTILE": "#0e4429",
    "SECOND_QUARTILE": "#006d32",
    "THIRD_QUARTILE": "#26a641",
    "FOURTH_QUARTILE": "#39d353",
}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}
"""

def fetch_calendar(login, token):
    if not token:
        raise RuntimeError("GITHUB_TOKEN is required")
    payload = json.dumps({"query": QUERY, "variables": {"login": login}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "spidey-contrib-svg",
        },
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]

# Compact crisp 16-bit Spider-Man sprite (16x14 @ 2px = 32x28px) swinging right
SPIDEY_PAL = {
    '.': None,
    'K': '#05070b',
    'R': '#ef4444',
    'r': '#b91c1c',
    'B': '#2563eb',
    'W': '#ffffff',
    'Y': '#38bdf8',
}
SPIDEY_GRID = [
    "...........KK...",
    "......KKKKKRRK..",
    ".....KRRRRRKYYK.",
    "....KRRKWWKKRK..",
    "....KRRKcWWKRK..",
    "....KRRRKKKKK...",
    "..KK.KRRRRK.....",
    ".KrrKBBBBBRK....",
    ".KKKBBBBBRRRK...",
    "...KBBKKBBRRK...",
    "..KBBK..KBBK....",
    ".KRRK....KRRK...",
    ".KKK......KRRK..",
    "...........KK...",
]
SPIDEY_PAL['c'] = '#bae6fd'

def build_spidey_svg(px_size=2):
    out = []
    for y, row in enumerate(SPIDEY_GRID):
        for x, ch in enumerate(row):
            col = SPIDEY_PAL.get(ch)
            if col:
                out.append(f'<rect x="{x*px_size}" y="{y*px_size}" width="{px_size}" height="{px_size}" fill="{col}"/>')
    return "".join(out)

def main():
    cal = fetch_calendar(USERNAME, TOKEN)
    total = cal["totalContributions"]
    weeks = cal["weeks"][-53:]  # up to 53 weeks

    cell = 12
    gap = 3
    step = cell + gap  # 15px
    gx0 = 52
    gy0 = 44

    num_weeks = max(len(weeks), 1)
    cells_svg = []
    css_rules = []

    # Active sweep takes 0%..84% of 20s cycle (16.8s)
    for w_idx, week in enumerate(weeks):
        x = gx0 + w_idx * step
        hit_pct = round(3.0 + (w_idx / max(num_weeks - 1, 1)) * 80.0, 2)
        for d_idx, day in enumerate(week["contributionDays"]):
            y = gy0 + d_idx * step
            lvl = day["contributionLevel"]
            col = LEVEL_COLORS.get(lvl, "#161b22")
            if day["contributionCount"] > 0:
                cls = f"c{w_idx}_{d_idx}"
                t1 = round(hit_pct, 2)
                t2 = round(hit_pct + 1.2, 2)
                t3 = round(hit_pct + 2.6, 2)
                css_rules.append(
                    f".{cls}{{animation:eat_{w_idx} 20s linear infinite;}}"
                )
                cells_svg.append(
                    f'<rect class="c_w{w_idx}" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{col}"/>'
                )
            else:
                cells_svg.append(
                    f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{col}"/>'
                )

    # One shared @keyframes per column (only 53 keyframes instead of 371 -> super compact SVG!)
    col_keyframes = []
    for w_idx in range(num_weeks):
        hit = round(3.0 + (w_idx / max(num_weeks - 1, 1)) * 80.0, 2)
        col_keyframes.append(
            f".c_w{w_idx}{{animation:eat_{w_idx} 20s steps(1,end) infinite;}}"
            f"@keyframes eat_{w_idx}{{0%,{hit:.2f}%{{opacity:1;}} {hit+0.01:.2f}%,94%{{opacity:0.14;}} 94.01%,100%{{opacity:1;}}}}"
        )

    spidey_art = build_spidey_svg(px_size=2)

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 180" width="900" height="180" role="img" aria-label="Spider-Man Contribution Grid Sweep for {USERNAME}">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#050811"/>
      <stop offset="100%" stop-color="#0d1326"/>
    </linearGradient>
    <linearGradient id="frameGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#f43f5e"/>
      <stop offset="50%" stop-color="#6366f1"/>
      <stop offset="100%" stop-color="#38bdf8"/>
    </linearGradient>
    <clipPath id="cardClip">
      <rect x="2" y="2" width="896" height="176" rx="14"/>
    </clipPath>
  </defs>

  <style>
    .mono {{ font-family: ui-monospace, Menlo, Consolas, monospace; }}
    .spidey-sweep {{
      animation: spideySweep 20s linear infinite;
    }}
    @keyframes spideySweep {{
      0%     {{ transform: translate(18px, 68px); opacity: 0; }}
      3%     {{ transform: translate(42px, 56px); opacity: 1; }}
      18%    {{ transform: translate(190px, 78px); opacity: 1; }}
      34%    {{ transform: translate(350px, 48px); opacity: 1; }}
      50%    {{ transform: translate(510px, 84px); opacity: 1; }}
      66%    {{ transform: translate(670px, 52px); opacity: 1; }}
      83%    {{ transform: translate(835px, 68px); opacity: 1; }}
      87%, 100% {{ transform: translate(880px, 44px); opacity: 0; }}
    }}
    .spidey-bob {{
      animation: spBob 0.55s ease-in-out infinite;
    }}
    @keyframes spBob {{
      0%, 100% {{ transform: translateY(0px) rotate(-6deg); }}
      50%      {{ transform: translateY(-8px) rotate(6deg); }}
    }}
    {"".join(col_keyframes)}
  </style>

  <g clip-path="url(#cardClip)" shape-rendering="crispEdges">
    <rect x="0" y="0" width="900" height="180" fill="url(#bgGrad)"/>

    <!-- Top HUD -->
    <text class="mono" x="52" y="25" font-size="11" font-weight="700" letter-spacing="1.2">
      <tspan fill="#f43f5e">SPIDEY SWEEP // </tspan>
      <tspan fill="#39d353">{total} CONTRIBUTIONS</tspan>
    </text>
    <text class="mono" x="844" y="25" text-anchor="end" font-size="11" font-weight="700" letter-spacing="1.2" fill="#38bdf8">
      TARGET: {USERNAME}
    </text>

    <!-- Top Web Anchor Rail -->
    <line x1="52" y1="34" x2="844" y2="34" stroke="#1e293b" stroke-width="1.5" stroke-dasharray="6 4"/>

    <!-- Real GitHub Contribution Grid -->
    <g>
      {"".join(cells_svg)}
    </g>

    <!-- Swinging 16-Bit Spider-Man Sweeping Commits -->
    <g class="spidey-sweep">
      <!-- Web Silk attached to top rail -->
      <line x1="25" y1="4" x2="54" y2="-48" stroke="#e2e8f0" stroke-width="2" opacity="0.85"/>
      <!-- Electro-Web Catch Beam downward onto cells -->
      <line x1="16" y1="22" x2="16" y2="64" stroke="#38bdf8" stroke-width="2" stroke-dasharray="4 2" opacity="0.7"/>
      <g class="spidey-bob">
        {spidey_art}
      </g>
    </g>
  </g>

  <rect x="1" y="1" width="898" height="178" rx="15" fill="none" stroke="url(#frameGrad)" stroke-width="2"/>
</svg>
'''

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    ET.parse(OUT_PATH)
    print(f"Generated & XML-validated {OUT_PATH} ({total} contributions across {num_weeks} weeks)")

if __name__ == "__main__":
    main()
