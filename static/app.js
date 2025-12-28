// static/app.js

const state = {
  table_key: "Unified dataset",
  limit: 25,
  offset: 0,
  q: "",
  ym: "",
  booking_status: "",
  price_min: "",
  price_max: "",
  segment: ""
};

const els = {
  tableKey:   document.getElementById("table_key"),
  q:          document.getElementById("q"),
  ym:         document.getElementById("ym"),
  bs:         document.getElementById("booking_status"),
  pmin:       document.getElementById("price_min"),
  pmax:       document.getElementById("price_max"),
  seg:        document.getElementById("segment"),
  btnApply:   document.getElementById("btnApply"),
  btnClear:   document.getElementById("btnClear"),
  prev:       document.getElementById("prev"),
  next:       document.getElementById("next"),
  page:       document.getElementById("page"),
  pageSize:   document.getElementById("pageSize"),
  total:      document.getElementById("total"),
  btnExport:  document.getElementById("btnExport"),
  thead:      document.querySelector("#grid thead"),
  tbody:      document.querySelector("#grid tbody"),
  avgPrice:   document.getElementById("avg_price"),
};

/* -------- Pretty labels + optional per-column formatters -------- */

const LABELS = {
  arrival_year:            "Arrival Year",
  arrival_month_num:       "Arrival Month",
  market_segment_type:     "Market Segment",
  avg_price_per_room:      "Avg Price / Room",
  stays_in_week_nights:    "Week Nights",
  stays_in_weekend_nights: "Weekend Nights",
  booking_status_int:      "Booking Status",
  year_month:              "Date",
};

const FORMAT = {
  avg_price_per_room: v => (v == null ? "" : `$${Number(v).toFixed(2)}`),
  stays_in_week_nights: v => (v == null ? "" : String(Math.trunc(v))),
  stays_in_weekend_nights: v => (v == null ? "" : String(Math.trunc(v))),
  booking_status_int: v => (v === 1 ? "Canceled" : v === 0 ? "Not Canceled" : ""),
  arrival_month_num: v => (v == null ? "" : String(v).padStart(2, "0")),
  year_month: v => {
    if (!v) return "";
    let d = new Date(v);
    // If only "YYYY-MM", synthesize day 01
    if (isNaN(d) && /^\d{4}-\d{2}$/.test(String(v))) {
      d = new Date(String(v) + "-01T00:00:00Z");
    }
    if (!isNaN(d)) {
      // "Wed, 01 Jul 2015"
      return d.toLocaleDateString("en-GB", {
        weekday: "short",
        day: "2-digit",
        month: "short",
        year: "numeric"
      });
    }
    // Fallback: try to extract YYYY-MM
    const s = String(v);
    const m = s.match(/^(\d{4})-(\d{2})/);
    if (m) {
      const fallback = new Date(`${m[1]}-${m[2]}-01T00:00:00Z`);
      return fallback.toLocaleDateString("en-GB", {
        weekday: "short",
        day: "2-digit",
        month: "short",
        year: "numeric"
      });
    }
    return s;
  },
  market_segment_type: v => (v ?? ""),
  arrival_year: v => (v ?? ""),
};

// Custom display order per table (optional)
const DISPLAY_ORDER = {
  "clean_hotel_booking": [
    "arrival_year","arrival_month_num","market_segment_type",
    "avg_price_per_room","stays_in_week_nights","stays_in_weekend_nights",
    "booking_status_int"
  ],
  "clean_customer_reservations": [
    "arrival_year","arrival_month_num","market_segment_type",
    "avg_price_per_room","stays_in_week_nights","stays_in_weekend_nights",
    "booking_status_int"
  ],
  "unified_reservations": [
    "arrival_year","arrival_month_num","market_segment_type",
    "avg_price_per_room","stays_in_week_nights","stays_in_weekend_nights",
    "booking_status_int","year_month"
  ]
};

/* ------------------- Query helpers ------------------- */

function params() {
  const p = new URLSearchParams();
  p.set("table_key", state.table_key);
  p.set("limit", state.limit);
  p.set("offset", state.offset);
  if (state.q) p.set("q", state.q);
  if (state.ym) p.set("ym", state.ym);
  if (state.booking_status !== "") p.set("booking_status", state.booking_status);
  if (state.price_min !== "") p.set("price_min", state.price_min);
  if (state.price_max !== "") p.set("price_max", state.price_max);
  if (state.segment) p.set("segment", state.segment);
  return p.toString();
}

/* ------------------- Dynamic segment list ------------------- */

