export function cleanQuery(entries) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(entries || {})) {
    const clean = String(value ?? "").trim();
    if (clean) params.set(key, clean);
  }
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

export function buildInquiryQuery({ promotion_status, source, q, page, page_size } = {}) {
  return cleanQuery({ promotion_status, source, q, page, page_size });
}

export function buildListingQuery({ listing_type, status, q, page, page_size } = {}) {
  return cleanQuery({ listing_type, status, q, page, page_size });
}

export function extractClientHubError(err, fallback = "Request failed. Please try again.") {
  const status = err?.response?.status;
  const data = err?.response?.data;
  if (status === 409) {
    return data?.detail || "This record was updated by another user. Reload the latest version and retry.";
  }
  if (typeof data === "string" && data.trim() && !data.trim().startsWith("<")) {
    return data.trim().slice(0, 240);
  }
  if (data && typeof data === "object") {
    if (typeof data.detail === "string" && data.detail.trim()) return data.detail.trim();
    const parts = [];
    for (const [key, val] of Object.entries(data)) {
      if (key === "current_revision") continue;
      if (Array.isArray(val)) parts.push(`${key}: ${val.filter(Boolean).join(" ")}`);
      else if (val && typeof val === "string") parts.push(`${key}: ${val}`);
    }
    if (parts.length) return parts.join(" · ");
  }
  return fallback;
}

export function workspaceStatusMeta(status) {
  switch (String(status || "").toUpperCase()) {
    case "ACTIVE":
      return { label: "Active", tone: "success" };
    case "PENDING_APPROVAL":
      return { label: "Pending Approval", tone: "warning" };
    case "REJECTED":
      return { label: "Changes Needed", tone: "danger" };
    case "PAUSED":
      return { label: "Paused", tone: "neutral" };
    case "ARCHIVED":
      return { label: "Archived", tone: "neutral" };
    default:
      return { label: status || "Unknown", tone: "neutral" };
  }
}

export function normalizeDomainInput(raw) {
  return String(raw || "")
    .trim()
    .toLowerCase()
    .replace(/^https?:\/\//, "")
    .replace(/\/.*$/, "")
    .replace(/\.+$/, "");
}

export function buildQuotationQuery({ status, inquiry, q, page, page_size } = {}) {
  return cleanQuery({ status, inquiry, q, page, page_size });
}

export function resolveClientMediaUrl(raw) {
  const url = String(raw || "").trim();
  if (!url) return "";
  if (url.includes("/work_photos/") || url.includes("..")) return "";
  if (url.startsWith("/media/")) {
    return `/images/uploads/${url.slice("/media/".length)}`;
  }
  if (url.startsWith("/") && !url.startsWith("//")) return url;
  if (/^https?:\/\//i.test(url)) return url;
  return "";
}

export function formatHubINR(value) {
  const num = Number(value);
  if (!Number.isFinite(num)) return "₹0";
  return `₹${Math.round(num).toLocaleString("en-IN")}`;
}

export function quotationStatusMeta(status) {
  switch (String(status || "").toLowerCase()) {
    case "accepted":
      return { label: "Accepted", tone: "success" };
    case "sent":
      return { label: "Sent", tone: "info" };
    case "revised":
      return { label: "Revised", tone: "warning" };
    case "archived":
      return { label: "Archived", tone: "neutral" };
    default:
      return { label: "Draft", tone: "neutral" };
  }
}

export function formatFileSize(bytes) {
  const num = Number(bytes || 0);
  if (num < 1024) return `${num} B`;
  if (num < 1048576) return `${(num / 1024).toFixed(0)} KB`;
  return `${(num / 1048576).toFixed(1)} MB`;
}
