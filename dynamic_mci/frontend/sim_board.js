// Casualty board with two views.
//  * CCP: click the CCP marker on the map (or "CCP board" on the Simulation tab). Every patient is a small
//    figure with a condition bar; figures are triaged, wait in priority rows, load into an ambulance and
//    move on to the hospital that received them.
//  * Hospital: click a hospital (its bed-count pin or its circle) or "Hospital board". Shows that hospital's
//    beds (free / reserved for a patient on the way / occupied), patients on the way, ambulances doing
//    turnover there, and beds in use over time.
//
// Data: simData.patient_board from dashboard_health.py. The condition bar replays the simulator's own
// deterioration (exposure from initial triage, slower while a provider stabilises the patient, stopped
// once loading starts); the server checks that replay against the stage changes the simulator logged.
// Condition 100 = start of GREEN, 67 = start of YELLOW, 33 = start of RED, 0 = BLACK (expectant, not death).
// Beds follow the run's bed-ledger rule: reserved at assignment, occupied on arrival, never released.
// Bed pools come from simData.capacity (dashboard_health.capacity_view). An ED treatment-space run has two
// pools per hospital: monitored spaces (RED/YELLOW, trauma centers only) and non-monitored spaces (GREEN);
// a licensed-inpatient run has one pool. A pool no triage level may use is drawn hatched.
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const GROUPS = [
    ["RED", "RED tag"], ["YELLOW", "YELLOW tag"], ["GREEN", "GREEN tag"],
    ["UNTRIAGED", "Not yet triaged"], ["EXPECTANT", "Expectant (BLACK tag)"],
  ];
  const TAGS = ["RED", "YELLOW", "GREEN"];
  const FIG = '<svg viewBox="0 0 12 16" aria-hidden="true"><circle cx="6" cy="3.3" r="2.9"/>' +
    '<path d="M.8 15.6v-4C.8 8.7 3 7 6 7s5.2 1.7 5.2 4.6v4z"/></svg><i class="pb-bar"><b></b></i>';
  const EPS = 1e-6, BED_CELLS_MAX = 600;
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const clock = t => {
    const s = Math.max(0, Math.round(t * 60));
    return `${Math.floor(s / 3600)}:${String(Math.floor(s % 3600 / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
  };
  const mins = m => `${Math.round(m)} min`;
  const noLimit = () => (typeof NO_BED_LIMIT === "number" ? NO_BED_LIMIT : 999);
  const run = () => (typeof simData !== "undefined" ? simData : null);

  let D = null, root = null, tip = null, pageCcp = null, pageHosp = null, ccpMarker = null;
  let visible = false, view = "ccp", hospId = null, lastT = 0;
  let lastSig = "", prevT = null, lastHSig = "", prevHT = null, lastTurnSig = null, chartCursors = [], chartFor = null;
  let C = null; // simData.capacity: bed pools, when each triage level ran out of beds, incident outcome
  let holds = [], hospOrder = [], allHosp = [], byId = new Map();
  const hosp = new Map(); // hospital id -> {pts, asg (sorted), dlv (sorted), turn, pools: space -> {asg, dlv}}
  const nodes = new Map(), chips = new Map(), hospBoxes = new Map(); // CCP view
  const hnodes = new Map(), hchips = new Map(), beds = new Map(), poolEls = new Map(); // hospital view
  const hospPins = new Map();

  // ---------------- data helpers ----------------
  // Last entry of a time-sorted [[t, value], ...] list at or before t.
  function at(list, t) {
    let lo = 0, hi = list.length - 1, ans = null;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      if (list[mid][0] <= t + EPS) { ans = list[mid]; lo = mid + 1; } else hi = mid - 1;
    }
    return ans;
  }
  // How many values of a sorted array are at or before t.
  function countUpTo(arr, t) {
    let lo = 0, hi = arr.length;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (arr[mid] <= t + EPS) lo = mid + 1; else hi = mid; }
    return lo;
  }
  function condition(p, t) {
    const h = p.health;
    if (!h.length) return 100;
    let lo = 0, hi = h.length - 1;
    if (t <= h[0][0]) return h[0][1];
    if (t >= h[hi][0]) return h[hi][1];
    while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (h[mid][0] <= t) lo = mid; else hi = mid; }
    const [t0, v0] = h[lo], [t1, v1] = h[hi];
    return t1 - t0 < EPS ? v1 : v0 + (v1 - v0) * (t - t0) / (t1 - t0);
  }
  function hospitalRow(id) {
    const rows = (typeof activeScenario !== "undefined" && activeScenario?.tables?.["hospitals.csv"]?.rows) || [];
    return rows.find(r => r.hospital_id === id);
  }
  function hospital(id) {
    const h = hospitalRow(id);
    const full = h?.name || id || "?";
    let short = full.includes("/") ? full.split("/").pop().trim() : full;
    short = short.replace(/^R Adams Cowley /, "").replace("University of Maryland Medical Center", "UMMC")
      .replace("University of Maryland", "UM").replace(/^The /, "").replace(/^Ascension /, "")
      .replace(" Medical Center", " MC").replace(/ Hospital( Center| of Baltimore)?$/, "")
      .replace("Franklin Square", "Franklin Sq.").replace(/ Campus$/, "");
    return { full, short, level: h?.trauma_level || "" };
  }
  function capOf(hid) {
    const c = run()?.hospital_capacity_final?.[hid]?.initial;
    return c == null ? null : Number(c);
  }
  const limitedCap = c => c != null && c < noLimit();

  // Bed pools of a hospital, monitored first. Without a capacity view, one pool from the final ledger.
  const ORDER = { MONITORED: 0, NON_MONITORED: 1, ANY: 2 };
  const poolKey = p => p.space || "ANY";
  function poolsOf(hid) {
    const list = (C?.pools || []).filter(p => p.hospital_id === hid).sort((a, b) => ORDER[a.space] - ORDER[b.space]);
    return list.length ? list : [{ hospital_id: hid, space: "ANY", initial: capOf(hid), accepts: null, full_at: null }];
  }
  const usable = pool => pool.accepts == null || pool.accepts.length > 0;
  const limited = pool => limitedCap(pool.initial == null ? null : Number(pool.initial));
  const tagsShort = pool => (pool.accepts || []).map(k => k[0]).join("/");
  const tagsLong = pool => (pool.accepts || []).join(" and ");
  const poolName = pool => ({ MONITORED: "Monitored spaces", NON_MONITORED: "Non-monitored spaces" }[pool.space] || "Beds");
  function published(pool) {
    const h = hospitalRow(pool.hospital_id);
    return { MONITORED: h?.ed_monitored_spaces, NON_MONITORED: h?.ed_non_monitored_spaces }[pool.space];
  }
  function unusedWhy(pool) {
    return pool.space === "MONITORED"
      ? "this hospital receives GREEN only, and GREEN may not use monitored space"
      : "no triage level may use this space here";
  }
  // What a triage level needs, in words, for the "no bed left" notes.
  const needOf = tag => (!C?.typed ? "bed at a compatible hospital"
    : tag === "GREEN" ? "non-monitored space at any hospital" : "monitored space at a trauma center");
  const noBedAt = (tag, t) => C?.no_bed_from?.[tag] != null && t >= C.no_bed_from[tag] - EPS;

  // Where a patient is at time t, from the run's recorded times.
  function stateAt(p, t) {
    const tag = at(p.tags, t)?.[1] ?? null;
    const stage = at(p.stages, t)?.[1] ?? p.initial;
    const base = { tag, stage };
    if (p.ready > t + EPS) return { ...base, zone: "out" };
    if (p.delivered != null && p.delivered <= t + EPS) return { ...base, zone: "hosp" };
    if (p.departed != null && p.departed <= t + EPS) return { ...base, zone: "amb", sub: "transport" };
    if (p.assigned != null && p.assigned <= t + EPS) return { ...base, zone: "amb", sub: "loading" };
    if (tag === "BLACK") return { ...base, zone: "ccp", group: "EXPECTANT" };
    if (!tag) return { ...base, zone: "ccp", group: "UNTRIAGED", triaging: p.triage_start != null && p.triage_start <= t + EPS };
    const stab = p.stab.some(([a, b]) => a <= t + EPS && t < b - EPS);
    return { ...base, zone: "ccp", group: tag, stab };
  }
  const holdAt = t => holds.some(([a, b]) => t >= a - EPS && t < b - EPS);

  // ---------------- DOM ----------------
  function build() {
    root = document.createElement("div");
    root.id = "pboard"; root.className = "pb"; root.hidden = true;
    root.innerHTML =
      `<header class="pb-head"><div class="pb-title"><b id="pbTitle">Casualty collection point</b><span id="pbClock"></span></div>` +
      `<div class="pb-nav"><button type="button" class="pb-navb" id="pbToCcp">CCP</button>` +
      `<select id="pbHospSel" aria-label="Hospital"></select>` +
      `<button class="pb-x" type="button" aria-label="Close board">×</button></div></header>` +
      `<div class="pb-legend"><span><i class="pb-key fig"></i>figure colour = triage tag EMS has given</span>` +
      `<span><i class="pb-key bar"></i>bar = simulated condition, coloured by the true stage</span>` +
      `<span class="pb-ccponly"><i class="pb-key stab">+</i>being stabilised</span><span class="pb-ccponly"><i class="pb-key stale">!</i>tag behind true stage</span>` +
      `<span class="pb-ccponly"><i class="pb-key tri"></i>being triaged</span>` +
      `<span class="pb-hosponly"><i class="pb-key res"></i>bed reserved for a patient on the way</span>` +
      `<span class="pb-hosponly"><i class="pb-key free"></i>free bed</span>` +
      `<span class="pb-hosponly"><i class="pb-key na"></i>space no patient may use here</span></div>` +
      // CCP view
      `<div class="pb-page" data-page="ccp"><div class="pb-counts" id="pbCounts"></div>` +
      `<section class="pb-zone"><h3>At the CCP <span class="pb-hint">left-most in a row has waited longest since triage: next to go within its tag</span></h3>` +
      GROUPS.map(([g, lab]) => `<div class="pb-group" data-g="${g}"><div class="pb-glab"><b>${lab}</b><span></span></div><div class="pb-figs"></div></div>`).join("") +
      `</section>` +
      `<section class="pb-zone"><h3>Loading and in ambulances <span class="pb-hint" id="pbAmbN"></span></h3><div class="pb-chips"></div></section>` +
      `<section class="pb-zone"><h3>Delivered to hospitals <span class="pb-hint">click a hospital for its board</span></h3><div class="pb-hosps"></div></section></div>` +
      // Hospital view
      `<div class="pb-page" data-page="hosp" hidden><p class="ph-service" id="phService"></p><div class="pb-counts" id="phCounts"></div>` +
      `<section class="pb-zone"><h3>Beds in use over time</h3><div id="phLegend" class="ph-legend"></div><div id="phChart" class="ph-chart"></div></section>` +
      `<section class="pb-zone"><h3>On the way here <span class="pb-hint" id="phWayN"></span></h3><div class="pb-chips" id="phWay"></div></section>` +
      `<section class="pb-zone"><h3>Beds <span class="pb-hint" id="phBedsHint"></span></h3><div class="ph-beds" id="phBeds"></div>` +
      `<p class="pb-hint ph-rule" id="phRule"></p></section>` +
      `<section class="pb-zone"><h3>Ambulances doing turnover here <span class="pb-hint" id="phTurnN"></span></h3><div class="ph-turn" id="phTurn"></div></section></div>` +
      `<p class="pb-foot" id="pbFoot"></p><div class="pb-tip" hidden></div>`;
    document.querySelector(".map-wrap").appendChild(root);
    tip = root.querySelector(".pb-tip");
    pageCcp = root.querySelector('[data-page="ccp"]');
    pageHosp = root.querySelector('[data-page="hosp"]');
    root.querySelector(".pb-x").onclick = close;
    $("pbToCcp").onclick = open;
    $("pbHospSel").onchange = e => openHospital(e.target.value);
    pageCcp.querySelector(".pb-hosps").addEventListener("click", e => {
      const box = e.target.closest(".pb-hosp");
      if (box?.dataset.hid) openHospital(box.dataset.hid);
    });
    root.addEventListener("mouseover", e => { const n = e.target.closest(".pb-p"); if (n) showTip(n); });
    root.addEventListener("mouseout", e => { if (e.target.closest(".pb-p")) tip.hidden = true; });
    root.addEventListener("scroll", () => { tip.hidden = true; });
    document.addEventListener("keydown", e => { if (e.key === "Escape" && visible) close(); });
  }
  function figure(store, p) {
    let n = store.get(p.id);
    if (!n) {
      n = document.createElement("div");
      n.className = "pb-p"; n.dataset.id = p.id; n.innerHTML = FIG; n._k = "";
      store.set(p.id, n);
    }
    return n;
  }
  function chip(store, figs, p, destText) {
    let c = store.get(p.id);
    if (!c) {
      c = document.createElement("div");
      c.className = "pb-chip";
      c.innerHTML = `<span class="pb-slot"></span><span class="pb-ct"><b>${esc(p.ambulance)}</b><span></span>` +
        `<span class="pb-dest">${esc(destText)}</span></span>`;
      store.set(p.id, c);
    }
    const slot = c.firstChild, n = figure(figs, p);
    if (n.parentNode !== slot) slot.appendChild(n);
    return c;
  }
  function hospBox(hid) {
    let b = hospBoxes.get(hid);
    if (!b) {
      const info = hospital(hid);
      b = document.createElement("div");
      b.className = "pb-hosp"; b.dataset.hid = hid; b.title = `${info.full}: click for this hospital's board`;
      b.innerHTML = `<div class="pb-hname"><b>${esc(info.short)}</b><span></span></div><div class="pb-figs"></div>`;
      hospBoxes.set(hid, b);
    }
    return b;
  }

  // Move figures with move(); animate the moves (FLIP) during normal playback, not when seeking.
  function flip(store, animate, move) {
    const first = new Map();
    if (animate) for (const [id, n] of store) if (n.isConnected) first.set(id, n.getBoundingClientRect());
    move();
    if (!animate) return;
    const moved = [];
    for (const [id, n] of store) {
      const a = first.get(id);
      if (!a || !n.isConnected) continue;
      const b = n.getBoundingClientRect(), dx = a.left - b.left, dy = a.top - b.top;
      if (Math.abs(dx) < 0.5 && Math.abs(dy) < 0.5) continue;
      n.style.transition = "none";
      n.style.transform = `translate(${dx}px,${dy}px)`;
      moved.push(n);
    }
    if (!moved.length) return;
    void root.offsetWidth; // apply the inverted positions before animating back to zero
    for (const n of moved) { n.style.transition = ""; n.style.transform = ""; }
  }
  function dropDetached(store) {
    for (const [id, el] of [...store]) if (!el.isConnected) store.delete(id);
  }

  // Per-frame look of one figure: tag colour, bar width/colour, badges.
  function paint(n, s, h) {
    const k = `${s.tag}|${s.stage}|${h.toFixed(1)}|${s.stab ? 1 : 0}|${s.triaging ? 1 : 0}|${s.zone}`;
    if (n._k === k) return;
    n._k = k;
    n.dataset.tag = s.tag || "NONE";
    const bar = n.querySelector(".pb-bar b");
    bar.style.width = `${Math.max(0, Math.min(100, h))}%`;
    bar.dataset.stage = s.stage;
    n.classList.toggle("stab", !!s.stab);
    n.classList.toggle("tri", !!s.triaging);
    n.classList.toggle("stale", s.zone === "ccp" && !!s.tag && s.tag !== "BLACK" && s.tag !== s.stage);
  }

  // ---------------- map pins (live counts, always updated) ----------------
  function updatePins(t) {
    const pin = ccpMarker?.getElement()?.querySelector("b");
    if (pin) {
      let n = 0;
      for (const p of D.patients) {
        if (p.ready > t + EPS || (p.assigned != null && p.assigned <= t + EPS)) continue;
        if (at(p.tags, t)?.[1] !== "BLACK") n++;
      }
      pin.textContent = n;
    }
    for (const [hid, m] of hospPins) {
      const el = m.getElement()?.querySelector(".hosp-pin");
      if (!el) continue;
      const H = hosp.get(hid), pools = poolsOf(hid).filter(p => usable(p) && Number(p.initial) !== 0);
      let html = "", full = pools.length > 0;
      for (const pool of pools) {
        const used = countUpTo(H?.pools.get(pool.space)?.asg || [], t), isFull = limited(pool) && used >= Number(pool.initial);
        full = full && isFull;
        html += (pool.space !== "ANY" ? `<em>${tagsShort(pool)}</em>` : "") + `<b>${used}</b>` +
          (limited(pool) ? `<span class="${isFull ? "f" : ""}">/${pool.initial}</span>` : "");
      }
      if (el._h !== html) { el.querySelector(".hp-t").innerHTML = html || "<span>no usable beds</span>"; el._h = html; }
      el.classList.toggle("full", full);
    }
  }

  // ---------------- CCP view ----------------
  function renderCcp(t) {
    const groups = Object.fromEntries(GROUPS.map(([g]) => [g, []])), amb = [], delivered = new Map(), st = new Map();
    let loading = 0;
    for (const p of D.patients) {
      const s = stateAt(p, t);
      st.set(p.id, s);
      if (s.zone === "ccp") groups[s.group].push(p);
      else if (s.zone === "amb") { amb.push(p); if (s.sub === "loading") loading++; }
      else if (s.zone === "hosp") { if (!delivered.has(p.hospital)) delivered.set(p.hospital, []); delivered.get(p.hospital).push(p); }
    }
    const waitKey = p => p.triage_done ?? Infinity;
    for (const g of TAGS) groups[g].sort((a, b) => waitKey(a) - waitKey(b) || a.id.localeCompare(b.id));
    amb.sort((a, b) => a.assigned - b.assigned || a.id.localeCompare(b.id));
    for (const list of delivered.values()) list.sort((a, b) => a.delivered - b.delivered || a.id.localeCompare(b.id));

    const sig = [...GROUPS.map(([g]) => groups[g].map(p => p.id).join(",")), amb.map(p => p.id).join(","),
      ...hospOrder.map(h => (delivered.get(h) || []).map(p => p.id).join(","))].join("|");
    if (sig !== lastSig) {
      flip(nodes, prevT != null && Math.abs(t - prevT) < 6, () => {
        for (const [g] of GROUPS) pageCcp.querySelector(`[data-g="${g}"] .pb-figs`).replaceChildren(...groups[g].map(p => figure(nodes, p)));
        pageCcp.querySelector(".pb-chips").replaceChildren(...amb.map(p => chip(chips, nodes, p, `→ ${hospital(p.hospital).short}`)));
        for (const hid of hospOrder) hospBox(hid).lastChild.replaceChildren(...(delivered.get(hid) || []).map(p => figure(nodes, p)));
      });
      dropDetached(chips);
      lastSig = sig;
    }
    prevT = t;

    for (const p of D.patients) {
      const n = nodes.get(p.id);
      if (n?.isConnected) paint(n, st.get(p.id), condition(p, t));
    }
    for (const p of amb) {
      const c = chips.get(p.id), s = st.get(p.id);
      c.classList.toggle("loading", s.sub === "loading");
      c.querySelector(".pb-ct > span").textContent = s.sub === "loading" ? "loading" : `arrives ${clock(p.delivered ?? t)}`;
    }
    const hold = holdAt(t);
    for (const [g] of GROUPS) {
      const list = groups[g], el = pageCcp.querySelector(`[data-g="${g}"]`);
      let note = `${list.length}`;
      if (g === "GREEN" && hold && list.length) note += " · held: GREEN hold is on";
      if (g === "UNTRIAGED") { const k = list.filter(p => st.get(p.id).triaging).length; if (k) note += ` · ${k} being triaged`; }
      if (TAGS.includes(g)) { const k = list.filter(p => st.get(p.id).stab).length; if (k) note += ` · ${k} stabilised`; }
      const noBed = TAGS.includes(g) && list.length > 0 && noBedAt(g, t);
      if (noBed) note += ` · no ${needOf(g)} left since ${clock(C.no_bed_from[g])}: cannot be dispatched`;
      el.classList.toggle("nobed", noBed);
      if (g === "EXPECTANT" && list.length) {
        const k = list.filter(p => p.tags[0]?.[1] === "BLACK").length;
        note += ` · ${k} tagged BLACK at initial triage, ${list.length - k} after deteriorating while waiting`;
      }
      el.querySelector(".pb-glab span").textContent = note;
      el.hidden = !list.length && (g === "UNTRIAGED" || g === "EXPECTANT");
    }
    for (const hid of hospOrder) hospBox(hid).querySelector(".pb-hname span").textContent = boxLabel(hid, delivered.get(hid) || []);
    const nDelivered = [...delivered.values()].reduce((a, l) => a + l.length, 0);
    const atCcp = GROUPS.slice(0, 4).reduce((n, [g]) => n + groups[g].length, 0);
    $("pbAmbN").textContent = amb.length ? `${loading} loading · ${amb.length - loading} on the road` : "none right now";
    $("pbCounts").innerHTML =
      `<span><b>${atCcp}</b> at the CCP</span><span><b>${amb.length}</b> loading or in ambulances</span>` +
      `<span><b>${nDelivered}</b> delivered</span><span><b>${groups.EXPECTANT.length}</b> expectant</span>` +
      (hold ? `<span class="pb-hold">GREEN hold on</span>` : "") + noBedBadge(t);
  }
  function noBedBadge(t) {
    const out = TAGS.filter(g => noBedAt(g, t));
    return out.length ? `<span class="pb-nobed">No eligible bed left for ${out.join(", ")}</span>` : "";
  }
  // Delivered patients against beds, per pool ("R/Y 20/20 · G 4/4" for ED treatment spaces).
  function boxLabel(hid, list) {
    const pools = poolsOf(hid).filter(p => usable(p) && Number(p.initial) !== 0);
    if (pools.length === 1 && pools[0].space === "ANY") {
      const c = pools[0].initial;
      return limitedCap(c == null ? null : Number(c)) ? `${list.length} / ${c} beds` : `${list.length}`;
    }
    return pools.map(pool => `${tagsShort(pool)} ${list.filter(p => poolKey(p) === pool.space).length}/${pool.initial}`).join(" · ");
  }

  // ---------------- hospital view ----------------
  function bedCell(p) {
    let b = beds.get(p.id);
    if (!b) { b = document.createElement("div"); b.className = "pb-bed occ"; beds.set(p.id, b); }
    const n = figure(hnodes, p);
    if (n.parentNode !== b) b.appendChild(n);
    return b;
  }
  function ghostBed(p) {
    const b = document.createElement("div");
    b.className = "pb-bed res";
    b.dataset.tag = at(p.tags, p.assigned)?.[1] || "NONE";
    b.title = `Reserved for ${p.id} (${p.ambulance} on the way)`;
    return b;
  }
  function freeBed() {
    const b = document.createElement("div");
    b.className = "pb-bed";
    return b;
  }
  function unusedBed() {
    const b = document.createElement("div");
    b.className = "pb-bed na";
    return b;
  }
  function emptyHosp() { return { pts: [], asg: [], dlv: [], turn: [], pools: new Map() }; }

  // One pool's heading and bed cells: occupied (figure), reserved (dashed, tag colour), free, or unused (hatched).
  function poolBlock({ pool, occ, res }) {
    let el = poolEls.get(pool.space);
    if (!el) {
      el = document.createElement("div");
      el.className = "ph-pool";
      el.innerHTML = '<div class="ph-ph"></div><div class="ph-beds"></div>';
      poolEls.set(pool.space, el);
    }
    const cap = Number(pool.initial), pub = published(pool), pct = Math.round(100 * (C?.fraction ?? 0));
    const size = pool.space === "ANY" ? (limited(pool) ? `${cap} MCI beds` : "no bed limit in this scenario")
      : `${cap} available for the MCI` + (pub != null && pub !== "" ? ` (${pct}% of ${pub} published, rounded down)` : "");
    const who = !usable(pool) ? `not used: ${unusedWhy(pool)}` : pool.accepts ? `for ${tagsLong(pool)}` : "";
    el.firstChild.innerHTML = `<b>${esc(poolName(pool))}</b><span>${esc(who)}</span><span>${esc(size)}</span>`;
    const cells = occ.map(bedCell);
    if (limited(pool) && cap <= BED_CELLS_MAX) {
      if (usable(pool)) {
        for (const p of res) cells.push(ghostBed(p));
        for (let i = occ.length + res.length; i < cap; i++) cells.push(freeBed());
      } else for (let i = 0; i < cap; i++) cells.push(unusedBed());
    }
    el.lastChild.replaceChildren(...cells);
    return el;
  }
  function poolCounts({ pool, occ, res }) {
    const name = `<i>${esc(poolName(pool))}${pool.accepts?.length && pool.space !== "ANY" ? ` · ${esc(tagsShort(pool))}` : ""}</i>`;
    if (!usable(pool)) return `<div class="ph-pc">${name}<span>${esc(pool.initial)} not used in this scenario</span></div>`;
    if (!limited(pool)) return `<div class="ph-pc">${name}<span><b>${occ.length}</b> occupied</span><span><b>${res.length}</b> reserved</span><span>no bed limit</span></div>`;
    const free = Math.max(0, Number(pool.initial) - occ.length - res.length);
    return `<div class="ph-pc">${name}<span><b>${occ.length}</b> occupied</span><span><b>${res.length}</b> reserved</span>` +
      `<span><b>${free}</b> free of ${esc(pool.initial)}</span>` +
      (free === 0 ? `<span class="pb-hold">Full${pool.full_at != null ? ` since ${clock(pool.full_at)}` : ""}</span>` : "") + "</div>";
  }
  // Who this hospital receives, and in which kind of space.
  function serviceText(hid) {
    const pools = poolsOf(hid), use = pools.filter(usable), unused = pools.filter(p => !usable(p) && Number(p.initial) > 0);
    if (!C?.typed) {
      const acc = use.flatMap(p => p.accepts || []);
      return acc.length ? `Receives <b>${esc(acc.join(", "))}</b>. One bed pool for the MCI.` : "";
    }
    let txt = use.map(p => `<b>${esc(tagsLong(p))}</b> in ${p.space === "MONITORED" ? "monitored" : "non-monitored"} space`).join("; ");
    txt = txt ? `Receives ${txt}.` : "Receives no patients in this scenario.";
    if (C.services?.[hid] === "SHARED_ED_TRAUMA") {
      txt += " Shock Trauma receives RED and YELLOW and the general ED receives GREEN; both draw on this hospital's one count of spaces (provisional MHCC UMMC inventory).";
    }
    if (unused.length) txt += ` Its ${unused.map(p => `${p.initial} ${p.space === "MONITORED" ? "monitored" : "non-monitored"}`).join(" and ")} spaces are not used: ${esc(unusedWhy(unused[0]))}.`;
    return txt;
  }
  function renderHosp(t) {
    const H = hosp.get(hospId) || emptyHosp(), pools = poolsOf(hospId);
    const isOcc = p => p.delivered != null && p.delivered <= t + EPS;
    const per = pools.map(pool => {
      const pts = H.pts.filter(p => poolKey(p) === pool.space);
      return {
        pool,
        occ: pts.filter(isOcc).sort((a, b) => a.delivered - b.delivered || a.id.localeCompare(b.id)),
        res: pts.filter(p => p.assigned <= t + EPS && !isOcc(p)).sort((a, b) => a.assigned - b.assigned || a.id.localeCompare(b.id)),
      };
    });
    const occ = per.flatMap(x => x.occ);
    const res = per.flatMap(x => x.res).sort((a, b) => a.assigned - b.assigned || a.id.localeCompare(b.id));
    const sig = per.map(x => `${x.pool.space}:${x.occ.map(p => p.id).join(",")}|${x.res.map(p => p.id).join(",")}`).join(";");
    if (sig !== lastHSig) {
      flip(hnodes, prevHT != null && Math.abs(t - prevHT) < 6, () => {
        $("phWay").replaceChildren(...res.map(p => chip(hchips, hnodes, p, p.id)));
        $("phBeds").replaceChildren(...per.map(poolBlock));
      });
      dropDetached(hchips); dropDetached(beds);
      lastHSig = sig;
    }
    prevHT = t;
    for (const p of [...occ, ...res]) paint(figure(hnodes, p), stateAt(p, t), condition(p, t));
    let loading = 0;
    for (const p of res) {
      const s = stateAt(p, t), c = hchips.get(p.id);
      if (s.sub === "loading") loading++;
      c.classList.toggle("loading", s.sub === "loading");
      c.querySelector(".pb-ct > span").textContent = s.sub === "loading" ? "loading at the CCP" : `arrives ${clock(p.delivered ?? t)}`;
    }
    $("phWayN").textContent = res.length ? `${loading} loading at the CCP · ${res.length - loading} on the road` : "none right now";

    const turning = H.turn.filter(x => x.start <= t + EPS && t < x.free - EPS);
    const back = H.turn.filter(x => x.free <= t + EPS && t < x.back - EPS).length;
    const turnSig = turning.map(x => x.aid + x.start).join(",");
    if (turnSig !== lastTurnSig) {
      $("phTurn").innerHTML = turning.map(x => `<div class="ph-amb"><b>${esc(x.aid)}</b><span>brought ${esc(x.pid)} · free at ${clock(x.free)}</span></div>`).join("") ||
        '<span class="pb-hint">none right now</span>';
      lastTurnSig = turnSig;
    }
    $("phTurnN").textContent = back ? `${back} more driving back to the CCP` : "";

    const mix = TAGS.map(k => [k, occ.filter(p => at(p.tags, p.assigned)?.[1] === k).length]).filter(([, n]) => n);
    const big = per.some(x => limited(x.pool) && Number(x.pool.initial) > BED_CELLS_MAX);
    $("phBedsHint").textContent = (mix.length ? `occupied by tag at dispatch: ${mix.map(([k, n]) => `${k} ${n}`).join(" · ")}` : "") +
      (big ? `${mix.length ? " · " : ""}only occupied beds are drawn` : "");
    $("phCounts").innerHTML = per.map(poolCounts).join("") + `<span><b>${turning.length}</b> ambulances in turnover</span>`;
    if (chartFor !== hospId) drawCharts(hospId);
    for (const c of chartCursors) { const x = c._x(t); c.setAttribute("x1", x); c.setAttribute("x2", x); }
  }

  // Beds in use (reserved + occupied) and occupied over the whole run, one chart per usable pool.
  function drawCharts(hid) {
    chartFor = hid;
    chartCursors = [];
    const box = $("phChart"), H = hosp.get(hid) || emptyHosp();
    const pools = poolsOf(hid).filter(p => usable(p) && Number(p.initial) !== 0);
    box.replaceChildren();
    for (const pool of pools) {
      const data = H.pools.get(pool.space) || { asg: [], dlv: [] };
      if (pools.length > 1 || pool.space !== "ANY") {
        const lab = document.createElement("div");
        lab.className = "ph-chartlab";
        lab.textContent = `${poolName(pool)} · ${tagsLong(pool)}`;
        box.appendChild(lab);
      }
      chartCursors.push(drawChart(box, hid, pool, data, pools.length > 1 ? 96 : 120));
    }
    if (!pools.length) box.innerHTML = '<p class="pb-hint">No patient may be sent here in this scenario.</p>';
    $("phLegend").innerHTML = '<span><i class="ph-k use"></i>beds in use</span><span><i class="ph-k res"></i>reserved (patient on the way)</span><span><i class="ph-k occ"></i>occupied</span>' +
      (pools.some(limited) ? '<span><i class="ph-k cap"></i>capacity</span>' : "") + '<span><i class="ph-k now"></i>now</span>';
  }
  function drawChart(box, hid, pool, H, Ht) {
    const cap = Number(pool.initial), lim = limited(pool);
    const end = Math.max(1, Number(run()?.playback_end_min ?? run()?.makespan_min) || 1);
    const W = 700, pad = { l: 34, r: 92, t: 10, b: 22 };
    const yMax = Math.max(1, lim ? cap : H.asg.length);
    const xOf = v => pad.l + (W - pad.l - pad.r) * Math.min(v, end) / end, yOf = v => Ht - pad.b - (Ht - pad.t - pad.b) * v / yMax;
    const step = times => {
      let d = `M${xOf(0)},${yOf(0)}`;
      times.forEach((tt, i) => { d += `H${xOf(tt).toFixed(1)}V${yOf(i + 1).toFixed(1)}`; });
      return d + `H${xOf(end)}`;
    };
    const ns = "http://www.w3.org/2000/svg";
    const el = (parent, tag, attrs, text) => {
      const e = document.createElementNS(ns, tag);
      for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
      if (text != null) e.textContent = text;
      parent.appendChild(e);
      return e;
    };
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", `0 0 ${W} ${Ht}`);
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", `${poolName(pool)} in use over time at ${hospital(hid).full}`);
    for (const v of [0, yMax]) {
      el(svg, "line", { x1: pad.l, x2: W - pad.r, y1: yOf(v), y2: yOf(v), class: "ph-grid" });
      el(svg, "text", { x: pad.l - 5, y: yOf(v) + 3, "text-anchor": "end" }, String(v));
    }
    el(svg, "text", { x: xOf(0), y: Ht - 6, "text-anchor": "middle" }, "0");
    el(svg, "text", { x: xOf(end / 2), y: Ht - 6, "text-anchor": "middle" }, `${Math.round(end / 2)}`);
    el(svg, "text", { x: xOf(end), y: Ht - 6, "text-anchor": "end" }, `${Math.round(end)} min`);
    el(svg, "path", { d: `${step(H.asg)}V${yOf(0)}H${xOf(0)}Z`, class: "ph-res" });
    el(svg, "path", { d: `${step(H.dlv)}V${yOf(0)}H${xOf(0)}Z`, class: "ph-occ" });
    el(svg, "path", { d: step(H.asg), class: "ph-use" });
    const labels = [{ y: yOf(H.asg.length), text: `in use ${H.asg.length}` }, { y: yOf(H.dlv.length), text: `occupied ${H.dlv.length}` }];
    if (lim) {
      el(svg, "line", { x1: pad.l, x2: W - pad.r, y1: yOf(cap), y2: yOf(cap), class: "ph-cap" });
      labels.push({ y: yOf(cap), text: `capacity ${cap}` });
    }
    labels.sort((a, b) => a.y - b.y);
    for (let i = 1; i < labels.length; i++) labels[i].y = Math.max(labels[i].y, labels[i - 1].y + 11);
    for (const l of labels) el(svg, "text", { x: W - pad.r + 6, y: l.y + 3, class: "ph-lab" }, l.text);
    const cursor = el(svg, "line", { y1: pad.t, y2: Ht - pad.b, class: "ph-now" });
    cursor._x = xOf;
    const hit = el(svg, "rect", { x: pad.l, y: 0, width: W - pad.l - pad.r, height: Ht, fill: "transparent" });
    hit.addEventListener("mousemove", e => {
      const r = svg.getBoundingClientRect(), x = (e.clientX - r.left) * W / r.width;
      const tt = Math.max(0, Math.min(end, (x - pad.l) / (W - pad.l - pad.r) * end));
      const use = countUpTo(H.asg, tt), oc = countUpTo(H.dlv, tt);
      tip._id = null;
      tip.innerHTML = `<b>${clock(tt)} · ${esc(poolName(pool).toLowerCase())}</b>${oc} occupied · ${use - oc} reserved${lim ? ` · ${cap - use} free` : ""}`;
      tip.hidden = false;
      const R = root.getBoundingClientRect();
      tip.style.left = `${Math.min(e.clientX - R.left + root.scrollLeft + 10, root.clientWidth - tip.offsetWidth - 6)}px`;
      tip.style.top = `${r.top - R.top + root.scrollTop - tip.offsetHeight - 4}px`;
    });
    hit.addEventListener("mouseleave", () => { tip.hidden = true; });
    box.appendChild(svg);
    return cursor;
  }

  // ---------------- render + tooltips ----------------
  function render(t) {
    lastT = t;
    if (!D) return;
    updatePins(t);
    if (!visible) return;
    $("pbClock").textContent = clock(t);
    if (view === "ccp") renderCcp(t); else renderHosp(t);
    if (!tip.hidden && tip._id) showTip((view === "ccp" ? nodes : hnodes).get(tip._id));
  }

  // Condition from minute 0 to t, over the GREEN / YELLOW / RED bands of the display scale.
  function spark(p, t) {
    const W = 220, H = 42, end = Math.max(t, 1), xs = v => (W * v / end).toFixed(1), ys = h => (H - H * h / 100).toFixed(1);
    const pts = p.health.filter(([tt]) => tt <= t).map(([tt, h]) => `${xs(tt)},${ys(h)}`);
    pts.push(`${xs(t)},${ys(condition(p, t))}`);
    const band = (y, c) => `<rect x="0" y="${y}" width="${W}" height="${H / 3}" fill="var(--tri-${c})" opacity=".3"/>`;
    return `<svg class="pb-spark" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}">${band(0, "green")}${band(H / 3, "yellow")}${band(2 * H / 3, "red")}` +
      `<polyline points="${pts.join(" ")}" fill="none" stroke="var(--ink)" stroke-width="1.6" stroke-linejoin="round"/>` +
      `<circle cx="${xs(t)}" cy="${ys(condition(p, t))}" r="2.6" fill="var(--ink)"/></svg>` +
      `<div class="pb-spark-cap"><span>0:00</span><span>condition so far</span><span>${clock(t)}</span></div>`;
  }
  function showTip(n) {
    const p = byId.get(n?.dataset.id);
    if (!p || !n.isConnected) { tip.hidden = true; return; }
    const t = lastT, s = stateAt(p, t), h = condition(p, t), H = hospital(p.hospital);
    const tagTxt = s.tag ? `tag ${s.tag}` : "no tag yet";
    const lines = [`<b>${esc(p.id)} · condition ${Math.round(h)}</b>`,
      `True stage ${s.stage} · ${tagTxt}${s.zone === "ccp" && s.tag && s.tag !== "BLACK" && s.tag !== s.stage ? " (behind until the next reassessment)" : ""}`];
    if (s.zone === "ccp" && s.group === "UNTRIAGED") lines.push(s.triaging ? "Being triaged now" : "Waiting for initial triage; the model starts deterioration at assessment");
    else if (s.zone === "ccp" && s.group === "EXPECTANT") lines.push("Tagged BLACK: expectant, not transported. The model has no death process.");
    else if (s.zone === "ccp") {
      lines.push(`Triaged ${clock(p.triage_done)} · waiting ${mins(t - p.triage_done)}`);
      if (noBedAt(s.tag, t)) lines.push(`No ${needOf(s.tag)} left: cannot be dispatched`);
      if (s.stab) lines.push("Being stabilised: condition falls more slowly");
    } else if (s.zone === "amb" && s.sub === "loading") lines.push(`Loading into ${esc(p.ambulance)} for ${esc(H.full)}`, "Deterioration stops once loading starts (model rule)");
    else if (s.zone === "amb") lines.push(`In ${esc(p.ambulance)} to ${esc(H.full)}, arrives ${clock(p.delivered)}`);
    else if (s.zone === "hosp") lines.push(`Delivered to ${esc(H.full)} at ${clock(p.delivered)} by ${esc(p.ambulance)}` +
      (p.space ? ` · ${p.space === "MONITORED" ? "monitored" : "non-monitored"} space` : ""),
      `Waited ${mins(p.assigned - p.triage_done)} from triage to dispatch`);
    tip.innerHTML = lines.join("<br>") + spark(p, t);
    tip._id = p.id;
    tip.hidden = false;
    const r = n.getBoundingClientRect(), R = root.getBoundingClientRect();
    const left = Math.min(Math.max(6, r.left - R.left + root.scrollLeft - tip.offsetWidth / 2 + r.width / 2), root.clientWidth - tip.offsetWidth - 6);
    let top = r.top - R.top + root.scrollTop - tip.offsetHeight - 6;
    if (top < root.scrollTop) top = r.bottom - R.top + root.scrollTop + 6;
    tip.style.left = `${left}px`; tip.style.top = `${top}px`;
  }

  // ---------------- map markers ----------------
  function ccpLatLng() {
    const r = (run()?.routes || []).find(x => x.purpose === "MCI_TO_HOSPITAL" && x.coordinates?.length);
    if (r) return r.coordinates[0];
    return typeof pickup !== "undefined" ? pickup.getLatLng() : null;
  }
  function placeMarkers() {
    if (ccpMarker) { ccpMarker.remove(); ccpMarker = null; }
    for (const m of hospPins.values()) m.remove();
    hospPins.clear();
    if (!D || typeof map === "undefined") return;
    const ll = ccpLatLng();
    if (ll) {
      ccpMarker = L.marker(ll, {
        icon: L.divIcon({ className: "", iconSize: [78, 24], iconAnchor: [39, 46], html: '<div class="ccp-pin">CCP <b>0</b></div>' }),
        zIndexOffset: 900, keyboard: false,
      }).bindTooltip("Casualty collection point: click to see every patient", { direction: "top", offset: [0, -44] }).addTo(map);
      ccpMarker.on("click", open);
    }
    for (const hid of allHosp) {
      const h = hospitalRow(hid);
      const lat = Number(h?.ambulance_entrance_lat || h?.latitude), lon = Number(h?.ambulance_entrance_lon || h?.longitude);
      if (!Number.isFinite(lat) || !Number.isFinite(lon) || !lat || !lon) continue;
      const m = L.marker([lat, lon], {
        icon: L.divIcon({ className: "hp-icon", iconSize: [150, 22], iconAnchor: [75, 38], html: '<div class="hosp-pin-wrap"><div class="hosp-pin"><i>H</i><div class="hp-t"></div></div></div>' }),
        zIndexOffset: 850, keyboard: false,
      }).bindTooltip(`${esc(hospital(hid).full)}: ${C?.typed ? "ED spaces in use / available (R/Y = monitored, for RED and YELLOW; G = non-monitored, for GREEN)" : "beds in use"}. Click for this hospital's board`,
        { direction: "top", offset: [0, -36] }).addTo(map);
      m.on("click", () => openHospital(hid));
      hospPins.set(hid, m);
    }
  }

  // ---------------- public API ----------------
  function readHospitals(d) {
    hosp.clear();
    const ensure = hid => { if (!hosp.has(hid)) hosp.set(hid, emptyHosp()); return hosp.get(hid); };
    for (const p of D.patients) {
      if (!p.hospital || p.assigned == null) continue;
      const H = ensure(p.hospital), k = poolKey(p);
      if (!H.pools.has(k)) H.pools.set(k, { asg: [], dlv: [] });
      const P = H.pools.get(k);
      H.pts.push(p); H.asg.push(p.assigned); P.asg.push(p.assigned);
      if (p.delivered != null) { H.dlv.push(p.delivered); P.dlv.push(p.delivered); }
    }
    const byTime = (a, b) => a - b;
    for (const H of hosp.values()) {
      H.asg.sort(byTime); H.dlv.sort(byTime);
      for (const P of H.pools.values()) { P.asg.sort(byTime); P.dlv.sort(byTime); }
    }
    // Turnover: from delivery to TURNOVER_COMPLETE, then the drive back until AMBULANCE_RETURNED.
    const openTurn = {};
    for (const e of [...(d.events || [])].sort((a, b) => a.time_min - b.time_min)) {
      const t = Number(e.time_min), aid = e.ambulance_id;
      if (e.event === "PATIENT_DELIVERED" && aid) openTurn[aid] = { aid, pid: e.patient_id, hid: e.hospital_id, start: t, free: Infinity, back: Infinity };
      else if (e.event === "TURNOVER_COMPLETE" && openTurn[aid]) openTurn[aid].free = t;
      else if (e.event === "AMBULANCE_RETURNED" && openTurn[aid]) { openTurn[aid].back = t; ensure(openTurn[aid].hid).turn.push(openTurn[aid]); delete openTurn[aid]; }
    }
    for (const x of Object.values(openTurn)) ensure(x.hid).turn.push(x);
    const firstIn = new Map();
    for (const p of D.patients) if (p.hospital && p.delivered != null) firstIn.set(p.hospital, Math.min(firstIn.get(p.hospital) ?? Infinity, p.delivered));
    hospOrder = [...firstIn.keys()].sort((a, b) => firstIn.get(a) - firstIn.get(b));
    const known = new Set([...Object.keys(d.hospital_capacity_final || {}), ...(C?.pools || []).map(p => p.hospital_id), ...hosp.keys()]);
    allHosp = [...hospOrder, ...[...known].filter(h => !firstIn.has(h)).sort()];
    $("pbHospSel").innerHTML = allHosp.map(h => {
      const info = hospital(h);
      return `<option value="${esc(h)}">${esc(info.short)}${info.level && info.level !== "NONE" ? ` · ${esc(info.level)}` : ""}</option>`;
    }).join("");
  }
  function load(d) {
    const board = d?.mode === "dynamic" ? d.patient_board : null;
    D = board && !board.error && Array.isArray(board.patients) ? board : null;
    C = D && d.capacity && !d.capacity.error ? d.capacity : null;
    if (!root) build();
    for (const m of [nodes, chips, hospBoxes, hnodes, hchips, beds, poolEls]) m.clear();
    lastSig = ""; lastHSig = ""; lastTurnSig = null; prevT = null; prevHT = null; chartFor = null; chartCursors = [];
    root.querySelectorAll(".pb-figs, .pb-chips, .pb-hosps, #phBeds, #phTurn, #phChart").forEach(x => x.replaceChildren());
    for (const id of ["openBoard", "openHospBoard"]) {
      const btn = $(id);
      if (btn) { btn.disabled = !D; btn.title = board?.error || ""; }
    }
    if (!D) { close(); placeMarkers(); return; }
    byId = new Map(D.patients.map(p => [p.id, p]));
    holds = [];
    let start = null;
    for (const e of [...(d.events || [])].sort((a, b) => a.time_min - b.time_min)) {
      if (e.event === "GREEN_HOLD_ACTIVATED") start = Number(e.time_min);
      else if (e.event === "GREEN_HOLD_RELEASED" && start != null) { holds.push([start, Number(e.time_min)]); start = null; }
    }
    if (start != null) holds.push([start, Infinity]);
    readHospitals(d);
    pageCcp.querySelector(".pb-hosps").replaceChildren(...hospOrder.map(hospBox));
    hospId = hospOrder[0] || allHosp[0] || null;
    const c = D.replay_check || {};
    $("pbFoot").textContent =
      "Condition is a display scale, not a clinical score: 100 at the start of GREEN, 67 at YELLOW, 33 at RED, 0 at BLACK. " +
      "It replays the simulator's hidden deterioration: it starts at initial triage, falls more slowly while a provider stabilises the patient, " +
      "and stops once loading starts. BLACK means expectant in this model, not death. " +
      `Replay check ${c.status || "?"}: ${c.replayed_stage_changes ?? "?"} of ${c.logged_stage_changes ?? "?"} logged stage changes reproduced` +
      `${c.care_minutes_match ? ", care minutes match" : ""}.` + (C?.typed
        ? ` Beds are ED treatment spaces: ${Math.round(100 * (C.fraction ?? 0))}% of each hospital's published monitored and non-monitored spaces` +
          " (MHCC FY2025 Table 13), rounded down separately. RED and YELLOW need a monitored space at a trauma center; GREEN need a non-monitored space; spaces are never released."
        : "");
    $("phRule").textContent = C?.typed
      ? "A space is reserved when Gurobi assigns the patient and becomes occupied when the ambulance arrives. RED and YELLOW need a monitored space; GREEN need a non-monitored space and never use monitored space. The model has no discharge, so spaces are not released during the incident."
      : "A bed is reserved when Gurobi assigns the patient and becomes occupied when the ambulance arrives. The model has no discharge, so beds are not released during the incident.";
    placeMarkers();
    lastT = 0;
    render(0);
  }
  function show(which) {
    view = which;
    root.hidden = false; visible = true; tip.hidden = true;
    pageCcp.hidden = which !== "ccp";
    pageHosp.hidden = which !== "hosp";
    root.classList.toggle("is-hosp", which === "hosp");
    $("pbToCcp").classList.toggle("on", which === "ccp");
    const title = $("pbTitle");
    if (which === "ccp") { title.textContent = "Casualty collection point"; title.title = ""; }
    else {
      const info = hospital(hospId);
      title.textContent = info.short + (info.level && info.level !== "NONE" ? ` · trauma ${info.level}` : " · non-trauma");
      title.title = info.full;
      $("pbHospSel").value = hospId;
      $("phService").innerHTML = serviceText(hospId);
    }
    root.scrollTop = 0;
    render(lastT);
  }
  function open() {
    if (!D) return false;
    lastSig = ""; prevT = null;
    show("ccp");
    return true;
  }
  function openHospital(hid) {
    if (!D) return false;
    const id = hid && allHosp.includes(hid) ? hid : hospId || allHosp[0];
    if (!id) return false;
    if (id !== hospId) {
      for (const m of [hnodes, hchips, beds, poolEls]) m.clear();
      $("phBeds").replaceChildren(); $("phWay").replaceChildren();
      chartFor = null;
    }
    hospId = id; lastHSig = ""; lastTurnSig = null; prevHT = null;
    show("hosp");
    return true;
  }
  function close() {
    visible = false;
    if (root) { root.hidden = true; tip.hidden = true; }
  }
  window.simBoard = { load, render: t => render(t), open, openHospital, close, isOpen: () => visible };
})();
