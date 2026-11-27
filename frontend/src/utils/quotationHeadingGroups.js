import { isItemIncluded, quotationTotals } from "./quotationPricing.js";
import { quotationServiceDetails } from "./quotationServiceDetails.js";
import { compareHeadingNames, resolveSingleLineHeading } from "./serviceHeadingResolver.js";

export function resolveItemHeadingName(item, masters = {}) {
  const details = quotationServiceDetails(item, masters);
  const explicit = String(details.category || "").trim();
  if (explicit) return explicit;
  const service = String(details.service || "").trim();
  if (service) return service;
  const fallbackText =
    details.product ||
    item.custom_product_type ||
    item.description ||
    item.specification_details?.name ||
    "";
  return resolveSingleLineHeading(fallbackText, masters).headingName || "Basic Repair";
}

export function resolveItemAreaName(item, masters = {}) {
  const explicit = String(
    item.area_tag || item.specification_details?.area_tag || "",
  ).trim();
  if (explicit) return explicit;
  const room = String(
    item.room_name ||
      masters.rooms?.find((entry) => String(entry.id) === String(item.property_room_id || item.room))?.name ||
      (typeof item.room === "string" && !/^\d+$/.test(item.room) ? item.room : "") ||
      item.included_areas?.[0] ||
      "",
  ).trim();
  return room || "General";
}

export function groupQuotationItemsByHeading(items = [], masters = {}, form = {}, groupBy = "trade") {
  const mode = String(groupBy || form?.group_by_mode || "trade").toLowerCase();
  const byArea = mode === "area";
  const totals = quotationTotals(items, form);
  const groups = new Map();

  items.forEach((item, index) => {
    const heading = byArea
      ? resolveItemAreaName(item, masters)
      : resolveItemHeadingName(item, masters);
    const key = heading.toLowerCase();
    const line = totals.lines[index] || { amount: 0, discount: 0, net: 0, quantity: Number(item.quantity || 0), included: true };
    const included = isItemIncluded(item);
    if (!groups.has(key)) {
      groups.set(key, {
        heading,
        entries: [],
        subtotalCents: 0,
        discountCents: 0,
        netCents: 0,
      });
    }
    const bucket = groups.get(key);
    bucket.entries.push({ item, index, line });
    if (included) {
      bucket.subtotalCents += Math.round(Number(line.amount || 0) * 100);
      bucket.discountCents += Math.round(Number(line.discount || 0) * 100);
      bucket.netCents += Math.round(Number(line.net || 0) * 100);
    }
  });

  return [...groups.values()]
    .sort((a, b) => {
      if (!byArea) return compareHeadingNames(a.heading, b.heading);
      const aGen = a.heading.toLowerCase() === "general";
      const bGen = b.heading.toLowerCase() === "general";
      if (aGen !== bGen) return aGen ? 1 : -1;
      return a.heading.localeCompare(b.heading, undefined, { sensitivity: "base" });
    })
    .map((group) => ({
      heading: group.heading,
      entries: group.entries,
      subtotal: group.subtotalCents / 100,
      discount: group.discountCents / 100,
      netTotal: group.netCents / 100,
    }));
}

export const groupQuotationItems = groupQuotationItemsByHeading;
