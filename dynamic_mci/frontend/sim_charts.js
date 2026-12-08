// Charts tab: what the dispatch model did in the last dynamic run, drawn from the run's own events.
// Nothing here calls the solver or changes the run; it only reads simData.
//   1. Patients delivered over time, by triage, with the GREEN-hold window shaded
//   2. Wait from initial triage to dispatch, one dot per patient
//   3. Hospital beds used, split by triage, against each bed pool's capacity (ED treatment-space runs have
//      a monitored pool for RED/YELLOW and a non-monitored pool for GREEN; see dashboard_health.capacity_view)
//   4. Ambulance activity: one row per ambulance, one bar per trip
// Colors: START triage colors, validated (dataviz validator, all pairs) on the light and dark panels.
(() => {
  const NS = "http://www.w3.org/2000/svg";
  const $ = id => document.getElementById(id);
  const TRI = ["RED", "YELLOW", "GREEN"];
  const color = k => `var(--tri-${String(k).toLowerCase()}, var(--muted))`;
  const W = 360;
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const clock = m => { const t = Math.round(Number(m) * 60); return `${Math.floor(t / 3600)}:${String(Math.floor(t / 60) % 60).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}`; };
  const mins = v => `${Math.round(v * 10) / 10} min`;

  // ---------------- tiny SVG kit (one y-axis per chart, hover tooltips) ----------------
  function svg(h, label) {
    const s = document.createElementNS(NS, "svg");
    s.setAttribute("viewBox", `0 0 ${W} ${h}`); s.setAttribute("role", "img"); s.setAttribute("aria-label", label);
    return s;
  }
  function el(parent, tag, attrs, text) {
    const e = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    if (text != null) e.textContent = text;
    parent.appendChild(e); return e;
  }
  // minStep = 1 keeps count axes on whole patients (no 0.25-patient ticks).
  function niceStep(max, n = 4, minStep = 0) {
    const raw = max / n, p = 10 ** Math.floor(Math.log10(raw || 1));
    return Math.max(minStep, [1, 2, 2.5, 5, 10].map(m => m * p).find(s => s >= raw) || p * 10);
  }
  function niceMax(v, n = 4, minStep = 0) { const s = niceStep(v, n, minStep); return Math.max(s, Math.ceil(v / s) * s); }
  const fmtTick = v => String(Number(v.toFixed(3)));
  function tooltip(box) {
    let tip = box.querySelector(".sc-tip");
    if (!tip) { tip = document.createElement("div"); tip.className = "sc-tip"; box.appendChild(tip); }
    return {
      show(html, xFrac, yFrac) {
        if (!tip.isConnected) box.appendChild(tip);
        tip.innerHTML = html; tip.style.display = "block";
        const bw = box.clientWidth, tw = tip.offsetWidth;
        tip.style.left = Math.min(Math.max(0, xFrac * bw - tw / 2), bw - tw) + "px";
        tip.style.top = Math.max(0, yFrac * box.clientHeight - tip.offsetHeight - 10) + "px";
      },
      hide() { tip.style.display = "none"; },
    };
  }
  // Minute axis along the bottom, with recessive vertical grid lines.
  function timeAxis(s, h, pad, xOf, max) {
    const step = niceStep(max, 5);
    for (let i = 0; i * step <= max + 1e-9; i++) {
      const v = i * step;
      el(s, "line", { x1: xOf(v), x2: xOf(v), y1: pad.t, y2: h - pad.b, class: "grid" });
      el(s, "text", { x: xOf(v), y: h - pad.b + 13, "text-anchor": "middle" }, fmtTick(v));
    }
    el(s, "text", { x: W - pad.r, y: h - 2, "text-anchor": "end" }, "minutes since the incident");
  }
  function holdBands(s, h, pad, xOf, holds, label) {
    for (const [a, b] of holds) {
      el(s, "rect", { x: xOf(a), y: pad.t, width: Math.max(1, xOf(b) - xOf(a)), height: h - pad.t - pad.b, class: "sc-hold" });
      if (label) el(s, "text", { x: xOf(a) + 3, y: pad.t + 9, class: "sc-holdlab" }, "GREEN hold");
    }
  }
  function legend(items) {
    const chip = ([lab, css, cls]) => {
      const style = css ? "background:" + css : "";
      return `<span><i class="${cls || ""}" style="${style}"></i>${esc(lab)}</span>`;
    };
    return `<div class="sc-legend">${items.map(chip).join("")}</div>`;
  }
  const triLegend = (extra = []) => legend([...TRI.map(k => [k, color(k)]), ...extra]);

  function hospitalInfo(id) {
    const rows = (typeof activeScenario !== "undefined" && activeScenario?.tables?.["hospitals.csv"]?.rows) || [];
    const h = rows.find(r => r.hospital_id === id);
    const full = h?.name || id;
    let short = full.includes("/") ? full.split("/").pop().trim() : full;
    short = short.replace(/^R Adams Cowley /, "").replace("University of Maryland Medical Center", "UMMC")
      .replace("University of Maryland", "UM").replace(/^The /, "").replace(/^Ascension /, "")
      .replace(" Medical Center", " MC").replace(/ Hospital( Center| of Baltimore)?$/, "").replace("Franklin Square", "Franklin Sq.").replace(/ Campus$/, "");
    if (short.length > 20) short = short.slice(0, 19) + "…";
    return { full, short, level: h?.trauma_level || "" };
  }

  // ---------------- run → chart data ----------------
  function prepare(d) {
    const ev = [...(d.events || [])].sort((a, b) => Number(a.time_min) - Number(b.time_min));
    const triaged = {}, delivered = {}, returned = {}, assigned = [], holds = [];
    let holdStart = null, end = 0;
    for (const e of ev) {
      const t = Number(e.time_min);
      if (e.event === "TRIAGE_COMPLETED" || (e.event === "INITIAL_TRIAGE_VISIBLE" && !(e.patient_id in triaged))) triaged[e.patient_id] = t;
      else if (e.event === "PATIENT_ASSIGNED") assigned.push({ pid: e.patient_id, aid: e.ambulance_id, hid: e.hospital_id, tri: e.observed_triage, t });
      else if (e.event === "PATIENT_DELIVERED") { delivered[e.patient_id] = t; end = Math.max(end, t); }
      else if (e.event === "AMBULANCE_RETURNED") {
        if (!returned[e.ambulance_id]) returned[e.ambulance_id] = [];
        returned[e.ambulance_id].push(t);
      }
      else if (e.event === "GREEN_HOLD_ACTIVATED") holdStart = t;
      else if (e.event === "GREEN_HOLD_RELEASED" && holdStart != null) { holds.push([holdStart, t]); holdStart = null; }
    }
    const trips = assigned.map(a => {
      const at = delivered[a.pid];
      const back = at == null ? null : (returned[a.aid] || []).find(t => t >= at - 1e-9);
      if (back != null) end = Math.max(end, back);
      return { ...a, at, back, wait: triaged[a.pid] == null ? null : a.t - triaged[a.pid] };
    });
    if (holdStart != null) holds.push([holdStart, Math.max(end, holdStart)]);
    // Minutes from which a triage level had no eligible bed left (beds are never released in this model).
    const nb = (d.capacity && !d.capacity.error && d.capacity.no_bed_from) || {}, noBed = [];
    if (nb.RED != null && nb.RED === nb.YELLOW) noBed.push({ t: nb.RED, lab: "RED/YELLOW" });
    else for (const k of ["RED", "YELLOW"]) if (nb[k] != null) noBed.push({ t: nb[k], lab: k });
    if (nb.GREEN != null) noBed.push({ t: nb.GREEN, lab: "GREEN" });
    noBed.sort((a, b) => a.t - b.t);
    return { trips, holds, noBed, end: Math.max(end, 1, ...noBed.map(x => x.t)) };
  }

  // ---------------- 1. deliveries over time ----------------
  function deliveriesChart(box, D) {
    const h = 190 + 11 * D.noBed.length, pad = { l: 34, r: 64, t: 12 + 11 * D.noBed.length, b: 30 };
    const done = D.trips.filter(x => x.at != null);
    const series = TRI.map(k => ({ k, times: done.filter(x => x.tri === k).map(x => x.at).sort((a, b) => a - b) }));
    const xMax = niceMax(D.end, 5), yMax = niceMax(Math.max(1, ...series.map(s => s.times.length)), 4, 1);
    const xOf = v => pad.l + (W - pad.l - pad.r) * v / xMax, yOf = v => h - pad.b - (h - pad.t - pad.b) * v / yMax;
    const s = svg(h, "Cumulative patients delivered by triage over time");
    holdBands(s, h, pad, xOf, D.holds, true);
    const ys = niceStep(yMax, 4, 1);
    for (let v = ys; v <= yMax + 1e-9; v += ys) {
      el(s, "line", { x1: pad.l, x2: W - pad.r, y1: yOf(v), y2: yOf(v), class: "grid" });
      el(s, "text", { x: pad.l - 5, y: yOf(v) + 3, "text-anchor": "end" }, String(v));
    }
    timeAxis(s, h, pad, xOf, xMax);
    // When a triage level ran out of eligible beds: one label row each above the plot, so they never collide.
    D.noBed.forEach((x, i) => {
      const y = 9 + 11 * i, lab = `${x.lab} beds full`, right = xOf(x.t) + 3 + lab.length * 5 < W - pad.r;
      el(s, "line", { x1: xOf(x.t), x2: xOf(x.t), y1: y - 8, y2: h - pad.b, class: "sc-nobed" });
      el(s, "text", { x: xOf(x.t) + (right ? 3 : -3), y, "text-anchor": right ? "start" : "end", class: "sc-holdlab" }, lab);
    });
    const labels = [];
    for (const { k, times } of series) {
      if (!times.length) continue;
      let p = `M${xOf(0)},${yOf(0)}`;
      times.forEach((t, i) => { p += `H${xOf(t)}V${yOf(i + 1)}`; });
      p += `H${xOf(xMax)}`;
      el(s, "path", { d: p, fill: "none", stroke: color(k), "stroke-width": 2, "stroke-linejoin": "round" });
      labels.push({ k, n: times.length, y: yOf(times.length) });
    }
    // Direct labels at the right edge, nudged apart so they never overlap.
    labels.sort((a, b) => a.y - b.y);
    for (let i = 1; i < labels.length; i++) labels[i].y = Math.max(labels[i].y, labels[i - 1].y + 11);
    for (const l of labels) {
      el(s, "circle", { cx: W - pad.r + 7, cy: l.y - 3, r: 3.5, fill: color(l.k) });
      el(s, "text", { x: W - pad.r + 14, y: l.y, class: "lab" }, `${l.k} ${l.n}`);
    }
    box.replaceChildren(s);
    // Crosshair + tooltip: counts delivered by each minute.
    const tip = tooltip(box), n = 80, step = (W - pad.l - pad.r) / n;
    const cross = el(s, "line", { y1: pad.t, y2: h - pad.b, class: "grid", "stroke-dasharray": "3 3", visibility: "hidden" });
    for (let i = 0; i <= n; i++) {
      const t = xMax * i / n, x = xOf(t);
      const r = el(s, "rect", { x: x - step / 2, y: 0, width: step, height: h, fill: "transparent" });
      r.addEventListener("mouseenter", () => {
        cross.setAttribute("x1", x); cross.setAttribute("x2", x); cross.setAttribute("visibility", "visible");
        const rows = series.map(({ k, times }) => `${k} ${times.filter(v => v <= t + 1e-9).length}`).join(" · ");
        const held = D.holds.some(([a, b]) => t >= a && t <= b) ? "<br>GREEN hold active" : "";
        const full = D.noBed.filter(z => t >= z.t).map(z => `<br>No ${z.lab} bed left (since ${Math.round(z.t)} min)`).join("");
        tip.show(`<b>${Math.round(t)} min</b>Delivered: ${rows}${held}${full}`, x / W, 0.25);
      });
      r.addEventListener("mouseleave", () => { cross.setAttribute("visibility", "hidden"); tip.hide(); });
    }
  }

  // ---------------- 2. wait from triage to dispatch ----------------
  function waitChart(box, D) {
    const rowH = 34, pad = { l: 52, r: 14, t: 8, b: 30 }, h = pad.t + rowH * 3 + pad.b;
    const pts = D.trips.filter(x => x.wait != null && TRI.includes(x.tri));
    const xMax = niceMax(Math.max(5, ...pts.map(x => x.wait)), 5);
    const xOf = v => pad.l + (W - pad.l - pad.r) * v / xMax;
    const s = svg(h, "Minutes each patient waited from initial triage to dispatch");
    timeAxis(s, h, pad, xOf, xMax);
    s.lastChild.textContent = "minutes from initial triage to dispatch";
    const tip = tooltip(box);
    TRI.forEach((k, r) => {
      const mid = pad.t + rowH * r + rowH / 2, rowPts = pts.filter(x => x.tri === k);
      el(s, "text", { x: pad.l - 8, y: mid - 2, "text-anchor": "end", class: "lab" }, k);
      el(s, "text", { x: pad.l - 8, y: mid + 9, "text-anchor": "end" }, `n=${rowPts.length}`);
      rowPts.forEach((x, i) => {
        const jitter = ((i * 37) % 17 - 8) * 0.9;
        const c = el(s, "circle", { cx: xOf(x.wait), cy: mid + jitter, r: 3, fill: color(k), "fill-opacity": 0.7, class: "sc-dot" });
        c.addEventListener("mouseenter", () => tip.show(
          `<b>${esc(x.pid)} · ${k}</b>Waited ${mins(x.wait)} after triage<br>Dispatched ${clock(x.t)} by ${esc(x.aid)}<br>to ${esc(hospitalInfo(x.hid).short)}`,
          xOf(x.wait) / W, (mid - 6) / h));
        c.addEventListener("mouseleave", () => tip.hide());
      });
      if (rowPts.length) {
        const w = rowPts.map(x => x.wait).sort((a, b) => a - b), med = w[Math.floor((w.length - 1) / 2)];
        el(s, "line", { x1: xOf(med), x2: xOf(med), y1: mid - 13, y2: mid + 13, class: "sc-median" });
        el(s, "text", { x: Math.min(xOf(med) + 4, W - pad.r - 70), y: mid - 9, class: "lab" }, `median ${mins(med)}`);
      }
    });
    box.replaceChildren(s);
  }

  // ---------------- 3. hospital beds used ----------------
  const POOL_ORDER = { MONITORED: 0, NON_MONITORED: 1, ANY: 2 };
  const POOL_NAME = { MONITORED: "monitored", NON_MONITORED: "non-monitored", ANY: "beds" };
  function bedRows(D, d) {
    const C = d.capacity && !d.capacity.error ? d.capacity : null;
    const spaceOf = Object.fromEntries((d.patients || []).map(p => [p.id, p.space_type || "ANY"]));
    const used = {}, key = (h, sp) => `${h}|${sp}`;
    for (const x of D.trips) {
      const u = (used[key(x.hid, spaceOf[x.pid] || "ANY")] ||= { RED: 0, YELLOW: 0, GREEN: 0, n: 0 });
      u[x.tri] = (u[x.tri] || 0) + 1; u.n++;
    }
    const limit = typeof NO_BED_LIMIT === "number" ? NO_BED_LIMIT : 999;
    const pools = C ? C.pools : Object.keys(used).map(k => {
      const hid = k.split("|")[0];
      return { hospital_id: hid, space: "ANY", initial: d.hospital_capacity_final?.[hid]?.initial ?? null, accepts: null, full_at: null };
    });
    const rows = pools.map(p => ({ ...p, cap: p.initial != null && Number(p.initial) < limit ? Number(p.initial) : null,
      u: used[key(p.hospital_id, p.space)] || { n: 0 }, unused: Array.isArray(p.accepts) && !p.accepts.length }))
      .filter(r => r.u.n || r.cap);
    const total = {};
    for (const r of rows) total[r.hospital_id] = (total[r.hospital_id] || 0) + r.u.n;
    rows.sort((a, b) => total[b.hospital_id] - total[a.hospital_id] || a.hospital_id.localeCompare(b.hospital_id) ||
      POOL_ORDER[a.space] - POOL_ORDER[b.space]);
    return { rows, typed: !!C?.typed };
  }
  function bedsChart(box, D, d) {
    const { rows, typed } = bedRows(D, d);
    $("sc-beds-note").textContent = typed
      ? "Each bar is one pool of ED treatment spaces; the pale track is its capacity. RED and YELLOW need a monitored space (R/Y) at a trauma center; GREEN need a non-monitored space (G) at any general ED. Each patient goes to the nearest eligible hospital with a free space of the right type (objective level 3). Hatched: monitored spaces at hospitals that receive GREEN only, which no patient may use."
      : "Each patient goes to the nearest compatible hospital with a free bed (objective level 3)." +
        (rows.some(r => r.cap) ? " The pale track is the hospital's MCI bed capacity." : " This scenario sets no bed limit.");
    $("sc-legend3").innerHTML = triLegend([...(rows.some(r => r.cap) ? [["Free capacity", "", "sc-trackkey"]] : []),
      ...(typed ? [["Space no patient may use", "", "sc-hatchkey"]] : [])]);
    if (!rows.length) { box.innerHTML = '<p class="small">No patient was dispatched.</p>'; return; }
    const rowH = 17, gap = 7, pad = { l: 118, r: 86, t: 4, b: 6 };
    let y = pad.t, prev = null;
    const ys = rows.map(r => { if (prev && r.hospital_id !== prev) y += gap; prev = r.hospital_id; const v = y; y += rowH; return v; });
    const h = y + pad.b;
    const xMax = Math.max(1, ...rows.map(r => Math.max(r.u.n, r.cap ?? 0)));
    const xOf = v => pad.l + (W - pad.l - pad.r) * v / xMax;
    const s = svg(h, "Beds used at each hospital against capacity, by bed pool and triage");
    const defs = el(s, "defs", {});
    const pat = el(defs, "pattern", { id: "sc-hatch", patternUnits: "userSpaceOnUse", width: 5, height: 5, patternTransform: "rotate(45)" });
    el(pat, "rect", { width: 2, height: 5, class: "sc-hatchline" });
    const tip = tooltip(box);
    rows.forEach((r, i) => {
      const yy = ys[i] + 3, info = hospitalInfo(r.hospital_id), first = i === 0 || rows[i - 1].hospital_id !== r.hospital_id;
      if (first) el(s, "text", { x: pad.l - 8, y: yy + 8, "text-anchor": "end", class: "lab" }, info.short);
      if (r.cap) el(s, "rect", { x: pad.l, y: yy, width: Math.max(1, xOf(r.cap) - pad.l), height: 10, rx: 2,
        class: r.unused ? "sc-unused" : "sc-track" });
      let x0 = pad.l;
      for (const k of TRI) {
        if (!r.u[k]) continue;
        const wpx = Math.max(1.5, xOf(r.u[k]) - pad.l - 2);
        el(s, "rect", { x: x0, y: yy, width: wpx, height: 10, rx: 2, fill: color(k) });
        x0 += wpx + 2; // 2px surface gap between segments
      }
      const tag = r.space === "ANY" ? "" : r.unused ? "" : `${(r.accepts || []).map(k => k[0]).join("/")} `;
      const label = r.unused ? `${r.cap} unused` : r.cap ? `${tag}${r.u.n}/${r.cap}${r.u.n >= r.cap ? " full" : ""}` : `${tag}${r.u.n} (no limit)`;
      el(s, "text", { x: xOf(Math.max(r.u.n, r.cap ?? 0)) + 4, y: yy + 8 }, label);
      const hit = el(s, "rect", { x: 0, y: ys[i], width: W, height: rowH, fill: "transparent" });
      const who = r.unused ? "No triage level may use this space here" : r.accepts ? `For ${r.accepts.join(" and ")}` : "";
      hit.addEventListener("mouseenter", () => tip.show(
        `<b>${esc(info.full)}</b>Trauma level: ${esc(info.level || "–")}<br>` +
        (r.space === "ANY" ? "MCI beds" : `${POOL_NAME[r.space][0].toUpperCase()}${POOL_NAME[r.space].slice(1)} ED spaces`) + (who ? ` · ${esc(who)}` : "") + "<br>" +
        (r.u.n ? TRI.filter(k => r.u[k]).map(k => `${k} ${r.u[k]}`).join(" · ") + "<br>" : "") +
        (r.cap ? `${r.u.n} of ${r.cap} used${r.full_at != null ? ` · full from ${Math.round(r.full_at)} min` : ""}` : "No bed limit in this scenario"),
        0.5, ys[i] / h));
      hit.addEventListener("mouseleave", () => tip.hide());
    });
    box.replaceChildren(s);
  }

  // ---------------- 4. ambulance activity ----------------
  function fleetChart(box, D) {
    const byAmb = {};
    for (const x of D.trips) {
      if (!byAmb[x.aid]) byAmb[x.aid] = [];
      byAmb[x.aid].push(x);
    }
    const ids = Object.keys(byAmb).sort((a, b) => byAmb[a][0].t - byAmb[b][0].t || a.localeCompare(b));
    if (!ids.length) { box.innerHTML = '<p class="small">No ambulance was dispatched.</p>'; return; }
    const rowH = Math.max(5, Math.min(12, Math.floor(300 / ids.length))), pad = { l: 8, r: 14, t: 4, b: 30 };
    const h = pad.t + rowH * ids.length + pad.b;
    const xMax = niceMax(D.end, 5), xOf = v => pad.l + (W - pad.l - pad.r) * v / xMax;
    const s = svg(h, "Each ambulance's trips over time");
    holdBands(s, h, pad, xOf, D.holds, false);
    timeAxis(s, h, pad, xOf, xMax);
    const tip = tooltip(box);
    ids.forEach((aid, r) => {
      const y = pad.t + rowH * r, bh = rowH - 2;
      for (const x of byAmb[aid]) {
        const atHosp = x.at ?? xMax, back = x.back ?? atHosp;
        el(s, "rect", { x: xOf(x.t), y, width: Math.max(1, xOf(atHosp) - xOf(x.t)), height: bh, rx: 1, fill: color(x.tri) });
        if (back > atHosp) el(s, "rect", { x: xOf(atHosp) + 1, y, width: Math.max(1, xOf(back) - xOf(atHosp) - 1), height: bh, rx: 1, class: "sc-idle" });
        const hit = el(s, "rect", { x: xOf(x.t), y: y - 1, width: Math.max(4, xOf(back) - xOf(x.t)), height: rowH, fill: "transparent" });
        hit.addEventListener("mouseenter", () => tip.show(
          `<b>${esc(aid)} · ${esc(x.pid)} ${esc(x.tri)}</b>Dispatched ${clock(x.t)} → ${esc(hospitalInfo(x.hid).short)}<br>` +
          `At hospital ${x.at == null ? "–" : clock(x.at)} · back on scene ${x.back == null ? "–" : clock(x.back)}`,
          xOf(x.t) / W, y / h));
        hit.addEventListener("mouseleave", () => tip.hide());
      }
    });
    box.replaceChildren(s);
  }

  // ---------------- summary + public API ----------------
  function stats(d, D) {
    const done = D.trips.filter(x => x.at != null), last = Math.max(0, ...done.map(x => x.at));
    const holdTxt = D.holds.length ? D.holds.map(([a, b]) => `${Math.round(a)}–${Math.round(b)}`).join(", ") + " min" : "never active";
    const o = d.capacity && !d.capacity.error ? d.capacity.outcome : null;
    const outcome = o ? `<div class="metric"><strong>${o.expectant}</strong><span>Expectant (BLACK): ${o.expectant_at_triage} at initial triage, ${o.expectant - o.expectant_at_triage} after deteriorating</span></div>` +
      `<div class="metric"><strong>${o.waiting + o.in_transport}</strong><span>${o.complete ? "Still waiting at end (incident complete)" : `Not delivered by ${Math.round(o.horizon_min ?? 0)} min: incident not complete`}</span></div>` : "";
    return `<div class="metrics">` +
      `<div class="metric"><strong>${done.length} / ${d.transport_patients ?? "–"}</strong><span>Patients delivered</span></div>` + outcome +
      `<div class="metric"><strong>${Math.round(last)} min</strong><span>Last hospital arrival</span></div>` +
      `<div class="metric"><strong>${holdTxt}</strong><span>GREEN hold</span></div>` +
      `<div class="metric"><strong>${(d.optimizer_decisions || []).length}</strong><span>Gurobi decisions</span></div></div>`;
  }
  function render(d) {
    const empty = $("sc-empty"), body = $("sc-body"), ok = !!d && d.mode === "dynamic";
    document.querySelectorAll("#pane-charts .sc-only").forEach(sec => { sec.hidden = !ok; });
    if (!ok) {
      empty.textContent = d ? "Charts are drawn from Dynamic Gurobi runs. Switch the mode on the Simulation tab and run again." : "Run a Dynamic Gurobi simulation on the Simulation tab to draw these charts.";
      empty.hidden = false; body.hidden = true; return;
    }
    const D = prepare(d);
    empty.hidden = true; body.hidden = false;
    $("sc-stats").innerHTML = stats(d, D);
    $("sc-legend1").innerHTML = triLegend([["GREEN hold", "", "sc-holdkey"]]);
    $("sc-legend4").innerHTML = triLegend([["Hospital turnover + drive back", "", "sc-idlekey"]]);
    deliveriesChart($("sc-deliveries"), D);
    waitChart($("sc-wait"), D);
    bedsChart($("sc-beds"), D, d);
    fleetChart($("sc-fleet"), D);
  }
  window.simCharts = { render, clear: () => render(null) };
  render(null);
})();