async function loadSegments() {
  els.seg.innerHTML = `<option value="">All</option>`;
  try {
    const res = await fetch(`/api/segments?table_key=${encodeURIComponent(state.table_key)}`);
    const data = await res.json(); // {segments: [...]}
    for (const s of data.segments || []) {
      const opt = document.createElement("option");
      opt.value = s;
      opt.textContent = s;
      els.seg.appendChild(opt);
    }
    if (state.segment) els.seg.value = state.segment;
  } catch (e) {
    // silent fail to keep UI responsive
    console.error("Failed to load segments", e);
  }
}

/* ------------------- Table load/render + KPI ------------------- */

async function load() {
  try {
    const res = await fetch(`/api/data?${params()}`);
    const data = await res.json();
    renderTable(data);

    // Set KPI from /api/data response
    if (data && typeof data.avg_price === "number") {
      els.avgPrice.textContent = `Avg price: $${data.avg_price.toFixed(2)}`;
    } else {
      els.avgPrice.textContent = "";
    }
  } catch (e) {
    console.error("Failed to load data", e);
  }
}

function getDisplayColumns(apiColumns, tableName) {
  const desired = DISPLAY_ORDER[tableName] || apiColumns;
  const set = new Set(apiColumns);
  return desired.filter(c => set.has(c));
}

function renderTable(data) {
  els.total.textContent = data.total;
  els.page.textContent  = (Math.floor(state.offset / state.limit) + 1).toString();

  const cols = getDisplayColumns(data.columns, data.table);

  // headers
  els.thead.innerHTML = "";
  const trh = document.createElement("tr");
  for (const key of cols) {
    const th = document.createElement("th");
    th.textContent = LABELS[key] || key;
    trh.appendChild(th);
  }
  els.thead.appendChild(trh);

  // rows
  els.tbody.innerHTML = "";
  for (const r of data.rows) {
    const tr = document.createElement("tr");
    for (const key of cols) {
      const td = document.createElement("td");
      const raw = r[key];
      const fmt = FORMAT[key];
      td.textContent = fmt ? fmt(raw) : (raw != null ? raw : "");
      tr.appendChild(td);
    }
    els.tbody.appendChild(tr);
  }
}

/* ------------------- UI actions ------------------- */

function applyFilters() {
  state.q = els.q.value.trim();
  state.ym = els.ym.value.trim();
  state.booking_status = els.bs.value;
  state.price_min = els.pmin.value.trim();
  state.price_max = els.pmax.value.trim();
  state.segment = els.seg.value;
  state.offset = 0;
  load();
}

function clearFilters() {
  els.q.value = "";
  els.ym.value = "";
  els.bs.value = "";
  els.pmin.value = "";
  els.pmax.value = "";
  els.seg.value = "";
  applyFilters();
}

function exportCSV() {
  fetch(`/api/data?${params()}`)
    .then(r => r.json())
    .then(data => {
      const cols = getDisplayColumns(data.columns, data.table);
      const lines = [];
      lines.push(cols.map(c => LABELS[c] || c).join(",")); // header with pretty labels
      for (const row of data.rows) {
        lines.push(cols.map(c => {
          const raw = row[c];
          const fmt = FORMAT[c];
          const v = fmt ? fmt(raw) : (raw != null ? String(raw) : "");
          return /[",\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v;
        }).join(","));
      }
      const blob = new Blob([lines.join("\n")], {type: "text/csv"});
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "export.csv";
      a.click();
      URL.revokeObjectURL(a.href);
    })
    .catch(e => console.error("CSV export failed", e));
}

/* ------------------- Bindings ------------------- */

els.tableKey.addEventListener("change", async () => {
  state.table_key = els.tableKey.value;
  state.segment = "";
  state.offset = 0;
  await loadSegments();
  load();
});

els.seg.addEventListener("change", () => {
  state.segment = els.seg.value;
  state.offset = 0;
  load();
});

els.btnApply.addEventListener("click", applyFilters);
els.btnClear.addEventListener("click", clearFilters);

els.pageSize.addEventListener("change", () => {
  state.limit = parseInt(els.pageSize.value, 10);
  state.offset = 0;
  load();
});
els.prev.addEventListener("click", () => {
  state.offset = Math.max(0, state.offset - state.limit);
  load();
});
els.next.addEventListener("click", () => {
  state.offset = state.offset + state.limit;
  load();
});
els.btnExport.addEventListener("click", exportCSV);

/* ------------------- Boot ------------------- */

(async function init() {
  await loadSegments();
  load();
})();
