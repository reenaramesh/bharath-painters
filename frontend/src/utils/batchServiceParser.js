import {
  buildSingleLineSuggestions,
  findCategoryByHeadingName,
  resolveSingleLineHeading,
} from "./serviceHeadingResolver.js";

export const PROPERTY_TURNKEY_PACKS = [
  {
    id: "tenant-turnover",
    title: "Tenant Move-Out Turnover",
    subtitle: "All 5 trades: painting touch-up, deep clean, hinges, tap check & crack patch",
    items: [
      { label: "Interior Emulsion Painting", quantity: 1, unitName: "Job", rate: 4500, heading: "Painting" },
      { label: "Deep Home Cleaning", quantity: 1, unitName: "Job", rate: 3500, heading: "Cleaning" },
      { label: "Door Hinge & Alignment Repair", quantity: 2, unitName: "Nos", rate: 450, heading: "Carpentry" },
      { label: "Tap / Faucet Replacement", quantity: 2, unitName: "Nos", rate: 450, heading: "Plumbing" },
      { label: "Wall Crack Patch & Touch-up", quantity: 1, unitName: "Job", rate: 800, heading: "Basic Repair" },
    ],
  },
  {
    id: "bhk-refresh",
    title: "2 BHK Quick Refresh",
    subtitle: "Putty, emulsion repaint, deep cleaning & minor hardware fixes",
    items: [
      { label: "Wall Putty & Primer", quantity: 500, unitName: "Sq ft", rate: 16, heading: "Painting" },
      { label: "Interior Emulsion Painting", quantity: 500, unitName: "Sq ft", rate: 22, heading: "Painting" },
      { label: "Deep Home Cleaning", quantity: 1, unitName: "Job", rate: 3500, heading: "Cleaning" },
      { label: "Minor Switch / Hardware Fixing", quantity: 2, unitName: "Point", rate: 300, heading: "Basic Repair" },
    ],
  },
  {
    id: "wet-area-care",
    title: "Kitchen & Bathroom Care",
    subtitle: "Degreasing, bathroom deep clean, drain/flush repair & grouting",
    items: [
      { label: "Kitchen Degreasing & Cleaning", quantity: 1, unitName: "Job", rate: 1500, heading: "Cleaning" },
      { label: "Bathroom Deep Cleaning", quantity: 2, unitName: "Nos", rate: 750, heading: "Cleaning" },
      { label: "Sink / Drain Leakage Fix", quantity: 1, unitName: "Job", rate: 600, heading: "Plumbing" },
      { label: "Flush Tank / Cistern Repair", quantity: 1, unitName: "Nos", rate: 700, heading: "Plumbing" },
      { label: "Tile Grouting & Silicone Sealing", quantity: 1, unitName: "Job", rate: 900, heading: "Basic Repair" },
    ],
  },
  {
    id: "monsoon-seepage",
    title: "Monsoon & Seepage Check",
    subtitle: "Exterior weatherproof coat, drain leak fix, crack patch & silicone seal",
    items: [
      { label: "Exterior Weatherproof Painting", quantity: 300, unitName: "Sq ft", rate: 28, heading: "Painting" },
      { label: "Sink / Drain Leakage Fix", quantity: 1, unitName: "Job", rate: 600, heading: "Plumbing" },
      { label: "Wall Crack Patch & Touch-up", quantity: 1, unitName: "Job", rate: 800, heading: "Basic Repair" },
      { label: "Tile Grouting & Silicone Sealing", quantity: 1, unitName: "Job", rate: 900, heading: "Basic Repair" },
    ],
  },
  {
    id: "electrical-fixtures",
    title: "Electrical Safety & Fixtures",
    subtitle: "Switchboards, ceiling fans, LED lights, MCB check & geyser points",
    items: [
      { label: "Switch / Socket Replacement", quantity: 3, unitName: "Nos", rate: 300, heading: "Electrical" },
      { label: "Ceiling Fan Installation / Repair", quantity: 2, unitName: "Nos", rate: 450, heading: "Electrical" },
      { label: "Light / Tube Fixture Installation", quantity: 3, unitName: "Nos", rate: 350, heading: "Electrical" },
      { label: "MCB / Distribution Box Repair", quantity: 1, unitName: "Job", rate: 850, heading: "Electrical" },
    ],
  },
];

