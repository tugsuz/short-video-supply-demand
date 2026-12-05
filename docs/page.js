// Draws the charts of the page from the numbers in D (written into index.html by build_page.py).
const NS = "http://www.w3.org/2000/svg";
const el = (name, attrs, parent) => {
  const e = document.createElementNS(NS, name);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
};
const pct = (x, d = 0) => (100 * x).toFixed(d) + "%";
const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// 1. The hundred tiles: what is uploaded against what is shown.
(function tiles() {
  const box = document.getElementById("tiles");
  const legend = document.getElementById("legend");
  const cells = [];
  for (let i = 0; i < 100; i++) cells.push(box.appendChild(document.createElement("i")));
  const counts = [];
  D.groups.forEach(g => {
    const li = legend.appendChild(document.createElement("li"));
    const sw = li.appendChild(document.createElement("i"));
    sw.style.background = g.color;
    li.appendChild(document.createTextNode(g.name));
    counts.push(li.appendChild(document.createElement("b")));
  });
  const buttons = { videos: document.getElementById("bVideos"), shows: document.getElementById("bShows") };
  function show(which) {
    const key = which === "videos" ? "video_tiles" : "show_tiles";
    let i = 0;
    D.groups.forEach((g, k) => {
      counts[k].textContent = g[key];
      for (let n = 0; n < g[key]; n++, i++) {
        cells[i].style.transitionDelay = calm ? "0s" : (i * 6) + "ms";
        cells[i].style.backgroundColor = g.color;
      }
    });
    buttons.videos.setAttribute("aria-pressed", which === "videos");
    buttons.shows.setAttribute("aria-pressed", which === "shows");
  }
  buttons.videos.onclick = () => show("videos");
  buttons.shows.onclick = () => show("shows");
  show("videos");
  // one move on load, so that the point of the chart is seen without pressing anything
  if (!calm) setTimeout(() => show("shows"), 1800);
})();

// 2. Share of videos against share of shows, one row per category.
(function dumbbells() {
  const body = document.querySelector("#dumb tbody");
  const max = Math.max(...D.rows.map(r => Math.max(r.videos, r.shows))) * 1.05;
  const plots = [];
  D.rows.forEach(r => {
    const tr = body.insertRow();
    const th = document.createElement("th");
    th.textContent = r.name;
    tr.appendChild(th);
    const td = tr.insertCell();
    td.className = "plot";
    plots.push([td, r]);
    const w = tr.insertCell();
    w.textContent = r.watch.toFixed(2);
    w.className = r.watch >= 1.02 ? "up" : (r.watch <= 0.98 ? "down" : "");
    tr.insertCell().textContent = r.likes.toFixed(0);
    tr.insertCell().textContent = r.follows.toFixed(1);
    tr.title = `${pct(r.videos, 1)} of videos, ${pct(r.shows, 1)} of shows`;
  });
  // drawn in real pixels, so the dots stay round at every width
  function draw() {
    plots.forEach(([td, r]) => {
      td.textContent = "";
      const width = Math.max(120, td.clientWidth - 12);
      const svg = el("svg", { viewBox: `0 0 ${width} 30`, width: width, height: 30, role: "img",
        "aria-label": `${r.name}: ${pct(r.videos, 1)} of videos, ${pct(r.shows, 1)} of shows` }, td);
      const x = v => 8 + (width - 16) * v / max;
      const color = r.shows >= r.videos ? "#1B1E3C" : "#C2185B";
      el("line", { x1: x(r.videos), x2: x(r.shows), y1: 15, y2: 15, stroke: color, "stroke-width": 2 }, svg);
      el("circle", { cx: x(r.videos), cy: 15, r: 5, fill: "#F1F2F8", stroke: color, "stroke-width": 2 }, svg);
      el("circle", { cx: x(r.shows), cy: 15, r: 5, fill: color, stroke: color, "stroke-width": 2 }, svg);
    });
  }
  draw();
  let timer;
  window.addEventListener("resize", () => { clearTimeout(timer); timer = setTimeout(draw, 150); });
})();

