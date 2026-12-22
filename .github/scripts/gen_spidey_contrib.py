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

SPIDEY_PAL = {
    '.': None,
    'K': '#05070b',
    'R': '#ef4444',
    'r': '#b91c1c',
    'B': '#2563eb',
    'W': '#ffffff',
    'c': '#bae6fd',
    'Y': '#38bdf8',
}

# Crisp 16-bit crouched/ready Spider-Man (16x14 @ 2px = 32x28px)
SPIDEY_GRID = [
    "................",
    "......KKKKKK....",
    ".....KRRRRRRK...",
    "....KRRKWWKKRK..",
    "....KRRKcWWKRK..",
    "....KRRRKKKKK...",
    "..KK.KRRRRKYYK..",
    ".KrrKBBBBBRRRK..",
    ".KKKBBBBBRRKK...",
    "...KBBKKBBRK....",
    "..KBBK..KBBK....",
    ".KRRK....KRRK...",
    ".KKKK....KKKK...",
    "................",
]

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
    weeks = cal["weeks"][-53:]

    cell = 12
    gap = 3
    step = cell + gap  # 15px
    gx0 = 52
    gy0 = 44
    num_weeks = max(len(weeks), 1)

    # Find all active green cells per week (pick highest-count day per active week)
    active_targets = []
    for w_idx, week in enumerate(weeks):
        best_day = None
        best_cnt = 0
        for d_idx, day in enumerate(week["contributionDays"]):
            if day["contributionCount"] > best_cnt:
                best_cnt = day["contributionCount"]
                best_day = d_idx
        if best_day is not None:
            tx = gx0 + w_idx * step + cell // 2
            ty = gy0 + best_day * step + cell // 2
            active_targets.append((w_idx, best_day, tx, ty))

    # Pick up to 8 evenly spaced green box hops so the 20s animation feels snappy & clear
    if len(active_targets) > 8:
        indices = [round(i * (len(active_targets) - 1) / 7) for i in range(8)]
        hop_targets = [active_targets[i] for i in indices]
    elif len(active_targets) >= 2:
        hop_targets = active_targets
    else:
        hop_targets = [(10, 3, gx0 + 10 * step + 6, gy0 + 3 * step + 6),
                       (30, 2, gx0 + 30 * step + 6, gy0 + 2 * step + 6),
                       (48, 4, gx0 + 48 * step + 6, gy0 + 4 * step + 6)]

    # Build keyframe timeline (20s loop):
    # 0%..8%   : Spider-Man pauses/crouches still at start (26, 120)
    # 8%..88%  : Shoots web to next green box -> leaps in arc -> lands on green box -> pauses briefly!
    # 88%..100%: Holds then resets cleanly
    n_hops = len(hop_targets)
    start_pct = 8.0
    end_pct = 86.0
    slot = (end_pct - start_pct) / n_hops

    spidey_kf = [
        f"0%, {start_pct:.2f}% {{ transform: translate(14px, 110px); opacity: 1; }}"
    ]
    web_lines_svg = []
    web_css = []
    week_hit_pct = {}

    prev_x, prev_y = 30, 126  # Spider-Man hand start pos (14+16, 110+16)
    for idx, (w_idx, d_idx, tx, ty) in enumerate(hop_targets):
        t0 = start_pct + idx * slot
        t_shoot = t0 + slot * 0.16     # shoots web to target (tx, ty)
        t_mid = t0 + slot * 0.50       # mid-air jump peak
        t_land = t0 + slot * 0.80      # lands right on top of green box!
        t_rest = t0 + slot * 0.96      # brief crouch before next shot

        # Spider-Man top-left so his boots land right on top of cell (tx - 16, ty - 24)
        sx = tx - 16
        sy = ty - 24
        mid_x = (prev_x - 16 + sx) / 2
        mid_y = min(prev_y - 24, sy) - 28  # high parabolic leap!

        spidey_kf.append(
            f"{t_shoot:.2f}% {{ transform: translate({prev_x - 16:.1f}px, {prev_y - 24:.1f}px); }}"
        )
        spidey_kf.append(
            f"{t_mid:.2f}% {{ transform: translate({mid_x:.1f}px, {mid_y:.1f}px); }}"
        )
        spidey_kf.append(
            f"{t_land:.2f}%, {t_rest:.2f}% {{ transform: translate({sx:.1f}px, {sy:.1f}px); }}"
        )

        # Web beam from previous hand (prev_x, prev_y) to next green target (tx, ty)
        hx = prev_x
        hy = prev_y - 8
        web_lines_svg.append(
            f'<g class="wb_{idx}" opacity="0">'
            f'<line x1="{hx:.1f}" y1="{hy:.1f}" x2="{tx}" y2="{ty}" stroke="#e0f2fe" stroke-width="2.2" stroke-linecap="round"/>'
            f'<circle cx="{tx}" cy="{ty}" r="4" fill="#38bdf8"/>'
            f'</g>'
        )
        web_css.append(
            f".wb_{idx}{{animation:wba_{idx} 20s steps(1,end) infinite;}}"
            f"@keyframes wba_{idx}{{0%,{t0:.2f}%{{opacity:0;}} {t0+0.1:.2f}%,{t_land:.2f}%{{opacity:1;}} {t_land+0.1:.2f}%,100%{{opacity:0;}}}}"
        )

        week_hit_pct[w_idx] = t_land
        prev_x, prev_y = tx, ty

    spidey_kf.append("94%, 100% { transform: translate(14px, 110px); opacity: 1; }")

    # Map every active week's fade time smoothly between hops
    cells_svg = []
    col_keyframes = []
    for w_idx, week in enumerate(weeks):
        x = gx0 + w_idx * step
        # Find nearest hop timing for this column
        hit = round(start_pct + (w_idx / max(num_weeks - 1, 1)) * (end_pct - start_pct), 2)
        if w_idx in week_hit_pct:
            hit = round(week_hit_pct[w_idx], 2)
        col_keyframes.append(
            f".c_w{w_idx}{{animation:eat_{w_idx} 20s steps(1,end) infinite;}}"
            f"@keyframes eat_{w_idx}{{0%,{hit:.2f}%{{opacity:1;}} {hit+0.01:.2f}%,94%{{opacity:0.16;}} 94.01%,100%{{opacity:1;}}}}"
        )
        for d_idx, day in enumerate(week["contributionDays"]):
            y = gy0 + d_idx * step
            col = LEVEL_COLORS.get(day["contributionLevel"], "#161b22")
            if day["contributionCount"] > 0:
                cells_svg.append(
                    f'<rect class="c_w{w_idx}" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{col}"/>'
                )
            else:
                cells_svg.append(
                    f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{col}"/>'
                )

    spidey_art = build_spidey_svg(px_size=2)

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 180" width="900" height="180" role="img" aria-label="Spider-Man leaping green contributions for {USERNAME}">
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
    .spidey-hop {{
      animation: spideyHop 20s ease-in-out infinite;
    }}
    @keyframes spideyHop {{
      {chr(10).join("      " + k for k in spidey_kf)}
    }}
    {"".join(web_css)}
    {"".join(col_keyframes)}
  </style>

  <g clip-path="url(#cardClip)" shape-rendering="crispEdges">
    <rect x="0" y="0" width="900" height="180" fill="url(#bgGrad)"/>

    <text class="mono" x="52" y="25" font-size="11" font-weight="700" letter-spacing="1.2">
      <tspan fill="#f43f5e">SPIDEY WEB-HOP // </tspan>
      <tspan fill="#39d353">{total} CONTRIBUTIONS</tspan>
    </text>
    <text class="mono" x="844" y="25" text-anchor="end" font-size="11" font-weight="700" letter-spacing="1.2" fill="#38bdf8">
      TARGET: {USERNAME}
    </text>

    <!-- Contribution Grid -->
    <g>
      {"".join(cells_svg)}
    </g>

    <!-- Targeted Web Strands to Next Green Box -->
    <g>
      {"".join(web_lines_svg)}
    </g>

    <!-- 16-Bit Spider-Man Pausing & Leaping Box-to-Box -->
    <g class="spidey-hop">
      {spidey_art}
    </g>
  </g>

  <rect x="1" y="1" width="898" height="178" rx="15" fill="none" stroke="url(#frameGrad)" stroke-width="2"/>
</svg>
'''

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    ET.parse(OUT_PATH)
    print(f"Generated & XML-validated {OUT_PATH} ({len(hop_targets)} web-hop targets, {total} commits)")

if __name__ == "__main__":
    main()
