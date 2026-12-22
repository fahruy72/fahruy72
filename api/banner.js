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

function parseTzOffset(rawTz) {
  if (rawTz === undefined || rawTz === null || rawTz === "") return 7;
  const n = Number(rawTz);
  if (!Number.isFinite(n)) return 7;
  return Math.max(-12, Math.min(14, n));
}

function formatTzLabel(offsetHours) {
  if (offsetHours === 7) return "WIB";
  if (offsetHours === 0) return "UTC";
  const sign = offsetHours > 0 ? "+" : "";
  return `UTC${sign}${offsetHours}`;
}

function getDateTime(offsetHours) {
  const now = new Date();
  const local = new Date(now.getTime() + offsetHours * 60 * 60 * 1000);
  const months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
  const dd = String(local.getUTCDate()).padStart(2, "0");
  const mon = months[local.getUTCMonth()];
  const yyyy = local.getUTCFullYear();
  const hh = String(local.getUTCHours()).padStart(2, "0");
  const mm = String(local.getUTCMinutes()).padStart(2, "0");
  const hour = local.getUTCHours();

  let status = "SLEEPING...";
  if (hour >= 8 && hour < 18) status = "LAB: ACTIVE";
  else if (hour >= 18 && hour <= 23) status = "NIGHT OWL";

  return {
    dateStr: `${dd} ${mon} ${yyyy}`,
    timeStr: `${hh}:${mm} ${formatTzLabel(offsetHours)}`,
    status,
  };
}

async function fetchGitHubStats(username) {
  const headers = {
    "User-Agent": "spidey-readme-16bit",
    Accept: "application/vnd.github+json",
  };
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 2500);

  try {
    const [reposRes, eventsRes] = await Promise.all([
      fetch(`https://api.github.com/users/${encodeURIComponent(username)}/repos?per_page=100&sort=updated`, {
        headers,
        signal: controller.signal,
      }),
      fetch(`https://api.github.com/users/${encodeURIComponent(username)}/events/public?per_page=10`, {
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

    let lastRepo = username;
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
    return { score: 72, lastRepo: username };
  } finally {
    clearTimeout(timer);
  }
}

module.exports = async (req, res) => {
  try {
    const svgPath = path.join(process.cwd(), "assets", "banner-main.svg");
    let svg = fs.readFileSync(svgPath, "utf8");

    const q = req.query || {};
    const username = String(q.user || process.env.GITHUB_USERNAME || "fahruy72").trim().slice(0, 39) || "fahruy72";
    const tzOffset = parseTzOffset(q.tz ?? process.env.TIMEZONE_OFFSET);
    const label = String(q.label || `by_${username}`).trim().slice(0, 32) || `by_${username}`;

    const { dateStr, timeStr, status } = getDateTime(tzOffset);
    const { score } = await fetchGitHubStats(username);

    const hiBase = String(score).padStart(5, "0");
    const hiWin = String(score + 100).padStart(5, "0");

    // 1. Replace static HI scores with live GitHub score
    svg = svg.replace(/HI 00072/g, `HI ${hiBase}`);
    svg = svg.replace(/HI 00172/g, `HI ${hiWin}`);

    // 2. Replace bottom-left tagline with Real-Time Status + Date + Clock + blinking cursor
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

    // 3. Replace bottom-right label dynamically
    svg = svg.replaceAll("16-BIT LAB // fahruy72", escapeXml(label));

    res.setHeader("Content-Type", "image/svg+xml; charset=utf-8");
    res.setHeader("Cache-Control", "no-cache, no-store, must-revalidate, max-age=0");
    res.setHeader("Pragma", "no-cache");
    res.setHeader("Expires", "0");
    res.status(200).send(svg);
  } catch (err) {
    res.status(500).send("Failed to render dynamic Spider-Man banner");
  }
};
