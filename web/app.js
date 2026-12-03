/* SortDock — refined client app (vanilla JS, native <dialog>, inline SVG icons) */
const $ = id => document.getElementById(id);
const fmt = n => Math.round(n || 0).toLocaleString("en-US");
const fmtSize = b => {
  if (b >= 1e9) return (b / 1e9).toFixed(2) + " GB";
  if (b >= 1e6) return (b / 1e6).toFixed(1) + " MB";
  if (b >= 1e3) return Math.round(b / 1e3) + " KB";
  return (b || 0) + " B";
};

const ICONS = {
  folder: '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  sparkles: '<path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"/>',
  sliders: '<line x1="21" x2="14" y1="4" y2="4"/><line x1="10" x2="3" y1="4" y2="4"/><line x1="21" x2="12" y1="12" y2="12"/><line x1="8" x2="3" y1="12" y2="12"/><line x1="21" x2="16" y1="20" y2="20"/><line x1="12" x2="3" y1="20" y2="20"/><line x1="14" x2="14" y1="2" y2="6"/><line x1="8" x2="8" y1="10" y2="14"/><line x1="16" x2="16" y1="18" y2="22"/>',
  undo: '<path d="M3 7v6h6"/><path d="M21 17a9 9 0 0 0-9-9 9 9 0 0 0-6 2.3L3 13"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/>',
  moon: '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
  help: '<circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><path d="M12 17h.01"/>',
  refresh: '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
  external: '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
  grid: '<rect width="7" height="7" x="3" y="3" rx="1"/><rect width="7" height="7" x="14" y="3" rx="1"/><rect width="7" height="7" x="14" y="14" rx="1"/><rect width="7" height="7" x="3" y="14" rx="1"/>',
  list: '<line x1="8" x2="21" y1="6" y2="6"/><line x1="8" x2="21" y1="12" y2="12"/><line x1="8" x2="21" y1="18" y2="18"/><line x1="3" x2="3.01" y1="6" y2="6"/><line x1="3" x2="3.01" y1="12" y2="12"/><line x1="3" x2="3.01" y1="18" y2="18"/>',
  eye: '<path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"/><circle cx="12" cy="12" r="3"/>',
  file: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/>',
  image: '<rect width="18" height="18" x="3" y="3" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"/>',
  archive: '<rect width="20" height="5" x="2" y="3" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/><path d="M10 12h4"/>',
  film: '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M7 3v18"/><path d="M17 3v18"/><path d="M3 12h18"/>',
  music: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
  code: '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
  briefcase: '<rect width="20" height="14" x="2" y="7" rx="2"/><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>',
  grad: '<path d="M21.42 10.922a1 1 0 0 0-.019-1.838L12.83 5.18a2 2 0 0 0-1.66 0L2.6 9.08a1 1 0 0 0 0 1.832l8.57 3.908a2 2 0 0 0 1.66 0z"/><path d="M22 10v6"/><path d="M6 12.5V16a6 3 0 0 0 12 0v-3.5"/>',
  wallet: '<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/>',
  shield: '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>',
  trash: '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>',
  drive: '<line x1="22" x2="2" y1="12" y2="12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/><line x1="6" x2="6.01" y1="16" y2="16"/><line x1="10" x2="10.01" y1="16" y2="16"/>',
};
const fmtEta = sec => {
  if (sec == null || !isFinite(sec)) return "Calculating time...";
  if (sec < 1) return "< 1s left";
  if (sec < 60) return `~${Math.ceil(sec)}s left`;
  const m = Math.floor(sec / 60), s = Math.round(sec % 60);
  return `~${m}m ${s}s left`;
};
const svg = n => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round">${ICONS[n] || ICONS.folder}</svg>`;
const paintIcons = (root = document) => root.querySelectorAll("[data-icon]").forEach(e => { e.innerHTML = svg(e.dataset.icon); });

