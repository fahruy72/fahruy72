const fs = require("fs");
const path = require("path");

function escapeXml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&apos;");
}

function getWibDateTime() {
  const now = new Date();
  const wib = new Date(now.getTime() + 7 * 60 * 60 * 1000);
  const months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
  const dd = String(wib.getUTCDate()).padStart(2, "0");
  const mon = months[wib.getUTCMonth()];
  const yyyy = wib.getUTCFullYear();
  const hh = String(wib.getUTCHours()).padStart(2, "0");
  const mm = String(wib.getUTCMinutes()).padStart(2, "0");
  const hour = wib.getUTCHours();

  let status = "SLEEPING...";
  if (hour >= 8 && hour < 18) status = "LAB: ACTIVE";
  else if (hour >= 18 && hour <= 23) status = "NIGHT OWL";

  return {
    dateStr: `${dd} ${mon} ${yyyy}`,
    timeStr: `${hh}:${mm} WIB`,
    status,
  };
}

async function fetchGitHubStats(username) {
  const headers = {
    "User-Agent": "fahruy72-spidey-banner",
    Accept: "application/vnd.github+json",
  };
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 2500);

  try {
    const [reposRes, eventsRes] = await Promise.all([
      fetch(`https://api.github.com/users/${username}/repos?per_page=100&sort=updated`, {
        headers,
        signal: controller.signal,
      }),
      fetch(`https://api.github.com/users/${username}/events/public?per_page=10`, {
        headers,
        signal: controller.signal,
      }),
    ]);

    let totalStars = 0;
    let totalRepos = 0;
    if (reposRes.ok) {
      const repos = await reposRes.json();
      totalRepos = repos.length;
      totalStars = repos.reduce((sum, r) => sum + (r.stargazers_count || 0), 0);
    }

    let lastRepo = "fahruy72";
    if (eventsRes.ok) {
      const events = await eventsRes.json();
      const pushEv = events.find((e) => e.type === "PushEvent" && e.repo && e.repo.name);
      if (pushEv) {
        lastRepo = pushEv.repo.name.split("/").pop();
      }
    }

    const score = Math.max(72, totalRepos * 10 + totalStars * 25);
    return { score, lastRepo };
  } catch (_) {
    return { score: 72, lastRepo: "TA-Murood" };
  } finally {
    clearTimeout(timer);
  }
}

module.exports = async (req, res) => {
  try {
    const svgPath = path.join(process.cwd(), "assets", "banner-main.svg");
    let svg = fs.readFileSync(svgPath, "utf8");

    const { dateStr, timeStr, status } = getWibDateTime();
    const { score, lastRepo } = await fetchGitHubStats("fahruy72");

    const hiBase = String(score).padStart(5, "0");
    const hiWin = String(score + 100).padStart(5, "0");

    // 1. Replace static HI scores with live GitHub score
    svg = svg.replace(/HI 00072/g, `HI ${hiBase}`);
    svg = svg.replace(/HI 00172/g, `HI ${hiWin}`);

    // 2. Replace bottom-left tagline with colorful Real-Time Status + Date + WIB Clock + blinking cursor
    const [dd, mon, yyyy] = dateStr.split(" ");
    const liveLeftTspans =
      `<tspan fill="#f8fafc">${escapeXml(status)} // </tspan>` +
      `<tspan fill="#f43f5e">${escapeXml(dd)} ${escapeXml(mon)} </tspan>` +
      `<tspan fill="#38bdf8">${escapeXml(yyyy)} </tspan>` +
      `<tspan fill="#2dd4bf">• ${escapeXml(timeStr)} </tspan>` +
      `<tspan fill="#facc15">_<animate attributeName="opacity" values="1;0" calcMode="discrete" dur="1s" repeatCount="indefinite" /></tspan>`;

    svg = svg.replaceAll(
      '<tspan fill="#f8fafc">SPIDEY.EXE // </tspan><tspan fill="#f43f5e">FRIENDLY </tspan><tspan fill="#38bdf8">NEIGHBORHOOD </tspan><tspan fill="#2dd4bf">DEBUGGER </tspan><tspan fill="#facc15">_</tspan>',
      liveLeftTspans
    );

    // 3. Replace bottom-right label with by_fahruy
    svg = svg.replaceAll("16-BIT LAB // fahruy72", "by_fahruy");

    res.setHeader("Content-Type", "image/svg+xml; charset=utf-8");
    res.setHeader("Cache-Control", "no-cache, no-store, must-revalidate, max-age=0");
    res.setHeader("Pragma", "no-cache");
    res.setHeader("Expires", "0");
    res.status(200).send(svg);
  } catch (err) {
    res.status(500).send("Failed to render dynamic Spider-Man banner");
  }
};