const UNIT_ALIASES = [
  [/\b(?:sq\.?\s*ft|sqft|sft|square\s*feet|square\s*foot)\b/i, "Sq ft"],
  [/\b(?:nos?|no\.|pieces?|pcs|units?)\b/i, "Nos"],
  [/\b(?:jobs?|lump\s*sum|ls)\b/i, "Job"],
  [/\b(?:points?|pts?)\b/i, "Point"],
  [/\b(?:rft|running\s*feet)\b/i, "Rft"],
  [/\b(?:litres?|liters?|ltrs?)\b/i, "Litres"],
  [/\b(?:kgs?|kilograms?)\b/i, "Kg"],
];

function matchUnit(units = [], targetName = "") {
  const lower = String(targetName || "").trim().toLowerCase();
  if (!lower) return null;
  return units.find((u) => String(u.name || "").trim().toLowerCase() === lower) || null;
}

function defaultUnitForHeading(units = [], headingName = "") {
  const preferredName = String(headingName || "").toLowerCase().includes("paint") ? "Sq ft" : "Job";
  return (
    matchUnit(units, preferredName) ||
    units.find((u) => /^(job|nos|no\.?|unit)$/i.test(String(u.name || "").trim())) ||
    units[0] ||
    null
  );
}

export const COMMON_AREA_TAGS = [
  "Living Room",
  "Master Bedroom",
  "Bedroom",
  "Kitchen",
  "Bathroom",
  "Balcony",
  "Exterior",
  "General",
];

function buildLineObject({
  label,
  headingName,
  quantity,
  rate,
  unitName,
  matchedSuggestion,
  masters,
  room,
  areaTag = "",
  isOptional = false,
  paidBy = "OWNER",
}) {
  const categories = masters.categories || [];
  const units = masters.units || [];
  const category = findCategoryByHeadingName(categories, headingName);
  const resolvedUnit =
    (matchedSuggestion?.defaultUnitId && units.find((u) => String(u.id) === String(matchedSuggestion.defaultUnitId))) ||
    matchUnit(units, unitName) ||
    matchUnit(units, matchedSuggestion?.defaultUnitName) ||
    defaultUnitForHeading(units, headingName);

  const numericRate =
    rate !== "" && rate !== null && rate !== undefined
      ? Number(rate)
      : matchedSuggestion?.defaultRate !== "" && matchedSuggestion?.defaultRate != null
        ? Number(matchedSuggestion.defaultRate)
        : 0;

  return {
    service_category: category?.id || "",
    custom_service_category: category ? "" : headingName,
    save_service_category_to_master: false,
    service_type: matchedSuggestion?.serviceTypeId || "",
    custom_service_type: "",
    paint_type: matchedSuggestion?.paintTypeId || "",
    custom_product_type: matchedSuggestion?.paintTypeId ? "" : label,
    save_product_type_to_master: false,
    paint_brand: "",
    custom_brand: "",
    save_brand_to_master: false,
    color: "",
    description: label,
    promote_to_master: false,
    calculation_method: "MANUAL",
    is_additional_service: !String(headingName || "").toLowerCase().includes("paint"),
    coats: 1,
    quantity: Number.isFinite(Number(quantity)) && Number(quantity) > 0 ? Number(quantity) : 1,
    unit: resolvedUnit ? String(resolvedUnit.id) : "",
    custom_unit: resolvedUnit ? "" : unitName || "Job",
    rate: String(Number.isFinite(numericRate) && numericRate >= 0 ? numericRate : 0),
    property_room_id: room?.propertyRoomId || "",
    room_id: room?.propertyRoomId || "",
    room_name: room?.name || "General",
    included_areas: [areaTag || room?.name || "General"],
    area_tag: areaTag || "",
    is_optional: Boolean(isOptional),
    customer_selected: true,
    paid_by: paidBy || "OWNER",
    lumpsum_item_pending: false,
    specification_details: {
      surface: null,
      single_line_heading: headingName,
      ...(areaTag ? { area_tag: areaTag } : {}),
    },
    _headingName: headingName,
    _unitLabel: resolvedUnit?.name || unitName || "Job",
  };
}

