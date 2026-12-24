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
