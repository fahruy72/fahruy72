import json
import math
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
    gy0 = 32
    num_weeks = max(len(weeks), 1)

    # Collect ALL individual active green days so even a few active weeks give plenty of snappy hops!
    all_green_days = []
    for w_idx, week in enumerate(weeks):
        for d_idx, day in enumerate(week["contributionDays"]):
            if day["contributionCount"] > 0:
                tx = gx0 + w_idx * step + cell // 2
                ty = gy0 + d_idx * step + cell // 2
                all_green_days.append((w_idx, d_idx, tx, ty))

    if len(all_green_days) >= 6:
        indices = [round(i * (len(all_green_days) - 1) / 5) for i in range(6)]
        hop_targets = [all_green_days[i] for i in indices]
    elif len(all_green_days) >= 2:
        hop_targets = all_green_days
    else:
        hop_targets = [
            (8, 3, gx0 + 8 * step + 6, gy0 + 3 * step + 6),
            (20, 2, gx0 + 20 * step + 6, gy0 + 2 * step + 6),
            (32, 4, gx0 + 32 * step + 6, gy0 + 4 * step + 6),
            (46, 2, gx0 + 46 * step + 6, gy0 + 2 * step + 6),
        ]

    # FAST 8-second master cycle!
    DUR = 8.0
    start_pct = 10.0   # 0.0s..0.8s: brief crouch/pause + Spider-Sense
    end_pct = 90.0
    n_hops = len(hop_targets)
    slot = (end_pct - start_pct) / n_hops

    spidey_kf = [
        f"0%, {start_pct:.2f}% {{ transform: translate(16px, 100px); }}"
    ]
    web_lines_svg = []
    spark_svg = []
    week_hit_pct = {}

    # Spider-Man wrist is roughly at (sx + 24, sy + 14)
    prev_sx, prev_sy = 16.0, 100.0
    for idx, (w_idx, d_idx, tx, ty) in enumerate(hop_targets):
        t0 = start_pct + idx * slot
        t_shoot = t0 + slot * 0.14    # shoots web fast!
        t_land = t0 + slot * 0.70     # snappy landing on green box!
        t_rest = t0 + slot * 0.96     # brief crouch before next target

        sx = float(tx - 16)
        sy = float(ty - 24)

        # Sample 6 points along the exact parabolic arc so CSS linear + SMIL linear stay 100% pixel-locked!
        arc_steps = 5
        wx_vals = [f"{prev_sx + 24:.1f}"]
        wy_vals = [f"{prev_sy + 14:.1f}"]
        w_kts = ["0", f"{t_shoot / 100.0:.4f}"]
        wx_vals.append(f"{prev_sx + 24:.1f}")
        wy_vals.append(f"{prev_sy + 14:.1f}")

        spidey_kf.append(f"{t_shoot:.2f}% {{ transform: translate({prev_sx:.1f}px, {prev_sy:.1f}px); }}")
        for s in range(1, arc_steps + 1):
            u = s / arc_steps
            pct = t_shoot + (t_land - t_shoot) * u
            cur_x = prev_sx + (sx - prev_sx) * u
            cur_y = prev_sy + (sy - prev_sy) * u - 28.0 * math.sin(math.pi * u)
            spidey_kf.append(f"{pct:.2f}% {{ transform: translate({cur_x:.1f}px, {cur_y:.1f}px); }}")
            wx_vals.append(f"{cur_x + 24:.1f}")
            wy_vals.append(f"{cur_y + 14:.1f}")
            w_kts.append(f"{pct / 100.0:.4f}")

        spidey_kf.append(f"{t_rest:.2f}% {{ transform: translate({sx:.1f}px, {sy:.1f}px); }}")
        wx_vals.append(f"{sx + 24:.1f}")
        wy_vals.append(f"{sy + 14:.1f}")
        w_kts.append("1")

        kt_shoot = round(t_shoot / 100.0, 4)
        kt_land = round(t_land / 100.0, 4)
        kt_off = min(0.99, round((t_land + 0.3) / 100.0, 4))

        web_lines_svg.append(
            f'<g opacity="0">'
            f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{kt_shoot};{min(kt_shoot+0.005, kt_land):.4f};{kt_land};{kt_off};1" dur="{DUR}s" repeatCount="indefinite"/>'
            f'<line x1="{prev_sx + 24:.1f}" y1="{prev_sy + 14:.1f}" x2="{tx}" y2="{ty}" stroke="#e0f2fe" stroke-width="2.2" stroke-linecap="round">'
            f'<animate attributeName="x1" values="{";".join(wx_vals)}" keyTimes="{";".join(w_kts)}" dur="{DUR}s" repeatCount="indefinite"/>'
            f'<animate attributeName="y1" values="{";".join(wy_vals)}" keyTimes="{";".join(w_kts)}" dur="{DUR}s" repeatCount="indefinite"/>'
            f'</line>'
            f'<circle cx="{tx}" cy="{ty}" r="4.5" fill="#38bdf8"/>'
            f'</g>'
        )

        # Impact electric sparks right when Spider-Man lands on the green box!
        spark_svg.append(
            f'<g opacity="0">'
            f'<animate attributeName="opacity" values="0;0;1;0;0" keyTimes="0;{kt_land};{min(kt_land+0.02, 0.98):.4f};{min(kt_land+0.07, 0.99):.4f};1" dur="{DUR}s" repeatCount="indefinite"/>'
            f'<rect x="{tx-10}" y="{ty-6}" width="4" height="4" fill="#38bdf8"/>'
            f'<rect x="{tx+7}" y="{ty-6}" width="4" height="4" fill="#fde047"/>'
            f'<rect x="{tx-2}" y="{ty-12}" width="4" height="4" fill="#f43f5e"/>'
            f'</g>'
        )

        week_hit_pct[w_idx] = t_land
        prev_sx, prev_sy = sx, sy

    spidey_kf.append("95%, 100% { transform: translate(16px, 100px); }")

    cells_svg = []
    col_keyframes = []
    for w_idx, week in enumerate(weeks):
        x = gx0 + w_idx * step
        hit = round(start_pct + (w_idx / max(num_weeks - 1, 1)) * (end_pct - start_pct), 2)
        if w_idx in week_hit_pct:
            hit = round(week_hit_pct[w_idx], 2)
        col_keyframes.append(
            f".c_w{w_idx}{{animation:eat_{w_idx} {DUR}s steps(1,end) infinite;}}"
            f"@keyframes eat_{w_idx}{{0%,{hit:.2f}%{{opacity:1;}} {hit+0.01:.2f}%,95%{{opacity:0.18;}} 95.01%,100%{{opacity:1;}}}}"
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

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 150" width="900" height="150" role="img" aria-label="Spider-Man fast web-hop contribution sweep for {USERNAME}">
  <style>
    .spidey-hop {{
      animation: spideyHop {DUR}s linear infinite;
    }}
    @keyframes spideyHop {{
      {chr(10).join("      " + k for k in spidey_kf)}
    }}
    .sense-flash {{
      animation: senseFl {DUR}s steps(1, end) infinite;
    }}
    @keyframes senseFl {{
      0%, 3% {{ opacity: 0; }}
      3.5%, 6.5%, 9.0% {{ opacity: 1; }}
      5.0%, 7.8%, 10.2%, 100% {{ opacity: 0; }}
    }}
    {"".join(col_keyframes)}
  </style>

  <g shape-rendering="crispEdges">
    <!-- Contribution Grid -->
    <g>
      {"".join(cells_svg)}
    </g>

    <!-- Dynamic Web Strands following Spider-Man's wrist to each green box -->
    <g>
      {"".join(web_lines_svg)}
    </g>

    <!-- Landing Sparks -->
    <g>
      {"".join(spark_svg)}
    </g>

    <!-- 16-Bit Spider-Man + Spider-Sense -->
    <g class="spidey-hop">
      <g class="sense-flash" opacity="0" stroke="#fde047" stroke-width="1.8" fill="none">
        <polyline points="2,-4 -3,-8 2,-12"/>
        <polyline points="30,-4 35,-8 30,-12"/>
      </g>
      {spidey_art}
    </g>
  </g>
</svg>
'''

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    ET.parse(OUT_PATH)
    print(f"Generated & XML-validated {OUT_PATH} ({len(hop_targets)} fast web-hops in {DUR}s, {total} commits)")

if __name__ == "__main__":
    main()