function parseSingleRawLine(rawLine, masters = {}, room = null) {
  let text = String(rawLine || "").trim();
  if (!text) return null;

  // Strip common list bullets / numbering ("1.", "1)", "-", "*", "•")
  text = text.replace(/^(?:[-*•]+|\d+[.)])\s+/, "").trim();
  if (!text) return null;

  // Extract optional trailing rate: "@ 450", "@ ₹450", "- Rs 450", "= 1200.50"
  let explicitRate = "";
  const rateMatch = text.match(/(?:\s*[@=]\s*|\s+-\s*)(?:rs\.?|inr|₹)?\s*(\d+(?:\.\d{1,2})?)\s*$/i);
  if (rateMatch) {
    explicitRate = rateMatch[1];
    text = text.slice(0, rateMatch.index).trim();
  }

  // Extract inline quantity + unit like "800 sqft" or "3 nos"
  let quantity = null;
  let unitName = "";
  for (const [pattern, canonicalUnit] of UNIT_ALIASES) {
    const qtyUnitRegex = new RegExp(`(\\d+(?:\\.\\d+)?)\\s*${pattern.source}`, "i");
    const match = text.match(qtyUnitRegex);
    if (match) {
      quantity = Number(match[1]);
      unitName = canonicalUnit;
      text = `${text.slice(0, match.index)} ${text.slice(match.index + match[0].length)}`.replace(/\s+/g, " ").trim();
      break;
    }
  }

  // Extract leading quantity like "2 bathroom tap leaks" or "3x door hinges"
  // Preserve domain phrases like "2 BHK", "1 RK", "3rd floor", "2 coat".
  if (quantity === null) {
    const leadMatch = text.match(/^(\d+(?:\.\d+)?)\s*(?:x\b|\*)?\s+(.*)$/i);
    if (leadMatch) {
      const rest = leadMatch[2].trim();
      if (!/^(?:bhk|rk|floor|floors|coat|coats|way|inch|mm|cm)\b/i.test(rest)) {
        quantity = Number(leadMatch[1]);
        text = rest;
      }
    }
  }

  const label = text.replace(/^[-–—:\s]+|[-–—:\s]+$/g, "").trim();
  if (!label) return null;

  const suggestions = buildSingleLineSuggestions(masters);
  const lower = label.toLowerCase();
  const resolved = resolveSingleLineHeading(label, masters);
  const partialSuggestion =
    resolved.suggestion ||
    suggestions.find(
      (entry) =>
        entry.label.toLowerCase().includes(lower) ||
        lower.includes(entry.label.toLowerCase()),
    ) ||
    null;

  const headingName = partialSuggestion?.headingName || resolved.headingName;
  return buildLineObject({
    label,
    headingName,
    quantity: quantity ?? 1,
    rate: explicitRate,
    unitName,
    matchedSuggestion: partialSuggestion,
    masters,
    room,
  });
}

export function parseBatchServiceLines(rawText, masters = {}, room = null) {
  const chunks = String(rawText || "")
    .split(/\r?\n|;/)
    .map((line) => line.trim())
    .filter(Boolean);
  return chunks.map((line) => parseSingleRawLine(line, masters, room)).filter(Boolean);
}

export function expandTurnkeyPack(packId, masters = {}, room = null) {
  const pack = PROPERTY_TURNKEY_PACKS.find((entry) => entry.id === packId);
  if (!pack) return [];
  const suggestions = buildSingleLineSuggestions(masters);
  return pack.items.map((item) => {
    const matched =
      suggestions.find((entry) => entry.label.toLowerCase() === item.label.toLowerCase()) || null;
    const headingName = matched?.headingName || item.heading;
    return buildLineObject({
      label: item.label,
      headingName,
      quantity: item.quantity,
      rate: matched?.defaultRate !== "" && matched?.defaultRate != null ? matched.defaultRate : item.rate,
      unitName: item.unitName,
      matchedSuggestion: matched,
      masters,
      room,
    });
  });
}
