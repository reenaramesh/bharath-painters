export function formatINR(value, { decimals = 0 } = {}) {
  const num = Number(value);
  if (value === null || value === undefined || value === "" || !Number.isFinite(num)) {
    return "₹0";
  }
  return `₹${num.toLocaleString("en-IN", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })}`;
}

export function severityMeta(severity) {
  switch (String(severity || "").toUpperCase()) {
    case "SAFETY":
      return {
        label: "Safety Risk",
        className: "bg-red-100 text-red-800 border-red-200",
      };
    case "URGENT":
      return {
        label: "Urgent",
        className: "bg-amber-100 text-amber-800 border-amber-200",
      };
    default:
      return {
        label: "Routine",
        className: "bg-slate-100 text-slate-700 border-slate-200",
      };
  }
}

export function responsibilityMeta(paidBy) {
  switch (String(paidBy || "").toUpperCase()) {
    case "TENANT":
      return {
        label: "Tenant",
        className: "bg-sky-100 text-sky-800 border-sky-200",
      };
    case "SHARED":
      return {
        label: "50/50 Split",
        className: "bg-orange-100 text-orange-800 border-orange-200",
      };
    default:
      return {
        label: "Owner",
        className: "bg-slate-100 text-slate-800 border-slate-200",
      };
  }
}

export function percentageOf(part, total) {
  const p = Number(part);
  const t = Number(total);
  if (!Number.isFinite(p) || !Number.isFinite(t) || t <= 0 || p <= 0) {
    return 0;
  }
  return Math.min(100, Math.round((p / t) * 100));
}

export function computeLineAmountPaisa(quantity, rate) {
  if (rate === null || rate === undefined || rate === "") return null;
  const qty = Number(quantity);
  const r = Number(rate);
  if (!Number.isFinite(qty) || !Number.isFinite(r) || qty < 0 || r < 0) return null;
  return Math.round(qty * r * 100);
}

export function summarizeInspectionItems(items) {
  const rows = Array.isArray(items) ? items : [];
  let ownerPaisa = 0;
  let tenantPaisa = 0;
  let sharedPaisa = 0;
  let urgentCount = 0;
  let safetyCount = 0;
  let routineCount = 0;
  let photoCount = 0;
  let unpricedCount = 0;

  for (const item of rows) {
    const sev = String(item?.severity || "").toUpperCase();
    if (sev === "SAFETY") safetyCount += 1;
    else if (sev === "URGENT") urgentCount += 1;
    else routineCount += 1;

    photoCount += Array.isArray(item?.images) ? item.images.length : 0;

    const linePaisa = computeLineAmountPaisa(item?.quantity, item?.estimated_rate);
    if (linePaisa === null) {
      unpricedCount += 1;
      continue;
    }
    const payer = String(item?.paid_by || "OWNER").toUpperCase();
    if (payer === "TENANT") tenantPaisa += linePaisa;
    else if (payer === "SHARED") sharedPaisa += linePaisa;
    else ownerPaisa += linePaisa;
  }

  const totalPaisa = ownerPaisa + tenantPaisa + sharedPaisa;
  return {
    totalFindings: rows.length,
    routineCount,
    urgentCount,
    safetyCount,
    photoCount,
    unpricedCount,
    ownerTotal: ownerPaisa / 100,
    tenantTotal: tenantPaisa / 100,
    sharedTotal: sharedPaisa / 100,
    estimatedTotal: totalPaisa / 100,
  };
}

export function groupItemsByArea(items) {
  const groups = new Map();
  for (const item of Array.isArray(items) ? items : []) {
    const area = String(item?.area_tag || "General").trim() || "General";
    if (!groups.has(area)) groups.set(area, []);
    groups.get(area).push(item);
  }
  return [...groups.entries()].map(([area, areaItems]) => ({ area, items: areaItems }));
}

export function buildDashboardQuery({ q, severity, paid_by, trade, date_from, date_to, exportCsv } = {}) {
  const params = new URLSearchParams();
  const add = (key, val) => {
    const clean = String(val ?? "").trim();
    if (clean) params.set(key, clean);
  };
  add("q", q);
  add("severity", severity);
  add("paid_by", paid_by);
  add("trade", trade);
  add("date_from", date_from);
  add("date_to", date_to);
  if (exportCsv) params.set("export", "csv");
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}