// 3. Who gets the shows.
(function concentration() {
  const s = D.shares;
  const parts = [
    { share: s.top1, label: "the top 1% of creators", color: "#1B1E3C" },
    { share: s.next9, label: "the next 9%", color: "#4B4FD9" },
    { share: s.next40, label: "the next 40%", color: "#B4B9CE" },
  ];
  const box = document.getElementById("conc");
  const bar = box.appendChild(document.createElement("div"));
  bar.className = "bar";
  bar.setAttribute("role", "img");
  bar.setAttribute("aria-label", parts.map(p => `${p.label}: ${pct(p.share)} of shows`).join(", "));
  const labels = box.appendChild(document.createElement("div"));
  labels.className = "labels";
  parts.forEach(p => {
    const d = bar.appendChild(document.createElement("div"));
    d.style.flex = p.share + " 0 0";
    d.style.background = p.color;
    const l = labels.appendChild(document.createElement("div"));
    l.style.flex = p.share + " 0 0";
    l.innerHTML = `<b>${pct(p.share)}</b>${p.label}`;
  });
})();

// 4. The first days of a new video, as a scrubber.
(function coldStart() {
  const input = document.getElementById("day");
  const fill = document.getElementById("fill");
  const text = document.getElementById("scrubText");
  const cum = [];
  D.cold.reduce((a, v, i) => (cum[i] = a + v), 0);
  function set() {
    const d = +input.value;
    fill.style.width = pct(cum[d], 1);
    const when = d === 0 ? "By the end of the day of upload" : `By the end of day ${d + 1}`;
    text.textContent = `${when}: ${pct(cum[d])} of the shows of the first two weeks.`;
  }
  input.oninput = set;
  set();
})();

// 5. Watch hours by the age of the video, with new videos per day below. Two panels, one time axis.
(function rootCause() {
  const W = 1000, H1 = 250, H2 = 90, GAP = 46, L = 44, R = 170;
  const svg = el("svg", { viewBox: `0 0 ${W} ${H1 + GAP + H2 + 30}`, role: "img",
    "aria-label": "Watch hours per day for videos under and over seven days old, and new videos per day" }, document.getElementById("rc"));
  const n = D.days.length;
  const x = i => L + (W - L - R) * i / (n - 1);
  const top = Math.ceil(Math.max(...D.young, ...D.old) * 2) / 2;
  const y1 = v => 12 + (H1 - 12) * (1 - v / top);
  const ups = D.days.map(d => D.uploads[d] || 0);
  const topU = Math.ceil(Math.max(...ups) / 100) * 100;
  const y2 = v => H1 + GAP + H2 * (1 - v / topU);
  const i0 = D.days.indexOf(D.drop[0]), i1 = D.days.indexOf(D.drop[1]);
  const bw = (W - L - R) / (n - 1);
  [[12, H1 - 12], [H1 + GAP, H2]].forEach(([yy, hh]) =>
    el("rect", { x: x(i0) - bw / 2, y: yy, width: x(i1) - x(i0) + bw, height: hh, fill: "#C2185B", opacity: 0.13 }, svg));
  for (let v = 0; v <= top; v += 0.5) {
    el("line", { x1: L, x2: W - R, y1: y1(v), y2: y1(v), stroke: "#D3D6E6" }, svg);
    el("text", { x: L - 8, y: y1(v) + 4, "text-anchor": "end" }, svg).textContent = v.toFixed(1);
  }
  el("text", { x: L, y: 4 }, svg).textContent = "watch hours per day, millions";
  const path = arr => arr.map((v, i) => (i ? "L" : "M") + x(i).toFixed(1) + " " + y1(v).toFixed(1)).join("");
  [["old", "#8187A8", "videos 7 days old or more"], ["young", "#4B4FD9", "videos under 7 days old"]].forEach(([k, color, name]) => {
    el("path", { d: path(D[k]), fill: "none", stroke: color, "stroke-width": 2.4, "stroke-linejoin": "round" }, svg);
    const t = el("text", { x: x(n - 1) + 8, y: y1(D[k][n - 1]) + 4, class: "lab" }, svg);
    t.textContent = name;
    t.style.fill = color;
  });
  const note = el("text", { x: x(i0) - bw / 2, y: 26, class: "lab" }, svg);
  note.textContent = "the fall";
  note.style.fill = "#A4133F";
  el("text", { x: L, y: H1 + GAP - 10 }, svg).textContent = "new videos per day";
  ups.forEach((u, i) => el("rect", { x: x(i) - bw * 0.36, y: y2(u), width: bw * 0.72, height: H2 - (y2(u) - H1 - GAP), fill: "#8187A8", rx: 1.5 }, svg));
  [0, topU].forEach(v => el("text", { x: L - 8, y: y2(v) + 4, "text-anchor": "end" }, svg).textContent = v);
  const fmt = d => new Date(d + "T00:00:00Z").toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
  D.days.forEach((d, i) => {
    if (d.slice(8) === "01" || d.slice(8) === "15" || i === 0)
      el("text", { x: x(i), y: H1 + GAP + H2 + 20, "text-anchor": "middle" }, svg).textContent = fmt(d);
  });
})();