const CAT_ICON = {
  "Academic": "grad",
  "Career": "briefcase",
  "Finance": "wallet",
  "Personal & Legal": "shield",
  "Dev & Data": "code",
  "Images": "image",
  "Software & Archives": "archive",
  "Media": "film",
  "Documents": "file",
  "Review & Cleanup": "trash",
};
const IMG_EXTS = new Set([".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".bmp"]);

let S = { items: [], rules: { rules: [] }, history: [], ollama: { available: false, models: [] }, summary: {}, existing_folders: [] };
let viewMode = "folders"; // "folders" | "files"
let filter = { mode: "all", category: null, subcategory: null };
const selectedIds = new Set();
let pollTimer = null;

function toast(msg) {
  const t = $("toast");
  t.textContent = msg;
  t.classList.add("on");
  clearTimeout(t._tid);
  t._tid = setTimeout(() => t.classList.remove("on"), 3400);
}

async function api(url, body) {
  const opts = body
    ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }
    : { cache: "no-store" };
  const r = await fetch(url, opts);
  const j = await r.json();
  if (!r.ok || j.error) {
    toast(j.error || "Request failed");
    throw new Error(j.error || "Request failed");
  }
  return j;
}

/* Theme */
function setTheme(t) {
  document.documentElement.dataset.theme = t;
  $("btnTheme").innerHTML = svg(t === "dark" ? "sun" : "moon");
  try { localStorage.setItem("sortdock-theme", t); } catch {}
}
setTheme(localStorage.getItem("sortdock-theme") || "light");
$("btnTheme").onclick = () => setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");

/* Status pill */
function setStatus(kind, text) {
  $("statusDot").className = "dot" + (kind ? " " + kind : "");
  $("statusText").textContent = text;
}

/* Buckets for destination dropdowns */
function allBuckets() {
  const map = new Map();
  const add = (cat, sub) => {
    if (!map.has(cat)) map.set(cat, []);
    if (!map.get(cat).includes(sub)) map.get(cat).push(sub);
  };
  for (const r of (S.rules.rules || [])) add(r.category, r.subcategory);
  add("Images", "Photo & Image Folders");
  add("Documents", "Document Folders");
  add("Review & Cleanup", "Duplicates");
  add("Review & Cleanup", "Empty Folders");
  add("Review & Cleanup", "Uncategorized");
  return map;
}

function buildSelectOptions(selectEl, currentCat, currentSub) {
  selectEl.innerHTML = "";
  for (const [cat, subs] of allBuckets()) {
    const grp = document.createElement("optgroup");
    grp.label = cat;
    for (const sub of subs) {
      const opt = document.createElement("option");
      opt.value = `${cat}|||${sub}`;
      opt.textContent = sub;
      if (cat === currentCat && sub === currentSub) opt.selected = true;
      grp.appendChild(opt);
    }
    selectEl.appendChild(grp);
  }
}

/* View switching */
function setView(mode) {
  viewMode = mode;
  $("tabFolders").setAttribute("aria-pressed", String(mode === "folders"));
  $("tabFiles").setAttribute("aria-pressed", String(mode === "files"));
  $("cardsView").hidden = mode !== "folders";
  $("filesView").hidden = mode !== "files";
  renderHeaderAndKPIs();
  if (mode === "files") {
    renderSidebar();
    renderTable();
  } else {
    renderFolderCards();
  }
  window.scrollTo({ top: 0, behavior: "instant" });
}

function openFilterInFiles(nextFilter) {
  filter = nextFilter;
  selectedIds.clear();
  setView("files");
}

/* Filtering & sorting */
function visibleItems() {
  const q = ($("searchInput").value || "").trim().toLowerCase();
  const list = (S.items || []).filter(it => {
    if (filter.mode === "low" && (it.confidence !== "low" || it.dupe_of)) return false;
    if (filter.mode === "folders_only" && !it.is_dir) return false;
    if (filter.mode === "dupes" && !it.dupe_of) return false;
    if (filter.mode === "installers" && it.subcategory !== "Installers & Apps") return false;
    if (filter.mode === "secrets" && it.subcategory !== "Secrets & Keys") return false;
    if (filter.mode === "skipped" && it.enabled) return false;
    if (filter.mode === "cat" && it.category !== filter.category) return false;
    if (filter.mode === "sub" && (it.category !== filter.category || it.subcategory !== filter.subcategory)) return false;
    if (q) {
      const hay = `${it.name} ${it.category} ${it.subcategory} ${it.reason} ${it.snippet || ""}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  const sort = $("sortSelect").value;
  const rank = { low: 0, medium: 1, high: 2 };
  list.sort((a, b) => {
    if (sort === "size") return b.size - a.size;
    if (sort === "conf") return (rank[a.confidence] ?? 1) - (rank[b.confidence] ?? 1) || a.name.localeCompare(b.name);
    if (sort === "cat") return `${a.category}/${a.subcategory}`.localeCompare(`${b.category}/${b.subcategory}`) || a.name.localeCompare(b.name);
    return a.name.localeCompare(b.name);
  });
  return list;
}

/* Render top bar & KPIs */
function syncDockHeight() {
  const dock = $("stickyDock");
  if (dock) document.documentElement.style.setProperty("--dock-h", dock.offsetHeight + "px");
}
if (typeof ResizeObserver !== "undefined" && $("stickyDock")) {
  new ResizeObserver(syncDockHeight).observe($("stickyDock"));
}

function renderHeaderAndKPIs() {
  const scanned = Boolean(S.scanned_at);
  $("welcomeView").hidden = scanned;
  $("pinnedSummary").hidden = !scanned;
  $("mainView").hidden = !scanned;
  syncDockHeight();

  const s = S.summary || {};
  const activeRuns = (S.history || []).filter(h => !h.undone).length;
  $("undoBadge").hidden = activeRuns === 0;
  $("undoBadge").textContent = activeRuns;

  const ol = S.ollama || {};
  $("ollamaLabel").textContent = ol.available ? `Local AI (${ol.models.length})` : "Local AI";

  if (!scanned) {
    setStatus(activeRuns ? "done" : "", activeRuns ? "Sorted · Undo available" : "Ready to scan");
    $("btnApply").hidden = true;
    return;
  }

  $("btnApply").hidden = false;
  $("btnApply").disabled = !(s.enabled_files > 0);
  const fItems = s.folder_items_count || 0;
  const itemWord = fItems ? "items" : "files";
  $("applyLabel").textContent = s.enabled_files > 0 ? `Sort ${fmt(s.enabled_files)} ${itemWord}` : "Nothing selected";
  setStatus("preview", `Preview only · ${fmt(s.enabled_files || 0)} ready to sort`);

  $("kFiles").textContent = fmt(s.total_files);
  const looseCnt = Math.max(0, (s.total_files || 0) - fItems);
  $("kFolders").textContent = fItems
    ? `${fmt(looseCnt)} files · ${fmt(fItems)} folders included`
    : `${s.existing_folders_count || 0} existing folders untouched`;
  $("kSize").textContent = fmtSize(s.total_bytes);
  $("kEnabled").textContent = `${fmt(s.enabled_files)} included · ${fmt((s.total_files || 0) - (s.enabled_files || 0))} skipped`;
  $("kDupes").textContent = fmt(s.dupe_count);
  $("kDupeSize").textContent = `${fmtSize(s.dupe_bytes)} reclaimable`;
  $("kInst").textContent = fmt(s.installer_count);
  $("kInstSize").textContent = `${fmtSize(s.installer_bytes)} in installers`;
  $("kLow").textContent = fmt(s.low_conf_count);
  $("kSecrets").textContent = `${s.secrets_count || 0} secrets & keys protected`;

  document.querySelectorAll(".kpi[data-kpi]").forEach(el => {
    el.classList.toggle("active", viewMode === "files" && filter.mode === el.dataset.kpi && el.dataset.kpi !== "all");
  });
}

/* Group items by Category -> Subcategory */
function groupByCategory() {
  const cats = new Map();
  for (const it of (S.items || [])) {
    if (!cats.has(it.category)) cats.set(it.category, { count: 0, bytes: 0, subs: new Map() });
    const c = cats.get(it.category);
    c.count++; c.bytes += it.size;
    if (!c.subs.has(it.subcategory)) c.subs.set(it.subcategory, { count: 0, bytes: 0 });
    const sub = c.subs.get(it.subcategory);
    sub.count++; sub.bytes += it.size;
  }
  return [...cats.entries()].sort((a, b) => b[1].count - a[1].count);
}

/* Render Folder Cards View */
function renderFolderCards() {
  const s = S.summary || {};
  const pills = $("overviewPills");
  pills.innerHTML = "";
  const shortcuts = [
    { label: "Subfolders", count: s.folder_items_count || 0, mode: "folders_only" },
    { label: "Worth checking", count: s.low_conf_count || 0, mode: "low" },
    { label: "Duplicates", count: s.dupe_count || 0, mode: "dupes" },
    { label: "Installers", count: s.installer_count || 0, mode: "installers" },
    { label: "Secrets & Keys", count: s.secrets_count || 0, mode: "secrets" },
  ];
  for (const sc of shortcuts) {
    if (!sc.count) continue;
    const b = document.createElement("button");
    b.className = "qpill";
    b.innerHTML = `<span>${sc.label}</span><span class="num">${sc.count}</span>`;
    b.onclick = () => openFilterInFiles({ mode: sc.mode, category: null, subcategory: null });
    pills.appendChild(b);
  }

  const grid = $("folderGrid");
  grid.innerHTML = "";
  const grouped = groupByCategory();
  if (!grouped.length) {
    grid.innerHTML = `<div class="muted" style="padding:24px">No loose files found in this folder — your Downloads look spotless!</div>`;
    return;
  }

  for (const [cat, info] of grouped) {
    const card = document.createElement("article");
    card.className = "cat-card";
    card.dataset.cat = cat;

    const head = document.createElement("button");
    head.className = "cat-card-head";
    head.innerHTML = `
      <span class="cat-title-wrap">
        <span class="cat-icon">${svg(CAT_ICON[cat] || "folder")}</span>
        <span class="cat-title"></span>
      </span>
      <span class="cat-meta num">${info.count} · ${fmtSize(info.bytes)}</span>`;
    head.querySelector(".cat-title").textContent = cat;
    head.onclick = () => openFilterInFiles({ mode: "cat", category: cat, subcategory: null });

    const list = document.createElement("div");
    list.className = "sub-list";
    for (const [sub, sinfo] of [...info.subs.entries()].sort((a, b) => b[1].count - a[1].count)) {
      const row = document.createElement("button");
      row.className = "sub-row";
      row.innerHTML = `<span class="sub-name"></span><span class="sub-count num">${sinfo.count} · ${fmtSize(sinfo.bytes)}</span>`;
      row.querySelector(".sub-name").textContent = sub;
      row.onclick = () => openFilterInFiles({ mode: "sub", category: cat, subcategory: sub });
      list.appendChild(row);
    }

    card.append(head, list);
    grid.appendChild(card);
  }
}

/* Render Sidebar (Files view) */
function renderSidebar() {
  const items = S.items || [];
  const quick = [
    { mode: "all", label: S.include_folders ? "All files & folders" : "All loose files", count: items.length },
    ...(S.include_folders ? [{ mode: "folders_only", label: "Subfolders only", count: items.filter(i => i.is_dir).length }] : []),
    { mode: "low", label: "Worth checking", count: items.filter(i => i.confidence === "low" && !i.dupe_of).length },
    { mode: "dupes", label: "Duplicates", count: items.filter(i => i.dupe_of).length },
    { mode: "installers", label: "Installers & Apps", count: items.filter(i => i.subcategory === "Installers & Apps").length },
    { mode: "secrets", label: "Secrets & Keys", count: items.filter(i => i.subcategory === "Secrets & Keys").length },
    { mode: "skipped", label: "Skipped from sort", count: items.filter(i => !i.enabled).length },
  ];
  const qEl = $("quickFilters");
  qEl.innerHTML = "";
  for (const q of quick) {
    const b = document.createElement("button");
    b.className = "nav-item" + (filter.mode === q.mode ? " active" : "");
    b.innerHTML = `<span>${q.label}</span><span class="num">${q.count}</span>`;
    b.onclick = () => { filter = { mode: q.mode, category: null, subcategory: null }; selectedIds.clear(); renderSidebar(); renderTable(); };
    qEl.appendChild(b);
  }

  const tEl = $("categoryTree");
  tEl.innerHTML = "";
  for (const [cat, info] of groupByCategory()) {
    const cb = document.createElement("button");
    cb.className = "nav-item group" + (filter.mode === "cat" && filter.category === cat ? " active" : "");
    cb.innerHTML = `<span></span><span class="num">${info.count}</span>`;
    cb.firstChild.textContent = cat;
    cb.onclick = () => { filter = { mode: "cat", category: cat, subcategory: null }; selectedIds.clear(); renderSidebar(); renderTable(); };
    tEl.appendChild(cb);

    for (const [sub, sinfo] of [...info.subs.entries()].sort((a, b) => b[1].count - a[1].count)) {
      const sb = document.createElement("button");
      sb.className = "nav-item sub" + (filter.mode === "sub" && filter.category === cat && filter.subcategory === sub ? " active" : "");
      sb.innerHTML = `<span></span><span class="num">${sinfo.count}</span>`;
      sb.firstChild.textContent = sub;
      sb.onclick = () => { filter = { mode: "sub", category: cat, subcategory: sub }; selectedIds.clear(); renderSidebar(); renderTable(); };
      tEl.appendChild(sb);
    }
  }
}

/* Selection Bar */
function updateSelectionBar() {
  const count = selectedIds.size;
  $("selectionBar").hidden = count === 0;
  $("selCount").textContent = fmt(count);
  const shown = visibleItems();
  $("chkAll").checked = shown.length > 0 && shown.every(i => selectedIds.has(i.id));
  $("chkAll").indeterminate = count > 0 && !$("chkAll").checked;
}

function statusMeta(it) {
  if (!it.enabled) return ["skip", "Skipped"];
  if (it.confidence === "high") return ["high", "Matched"];
  if (it.confidence === "medium") return ["medium", "By type"];
  return ["low", "Check this"];
}

/* Render File Table */
function renderTable() {
  const rows = visibleItems();
  $("resultCount").textContent = `${fmt(rows.length)} file${rows.length === 1 ? "" : "s"}`;
  const tbody = $("fileRows");
  if (!rows.length) {
    tbody.innerHTML = `<tr><td colspan="6" class="empty-cell">No files match this filter.</td></tr>`;
    updateSelectionBar();
    return;
  }

  const frag = document.createDocumentFragment();
  for (const it of rows) {
    const tr = document.createElement("tr");
    if (!it.enabled) tr.className = "skipped";

    const tdChk = document.createElement("td");
    const chk = document.createElement("input");
    chk.type = "checkbox";
    chk.checked = selectedIds.has(it.id);
    chk.onchange = () => {
      if (chk.checked) selectedIds.add(it.id); else selectedIds.delete(it.id);
      updateSelectionBar();
    };
    tdChk.appendChild(chk);

    const tdFile = document.createElement("td");
    const cell = document.createElement("div");
    cell.className = "file-cell";
    const isImg = !it.is_dir && IMG_EXTS.has(it.ext);
    if (isImg) {
      const img = document.createElement("img");
      img.className = "file-thumb";
      img.src = `/api/preview?id=${it.id}`;
      img.loading = "lazy";
      img.alt = "";
      img.onclick = () => showPreviewModal(it);
      cell.appendChild(img);
    } else {
      const box = document.createElement("span");
      box.className = "file-icon-box" + (it.is_dir ? " is-folder" : "");
      box.innerHTML = svg(it.is_dir ? "folder" : (CAT_ICON[it.category] || "file"));
      cell.appendChild(box);
    }

    const info = document.createElement("div");
    const nameBtn = document.createElement("button");
    nameBtn.className = "fname-btn";
    nameBtn.textContent = it.name;
    nameBtn.onclick = () => showPreviewModal(it);
    const dims = it.meta && it.meta.width ? ` · ${it.meta.width}×${it.meta.height}` : "";
    const meta = document.createElement("div");
    meta.className = "fmeta";
    if (it.is_dir) {
      const cnt = it.meta && it.meta.item_count != null ? `${it.meta.item_count}${it.meta.capped ? "+" : ""} files` : "folder";
      meta.innerHTML = `<span class="ext-tag folder-tag">FOLDER</span><span class="num">${cnt} · ${fmtSize(it.size)}</span>`;
    } else {
      meta.innerHTML = `<span class="ext-tag">${it.ext || "file"}</span><span class="num">${fmtSize(it.size)}${dims}</span>`;
    }
    info.append(nameBtn, meta);
    cell.appendChild(info);
    tdFile.appendChild(cell);

    const tdDest = document.createElement("td");
    const sel = document.createElement("select");
    sel.className = "select-ctrl dest-select";
    sel.setAttribute("aria-label", `Planned folder for ${it.name}`);
    buildSelectOptions(sel, it.category, it.subcategory);
    sel.onchange = async () => {
      const [category, subcategory] = sel.value.split("|||");
      it.category = category; it.subcategory = subcategory;
      it.reason = "Manually assigned"; it.confidence = "high"; it.enabled = true;
      const res = await api("/api/override", { id: it.id, category, subcategory, enabled: true });
      S.summary = res.summary;
      renderHeaderAndKPIs(); renderSidebar(); renderTable();
      toast(`Plan updated: ${it.name} → ${category}\\${subcategory}`);
    };
    tdDest.appendChild(sel);

    const tdWhy = document.createElement("td");
    const rSpan = document.createElement("span");
    rSpan.className = "reason-text";
    rSpan.textContent = it.reason;
    tdWhy.appendChild(rSpan);
    if (it.has_snippet || isImg) {
      const prevBtn = document.createElement("button");
      prevBtn.className = "inline-link";
      prevBtn.textContent = isImg ? "View image" : "Preview text";
      prevBtn.onclick = () => showPreviewModal(it);
      tdWhy.appendChild(prevBtn);
    }

    const tdStatus = document.createElement("td");
    const [sCls, sLbl] = statusMeta(it);
    tdStatus.innerHTML = `<span class="status-tag ${sCls}">${sLbl}</span>`;

    const tdAct = document.createElement("td");
    const acts = document.createElement("div");
    acts.className = "act-group";
    const toggleBtn = document.createElement("button");
    toggleBtn.className = "btn icon-sm";
    toggleBtn.type = "button";
    toggleBtn.title = it.enabled ? "Skip this file (leave where it is)" : "Include this file in sort";
    toggleBtn.innerHTML = svg(it.enabled ? "x" : "check");
    toggleBtn.onclick = async () => {
      try {
        const nextVal = !it.enabled;
        const res = await api("/api/override", { id: it.id, enabled: nextVal });
        it.enabled = nextVal;
        S.summary = res.summary;
        renderHeaderAndKPIs(); renderSidebar(); renderTable();
        toast(nextVal ? `Included: ${it.name}` : `Skipped: ${it.name}`);
      } catch {}
    };
    const openBtn = document.createElement("button");
    openBtn.className = "btn icon-sm";
    openBtn.type = "button";
    openBtn.title = "Open file";
    openBtn.innerHTML = svg("eye");
    openBtn.onclick = async () => {
      try { await api("/api/open", { path: it.path, reveal: false }); } catch {}
    };

    const revBtn = document.createElement("button");
    revBtn.className = "btn icon-sm";
    revBtn.type = "button";
    revBtn.title = "Show in Windows Explorer";
    revBtn.innerHTML = svg("external");
    revBtn.onclick = async () => {
      try { await api("/api/open", { path: it.path, reveal: true }); } catch {}
    };

    acts.append(toggleBtn, openBtn, revBtn);
    tdAct.appendChild(acts);

    tr.append(tdChk, tdFile, tdDest, tdWhy, tdStatus, tdAct);
    frag.appendChild(tr);
  }
  tbody.innerHTML = "";
  tbody.appendChild(frag);
  updateSelectionBar();
}

/* Native <dialog> helper */
const dlg = $("modalDialog");
const pickerDlg = $("pickerDialog");
dlg.addEventListener("click", e => { if (e.target === dlg) dlg.close(); });
pickerDlg.addEventListener("click", e => { if (e.target === pickerDlg) pickerDlg.close(); });

async function openFolderPicker({ title = "Choose folder", startPath = "", allowCreate = false, onSelect }) {
  let currentPath = startPath || "__THIS_PC__";
  let isRoot = false;
  let lastData = null;

  pickerDlg.className = "modal-dialog wide";
  pickerDlg.innerHTML = "";

  const inner = document.createElement("div");
  inner.className = "modal-inner";
  const head = document.createElement("div");
  head.className = "modal-head";
  const h2 = document.createElement("h2");
  h2.textContent = title;
  const closeBtn = mkBtn("", "icon-sm ghost", () => pickerDlg.close());
  closeBtn.innerHTML = svg("x");
  head.append(h2, closeBtn);

  const body = document.createElement("div");
  body.className = "modal-body";
  const shell = document.createElement("div");
  shell.className = "picker-shell";
  const rail = document.createElement("div");
  rail.className = "picker-rail";
  const main = document.createElement("div");
  main.className = "picker-main";

  const crumbsEl = document.createElement("div");
  crumbsEl.className = "picker-crumbs";

  const bar = document.createElement("div");
  bar.className = "picker-bar";
  const upBtn = mkBtn("Up", "small", () => { if (lastData && lastData.parent) loadDir(lastData.parent); });
  const pathIn = document.createElement("input");
  pathIn.type = "text";
  pathIn.placeholder = "Type any Windows path (e.g. D:\\Projects) or browse This PC...";
  const goBtn = mkBtn("Go", "small", () => loadDir(pathIn.value.trim() || "__THIS_PC__"));
  pathIn.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); loadDir(pathIn.value.trim() || "__THIS_PC__"); } };
  bar.append(upBtn, pathIn, goBtn);

  const listEl = document.createElement("div");
  listEl.className = "picker-list";
  main.append(crumbsEl, bar, listEl);
  shell.append(rail, main);
  body.append(shell);

  const foot = document.createElement("div");
  foot.className = "modal-foot";

  const newFolderBtn = mkBtn("+ New folder", "", async () => {
    if (isRoot) return toast("Open a drive or folder first before creating a new folder.");
    const name = prompt("Create new folder inside:\n" + currentPath);
    if (!name || !name.trim()) return;
    try {
      const res = await api("/api/mkdir", { path: currentPath, name: name.trim() });
      await loadDir(res.path);
      toast(`Created folder "${name.trim()}"`);
    } catch {}
  });
  if (allowCreate) foot.append(newFolderBtn);

  const nativeBtn = mkBtn("Windows Dialog", "ghost", async () => {
    try {
      const res = await api("/api/pick", { prompt: title });
      if (res.path) { pickerDlg.close(); if (onSelect) onSelect(res.path); }
    } catch {}
  });
  const selectBtn = mkBtn("Select this folder", "primary", () => {
    const picked = isRoot ? "" : (pathIn.value.trim() || currentPath);
    if (!picked || picked === "__THIS_PC__") return toast("Open a drive or folder first.");
    pickerDlg.close();
    if (onSelect) onSelect(picked);
  });

  foot.append(nativeBtn, mkBtn("Cancel", "", () => pickerDlg.close()), selectBtn);
  inner.append(head, body, foot);
  pickerDlg.append(inner);
  pickerDlg.showModal();

  async function loadDir(p) {
    try {
      const data = await api(`/api/browse?path=${encodeURIComponent(p || "__THIS_PC__")}`);
      lastData = data;
      currentPath = data.path;
      isRoot = Boolean(data.is_root);
      pathIn.value = isRoot ? "" : data.path;
      upBtn.disabled = !data.parent;
      selectBtn.disabled = isRoot;
      if (allowCreate) newFolderBtn.disabled = isRoot;

      rail.innerHTML = "";
      for (const q of data.quick) {
        const qb = document.createElement("button");
        qb.type = "button";
        qb.className = "picker-rail-btn" + (q.path.toLowerCase() === currentPath.toLowerCase() ? " active" : "");
        qb.innerHTML = `${svg(q.icon || "folder")}<span></span>`;
        qb.querySelector("span").textContent = q.name;
        qb.onclick = () => loadDir(q.path);
        rail.appendChild(qb);
      }

      crumbsEl.innerHTML = "";
      (data.breadcrumbs || []).forEach((c, idx) => {
        if (idx > 0) crumbsEl.append(document.createTextNode("›"));
        const cb = document.createElement("button");
        cb.type = "button";
        cb.className = "crumb-btn";
        cb.textContent = c.name;
        cb.onclick = () => loadDir(c.path);
        crumbsEl.appendChild(cb);
      });

      listEl.innerHTML = "";
      if (!data.folders.length) {
        listEl.innerHTML = `<div class="muted" style="padding:20px;text-align:center">No subfolders here — click <b>Select this folder</b> below.</div>`;
        return;
      }
      for (const f of data.folders) {
        const row = document.createElement("button");
        row.type = "button";
        row.className = "picker-row";
        const meta = f.is_drive && f.total_gb ? `${f.free_gb} GB free of ${f.total_gb} GB` : "";
        row.innerHTML = `<span class="picker-row-l">${svg(f.is_drive ? "drive" : "folder")}<span></span></span><span class="picker-row-meta num"></span>`;
        row.querySelector(".picker-row-l span").textContent = f.name;
        row.querySelector(".picker-row-meta").textContent = meta;
        row.onclick = () => loadDir(f.path);
        listEl.appendChild(row);
      }
    } catch {}
  }
  await loadDir(currentPath);
}

function openModal(title, bodyEl, footerBtns = [], wide = false) {
  dlg.className = "modal-dialog" + (wide ? " wide" : "");
  dlg.innerHTML = "";
  const inner = document.createElement("div");
  inner.className = "modal-inner";
  const head = document.createElement("div");
  head.className = "modal-head";
  const h2 = document.createElement("h2");
  h2.textContent = title;
  const closeBtn = mkBtn("", "icon-sm ghost", () => dlg.close());
  closeBtn.innerHTML = svg("x");
  closeBtn.setAttribute("aria-label", "Close");
  head.append(h2, closeBtn);

  const body = document.createElement("div");
  body.className = "modal-body";
  body.append(bodyEl);

  const foot = document.createElement("div");
  foot.className = "modal-foot";
  for (const b of footerBtns) foot.append(b);

  inner.append(head, body, foot);
  dlg.append(inner);
  dlg.showModal();
}

function mkBtn(label, cls, onclick) {
  const b = document.createElement("button");
  b.className = "btn " + (cls || "");
  b.textContent = label;
  b.onclick = onclick;
  return b;
}

/* Modals */
function showPreviewModal(it) {
  const box = document.createElement("div");
  const isImg = IMG_EXTS.has(it.ext);
  if (isImg) {
    const img = document.createElement("img");
    img.className = "preview-img";
    img.src = `/api/preview?id=${it.id}`;
    img.alt = it.name;
    box.appendChild(img);
  }
  const meta = document.createElement("p");
  meta.style.marginTop = "0";
  meta.innerHTML = `<strong>Planned folder:</strong> ${it.category} \\ ${it.subcategory}<br><strong>Why:</strong> ${it.reason}<br><strong>Size:</strong> ${fmtSize(it.size)}`;
  box.appendChild(meta);

  if (it.snippet) {
    const pre = document.createElement("pre");
    pre.className = "code-box";
    pre.textContent = it.snippet;
    box.appendChild(pre);
  } else if (!isImg) {
    const p = document.createElement("p");
    p.className = "muted";
    p.textContent = "Binary file (no readable text preview). Click 'Open file' to open it with your default Windows app.";
    box.appendChild(p);
  }

  openModal(it.name, box, [
    mkBtn("Open file", "", () => api("/api/open", { path: it.path, reveal: false })),
    mkBtn("Show in Explorer", "", () => api("/api/open", { path: it.path, reveal: true })),
    mkBtn("Close", "primary", () => dlg.close()),
  ]);
}

function showApplyModal() {
  const enabled = S.items.filter(i => i.enabled);
  const skipped = S.items.length - enabled.length;
  const folders = new Set(enabled.map(i => `${i.category}\\${i.subcategory}`));
  const currentDest = ($("destInput").value || S.dest_folder || S.folder || "").trim();
  const box = document.createElement("div");
  box.innerHTML = `
    <p style="margin-top:0">Move <strong>${fmt(enabled.length)} files</strong> into <strong>${folders.size} organized subfolders</strong>:</p>
    <div class="folder-picker-box" style="margin:12px 0">
      <label for="modalDestInput">Destination folder path</label>
      <div class="folder-input-row">
        <input id="modalDestInput" type="text">
        <button class="btn small" id="modalPickDest" type="button">Browse</button>
      </div>
      <div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap">
        <button class="btn small ghost" id="presetSame" type="button">Same as source folder</button>
        <button class="btn small ghost" id="presetSub" type="button">New subfolder (Organized)</button>
      </div>
    </div>
    <ul class="guide-list" style="margin-top:12px">
      <li><strong>Safe &amp; reversible</strong><span>A complete move log is saved automatically — click <b>Undo</b> in the top bar anytime to put every file right back.</span></li>
      <li><strong>Untouched items</strong><span>${fmt(skipped)} skipped files and all ${fmt((S.existing_folders || []).length)} existing folders will not be moved. Existing files are never overwritten.</span></li>
    </ul>`;
  const mInput = box.querySelector("#modalDestInput");
  mInput.value = currentDest;
  box.querySelector("#modalPickDest").onclick = () => {
    openFolderPicker({
      title: "Choose destination folder",
      startPath: mInput.value.trim() || S.folder,
      allowCreate: true,
      onSelect: path => { mInput.value = path; $("destInput").value = path; },
    });
  };
  box.querySelector("#presetSame").onclick = () => { mInput.value = S.folder; };
  box.querySelector("#presetSub").onclick = () => { mInput.value = S.folder.replace(/[\\/]+$/, "") + "\\Organized"; };

  openModal("Confirm sorting into folders", box, [
    mkBtn("Cancel", "", () => dlg.close()),
    mkBtn(`Sort ${fmt(enabled.length)} files`, "primary", async () => {
      const dest_folder = mInput.value.trim() || S.folder;
      $("destInput").value = dest_folder;
      dlg.close();
      try {
        await api("/api/apply", { dest_folder });
        startJobPoll();
      } catch {}
    }),
  ]);
}

function showApplyResultModal(res) {
  const box = document.createElement("div");
  box.innerHTML = `
    <p style="margin-top:0"><strong>${fmt(res.moved_count)} files</strong> were cleanly organized into folders in <strong>${res.elapsed_sec}s</strong>.</p>
    <pre class="code-box">${res.dest_folder}</pre>
    <ul class="guide-list" style="margin-top:12px">
      <li><strong>Zero files deleted</strong><span>${fmt(res.moved_count)} moved · ${fmt(res.skipped_count)} skipped · ${fmt(res.error_count)} errors · 0 deleted.</span></li>
      <li><strong>Saved in Undo History</strong><span>You can click <b>Undo</b> in the top bar anytime to restore every file to its exact original spot.</span></li>
    </ul>`;
  if (res.errors && res.errors.length) {
    const pre = document.createElement("pre");
    pre.className = "code-box";
    pre.textContent = "Could not move (likely open in another app):\n" + res.errors.map(e => `- ${e.name}: ${e.error}`).join("\n");
    box.appendChild(pre);
  }
  openModal("Sorting complete", box, [
    mkBtn("Open sorted folder", "", () => api("/api/open", { path: res.dest_folder, reveal: false })),
    mkBtn("Undo this sort", "danger", async () => {
      dlg.close();
      try {
        await api("/api/undo", { run_id: res.run_id });
        startJobPoll();
      } catch {}
    }),
    mkBtn("Done", "primary", () => dlg.close()),
  ]);
}

function showHistoryModal() {
  const box = document.createElement("div");
  const hist = S.history || [];
  if (!hist.length) {
    box.innerHTML = `<p class="muted" style="margin:0">No sorts have been run yet. Once you click <b>Sort files</b>, each run is saved permanently here so you can undo it in one click.</p>`;
  } else {
    for (const h of hist) {
      const row = document.createElement("div");
      row.className = "hist-item";
      const destLine = h.dest_folder && h.dest_folder !== h.root_folder ? `${h.root_folder} → ${h.dest_folder}` : h.root_folder;
      row.innerHTML = `<div><strong>${h.timestamp.replace("T", " ")}</strong> · ${fmt(h.moved_count)} files moved<div class="muted" style="font-size:11.5px"></div></div>`;
      row.querySelector(".muted").textContent = destLine;
      if (h.undone) {
        const tag = document.createElement("span");
        tag.className = "status-tag medium";
        tag.textContent = "Undone";
        row.append(tag);
      } else {
        row.append(mkBtn("Undo this sort", "danger small", async () => {
          dlg.close();
          try {
            await api("/api/undo", { run_id: h.run_id });
            startJobPoll();
          } catch {}
        }));
      }
      box.append(row);
    }
  }
  openModal("Undo history", box, [mkBtn("Close", "primary", () => dlg.close())]);
}

function showOllamaModal() {
  const ol = S.ollama || {};
  const box = document.createElement("div");
  if (!ol.available || !ol.models.length) {
    box.innerHTML = `
      <p style="margin-top:0"><strong>Local AI (Ollama) is optional and currently offline</strong> (<code>${ol.url || "http://127.0.0.1:11434"}</code>).</p>
      <p class="muted">The organizer already inspects PDFs, DOCX, PPTX, ZIPs, and images offline without Ollama. To enable local AI for ambiguous files later:</p>
      <pre class="code-box">1. Install Ollama (free): https://ollama.com/download
2. Pull a fast model:     ollama pull qwen2.5:3b
3. Click "Check again" below.</pre>`;
    openModal("Local AI (Ollama)", box, [
      mkBtn("Check again", "", async () => { S.ollama = await api("/api/ollama"); renderHeaderAndKPIs(); showOllamaModal(); }),
      mkBtn("Close", "primary", () => dlg.close()),
    ]);
    return;
  }
  const lowCount = S.items.filter(i => i.confidence === "low" && !i.dupe_of).length;
  box.innerHTML = `
    <p style="margin-top:0">Ollama is running on your PC. Pick a local model to classify uncertain files from their filename and extracted text:</p>
    <label style="display:block;margin:12px 0">Model: <select id="olModel" class="select-ctrl" style="margin-left:8px"></select></label>
    <label style="display:flex;align-items:center;gap:8px;margin-top:10px"><input type="checkbox" id="olLowOnly" checked> Only classify "Worth checking" files (${lowCount} files)</label>`;
  const sel = box.querySelector("#olModel");
  for (const m of ol.models) { const o = document.createElement("option"); o.value = o.textContent = m; sel.append(o); }
  openModal("Classify with Local AI (Ollama)", box, [
    mkBtn("Cancel", "", () => dlg.close()),
    mkBtn("Run Local AI", "primary", async () => {
      const model = sel.value;
      const only_low = box.querySelector("#olLowOnly").checked;
      dlg.close();
      await api("/api/ollama/classify", { model, only_low });
      startJobPoll();
    }),
  ]);
}

function showRulesModal() {
  const draft = JSON.parse(JSON.stringify(S.rules));
  const box = document.createElement("div");
  const note = document.createElement("p");
  note.className = "muted";
  note.style.marginTop = "0";
  note.textContent = "Rules run top-to-bottom. Edit keywords or extensions and save to re-classify instantly without moving anything.";
  const head = document.createElement("div");
  head.className = "rule-row";
  head.style.cssText = "font-weight:600;font-size:11px;color:var(--muted);text-transform:uppercase;";
  head.innerHTML = `<span>Category</span><span>Subcategory</span><span>Filename Keywords</span><span>Extensions</span><span></span>`;
  const list = document.createElement("div");
  box.append(note, head, list);

  function render() {
    list.innerHTML = "";
    draft.rules.forEach((r, idx) => {
      const row = document.createElement("div");
      row.className = "rule-row";
      const iCat = document.createElement("input"); iCat.value = r.category; iCat.oninput = () => r.category = iCat.value;
      const iSub = document.createElement("input"); iSub.value = r.subcategory; iSub.oninput = () => r.subcategory = iSub.value;
      const iKw = document.createElement("input"); iKw.value = (r.filename_keywords || []).join(", ");
      iKw.oninput = () => r.filename_keywords = iKw.value.split(",").map(x => x.trim()).filter(Boolean);
      const extKey = r.dedicated_extensions ? "dedicated_extensions" : (r.allowed_extensions ? "allowed_extensions" : "extensions");
      const iExt = document.createElement("input"); iExt.value = (r[extKey] || []).join(", ");
      iExt.oninput = () => r[extKey] = iExt.value.split(",").map(x => x.trim()).filter(Boolean);
      const del = mkBtn("", "icon-sm ghost", () => { draft.rules.splice(idx, 1); render(); });
      del.innerHTML = svg("x");
      row.append(iCat, iSub, iKw, iExt, del);
      list.append(row);
    });
  }
  render();
  openModal("Folder classification rules", box, [
    mkBtn("+ Add rule", "", () => {
      draft.rules.unshift({ id: "custom_" + Date.now(), category: "Custom", subcategory: "New Folder", priority: 99, filename_keywords: [], extensions: [] });
      render();
    }),
    mkBtn("Cancel", "", () => dlg.close()),
    mkBtn("Save & re-classify", "primary", async () => {
      draft.rules.forEach((r, i) => r.priority = 100 - i);
      await api("/api/rules", { rules: draft });
      toast("Rules saved — preview updated!");
      dlg.close();
      await refreshState();
    }),
  ], true);
}

function showGuideModal() {
  const box = document.createElement("div");
  box.innerHTML = `
    <ul class="guide-list">
      <li><strong>Preview mode (nothing moves automatically)</strong><span>Scanning and changing folder dropdowns only edits your <b>preview plan</b>. Nothing on disk changes until you click <b>Sort files</b> in the top right and confirm.</span></li>
      <li><strong>Folders view vs. All Files view</strong><span>Use <b>Folders</b> to see the big picture as clean category cards. Click any card to inspect its files, view image/PDF previews, or change a file's destination.</span></li>
      <li><strong>Reassigning multiple files at once</strong><span>In <b>All Files</b>, check any rows to open the selection bar — you can change their planned folder or skip them from sorting.</span></li>
      <li><strong>Skipping individual files</strong><span>Click the <b>✕</b> button on any row to skip that file (it stays untouched in Downloads).</span></li>
      <li><strong>1-Click Undo</strong><span>Every sort saves a move log. Open <b>Undo</b> in the top bar anytime to put every moved file back where it started.</span></li>
    </ul>`;
  openModal("Quick guide", box, [mkBtn("Got it", "primary", () => dlg.close())]);
}

/* Polling & Actions */
async function refreshState() {
  const prevBulk = $("bulkTarget").value;
  S = await api("/api/state");
  $("folderInput").value = S.folder || "";
  $("welcomeFolder").value = S.folder || "";
  $("destInput").value = S.dest_folder || S.folder || "";
  $("chkIncludeFolders").checked = Boolean(S.include_folders);
  $("welcomeIncludeFolders").checked = Boolean(S.include_folders);
  const [bCat, bSub] = prevBulk ? prevBulk.split("|||") : ["Academic", "Lab Records & Reports"];
  buildSelectOptions($("bulkTarget"), bCat, bSub);
  renderHeaderAndKPIs();
  if (S.scanned_at) {
    if (viewMode === "folders") renderFolderCards();
    else { renderSidebar(); renderTable(); }
  }
  if (S.job && S.job.running) startJobPoll();
}

function startJobPoll() {
  $("progressBanner").hidden = false;
  clearInterval(pollTimer);
  const poll = async () => {
    let j;
    try { j = (await api("/api/job")).job; } catch { return; }
    const kindLabel = { scan: "Scanning files", apply: "Moving files into folders", undo: "Restoring files", ollama: "Classifying with Ollama" }[j.kind] || "Working";
    setStatus("busy", kindLabel + "...");
    $("progressText").textContent = j.message || kindLabel + "...";
    $("progressFile").textContent = j.current_file ? `Current: ${j.current_file}` : "";
    $("progressCount").textContent = j.total ? `${fmt(j.done)} / ${fmt(j.total)} · ${fmt(j.remaining)} left` : "";
    $("progressEta").textContent = j.running ? fmtEta(j.eta_sec) : "";
    const pct = j.total ? Math.min(100, Math.round((j.done / j.total) * 100)) : 12;
    $("progressPct").textContent = pct + "%";
    $("progressFill").style.width = pct + "%";

    if (!j.running) {
      clearInterval(pollTimer);
      $("progressBanner").hidden = true;
      selectedIds.clear();
      await refreshState();
      if (j.error) {
        toast(j.error);
      } else if (j.result && j.result.kind === "apply") {
        toast(j.message);
        showApplyResultModal(j.result);
      } else {
        toast(j.message || "Done!");
      }
    }
  };
  poll();
  pollTimer = setInterval(poll, 220);
}

async function startScan(customFolder, customIncludeFolders) {
  const folder = (customFolder ?? $("folderInput").value ?? $("welcomeFolder").value).trim();
  const include_folders = customIncludeFolders !== undefined ? customIncludeFolders : $("chkIncludeFolders").checked;
  $("folderInput").value = folder;
  $("welcomeFolder").value = folder;
  $("chkIncludeFolders").checked = include_folders;
  $("welcomeIncludeFolders").checked = include_folders;
  await api("/api/scan", { folder, include_folders });
  startJobPoll();
}

/* Event bindings */
paintIcons();

$("btnWelcomePick").onclick = () => {
  openFolderPicker({
    title: "Choose folder to organize",
    startPath: $("welcomeFolder").value.trim() || S.folder,
    onSelect: path => { $("welcomeFolder").value = path; $("folderInput").value = path; },
  });
};
$("btnWelcomeScan").onclick = () => startScan($("welcomeFolder").value, $("welcomeIncludeFolders").checked);
$("welcomeFolder").onkeydown = e => { if (e.key === "Enter") startScan($("welcomeFolder").value, $("welcomeIncludeFolders").checked); };
$("chkIncludeFolders").onchange = () => startScan($("folderInput").value, $("chkIncludeFolders").checked);
$("welcomeIncludeFolders").onchange = () => { $("chkIncludeFolders").checked = $("welcomeIncludeFolders").checked; };
$("folderInput").onkeydown = e => { if (e.key === "Enter") startScan($("folderInput").value); };
$("btnPick").onclick = () => {
  openFolderPicker({
    title: "Choose source folder to organize",
    startPath: $("folderInput").value.trim() || S.folder,
    onSelect: path => startScan(path),
  });
};
$("btnScan").onclick = () => startScan($("folderInput").value);
$("btnOpenRoot").onclick = () => api("/api/open", { path: S.folder, reveal: false });

async function updateDestFolder(path) {
  const res = await api("/api/dest", { dest_folder: path });
  S.dest_folder = res.dest_folder;
  $("destInput").value = res.dest_folder;
  toast(`Destination set to ${res.dest_folder}`);
}
$("btnPickDest").onclick = () => {
  openFolderPicker({
    title: "Choose destination folder",
    startPath: $("destInput").value.trim() || S.folder,
    allowCreate: true,
    onSelect: path => updateDestFolder(path),
  });
};
$("destInput").onchange = () => updateDestFolder($("destInput").value.trim());
$("destInput").onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); updateDestFolder($("destInput").value.trim()); } };
$("btnResetDest").onclick = () => updateDestFolder("");

$("tabFolders").onclick = () => setView("folders");
$("tabFiles").onclick = () => setView("files");

document.querySelectorAll(".kpi[data-kpi]").forEach(btn => {
  btn.onclick = () => openFilterInFiles({ mode: btn.dataset.kpi, category: null, subcategory: null });
});

$("btnApply").onclick = showApplyModal;
$("btnHistory").onclick = showHistoryModal;
$("btnOllama").onclick = showOllamaModal;
$("btnRules").onclick = showRulesModal;
$("btnHelp").onclick = showGuideModal;

$("searchInput").oninput = () => { selectedIds.clear(); renderTable(); };
$("sortSelect").onchange = renderTable;

$("chkAll").onchange = () => {
  const shown = visibleItems();
  if ($("chkAll").checked) shown.forEach(i => selectedIds.add(i.id));
  else shown.forEach(i => selectedIds.delete(i.id));
  renderTable();
};
$("btnClearSel").onclick = () => { selectedIds.clear(); renderTable(); };
$("btnBulkAssign").onclick = async () => {
  const ids = [...selectedIds];
  if (!ids.length) return toast("Select at least one file first.");
  const [category, subcategory] = $("bulkTarget").value.split("|||");
  try {
    const res = await api("/api/override", { ids, category, subcategory, enabled: true });
    for (const it of S.items) {
      if (selectedIds.has(it.id)) {
        it.category = category; it.subcategory = subcategory;
        it.reason = "Manually assigned"; it.confidence = "high"; it.enabled = true;
      }
    }
    S.summary = res.summary;
    selectedIds.clear();
    renderHeaderAndKPIs(); renderSidebar(); renderTable();
    toast(`Updated plan for ${ids.length} file${ids.length === 1 ? "" : "s"} → ${category}\\${subcategory}`);
  } catch {}
};
$("btnBulkSkip").onclick = async () => {
  const ids = [...selectedIds];
  if (!ids.length) return toast("Select at least one file first.");
  try {
    const res = await api("/api/override", { ids, enabled: false });
    S.items.forEach(i => { if (selectedIds.has(i.id)) i.enabled = false; });
    S.summary = res.summary; selectedIds.clear();
    renderHeaderAndKPIs(); renderSidebar(); renderTable();
    toast(`Skipped ${ids.length} file${ids.length === 1 ? "" : "s"} — they will stay untouched.`);
  } catch {}
};
$("btnBulkInclude").onclick = async () => {
  const ids = [...selectedIds];
  if (!ids.length) return toast("Select at least one file first.");
  try {
    const res = await api("/api/override", { ids, enabled: true });
    S.items.forEach(i => { if (selectedIds.has(i.id)) i.enabled = true; });
    S.summary = res.summary; selectedIds.clear();
    renderHeaderAndKPIs(); renderSidebar(); renderTable();
    toast(`Included ${ids.length} file${ids.length === 1 ? "" : "s"} in the sort plan.`);
  } catch {}
};

/* Keyboard shortcut: / to search */
addEventListener("keydown", e => {
  if (e.key === "/" && !e.target.matches("input, textarea, select") && !dlg.open && viewMode === "files") {
    e.preventDefault();
    $("searchInput").focus();
  }
});

refreshState();