// 6. Random exposure against the feed: two pairs of bars, then the feed's shows by ten groups of videos.
(function randomExposure() {
  const pairs = document.getElementById("pairs");
  D.random.pairs.forEach(p => {
    const row = pairs.appendChild(document.createElement("div"));
    row.className = "pair";
    row.innerHTML = `<span class="pname">${p.name}</span>` +
      [["shown at random", p.random, "#B4B9CE"], ["chosen by the feed", p.feed, "#4B4FD9"]].map(([label, v, color]) =>
        `<div class="pbar"><span>${label}</span><div class="ptrack"><i style="width:${(100 * v / 0.55).toFixed(1)}%;background:${color}"></i><b>${pct(v)}</b></div></div>`).join("");
  });
  const W = 1000, H = 260, L = 44, B = 46;
  const svg = el("svg", { viewBox: `0 0 ${W} ${H + B}`, role: "img",
    "aria-label": "Share of the feed's shows going to each of ten groups of videos, from the least to the most watched when shown at random" }, document.getElementById("deciles"));
  const top = 0.35, y = v => 14 + (H - 14) * (1 - v / top), bw = (W - L) / 10;
  [0, 0.1, 0.2, 0.3].forEach(v => {
    el("line", { x1: L, x2: W, y1: y(v), y2: y(v), stroke: v === 0.1 ? "#1B1E3C" : "#D3D6E6", "stroke-dasharray": v === 0.1 ? "3 4" : "" }, svg);
    el("text", { x: L - 8, y: y(v) + 4, "text-anchor": "end" }, svg).textContent = pct(v);
  });
  el("text", { x: L + 6, y: y(0.1) - 7 }, svg).textContent = "an equal split would be 10%";
  D.random.deciles.forEach((v, i) => {
    el("rect", { x: L + i * bw + bw * 0.14, y: y(v), width: bw * 0.72, height: y(0) - y(v), fill: "#4B4FD9", rx: 4 }, svg);
    const t = el("text", { x: L + i * bw + bw / 2, y: y(v) - 7, "text-anchor": "middle", class: "lab" }, svg);
    t.textContent = pct(v);
    t.style.fill = "#1B1E3C";
    el("text", { x: L + i * bw + bw / 2, y: H + 20, "text-anchor": "middle" }, svg).textContent = i + 1;
  });
  el("text", { x: L, y: H + 40 }, svg).textContent = "ten groups of videos by long view rate when shown at random, 1 = lowest";
  el("text", { x: L, y: 8 }, svg).textContent = "share of the feed's shows";
})();
