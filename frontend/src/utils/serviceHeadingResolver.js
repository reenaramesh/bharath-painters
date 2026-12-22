export const CORE_HEADINGS = [
  "Painting",
  "Cleaning",
  "Carpentry",
  "Plumbing",
  "Electrical",
  "Waterproofing & Civil",
  "Basic Repair",
];

const HEADING_KEYWORDS = [
  [
    "Electrical",
    [
      "electric", "switch", "socket", "holder", "fan", "regulator",
      "bulb", "light", "tube", "led", "chandelier", "mcb", "rccb",
      "breaker", "wiring", "wire", "inverter", "ups", "doorbell",
      "exhaust", "geyser point", "ac point", "power point", "plug",
    ],
  ],
  [
    "Waterproofing & Civil",
    [
      "waterproof", "damp proof", "dampness", "seepage", "terrace leak",
      "roof leak", "epoxy grout", "masonry", "plaster",
    ],
  ],
  [
    "Plumbing",
    [
      "plumb", "pipe", "tap", "faucet", "sink", "basin", "drain", "flush",
      "toilet", "commode", "cistern", "valve", "bibcock", "angle cock",
      "shower", "geyser", "water tank", "leak", "leakage", "pvc", "cpvc",
      "upvc", "trap", "jet spray", "health faucet", "mixer",
    ],
  ],
  [
    "Carpentry",
    [
      "carpent", "wood", "timber", "plywood", "mdf", "laminate", "veneer",
      "door", "hinge", "lock", "handle", "latch", "almirah", "wardrobe",
      "cabinet", "cupboard", "drawer", "channel", "shelf", "shelves",
      "modular kitchen", "bed", "furniture", "polish", "varnish", "bead",
      "frame", "chaukhat", "stopper", "tower bolt",
    ],
  ],
  [
    "Cleaning",
    [
      "clean", "wash", "scrub", "sanitiz", "disinfect", "deep clean",
      "housekeeping", "mop", "sweep", "vacuum", "dust", "degrease",
      "chimney clean", "sofa", "carpet", "mattress", "glass clean",
      "window clean", "bathroom clean", "kitchen clean", "balcony clean",
      "tank clean", "pressure wash", "acid wash",
    ],
  ],
  [
    "Painting",
    [
      "paint", "primer", "putty", "emulsion", "enamel", "distemper",
      "texture", "stucco", "royal", "royale", "apex", "ultima", "tractor",
      "ace", "luster", "lustre", "velvet", "acrylic", "coat", "repaint",
      "whitewash", "lime wash", "wall care", "stencil", "wallpaper", "wall paper",
    ],
  ],
  [
    "Basic Repair",
    [
      "repair", "fix", "patch", "crack", "grout", "seal", "silicone",
      "caulk", "handyman", "maintenance", "minor", "bell", "curtain rod",
      "drill", "mount", "bracket", "screw", "tile fix", "cement", "mesh", "mosquito net",
    ],
  ],
];

const KEYWORD_REGEXES = HEADING_KEYWORDS.map(([heading, terms]) => [
  heading,
  terms.map((term) => new RegExp(`\\b${term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`, "i")),
]);

export function headingSortIndex(name) {
  const normalized = String(name || "").trim().toLowerCase();
  const exactIndex = CORE_HEADINGS.findIndex((entry) => entry.toLowerCase() === normalized);
  if (exactIndex >= 0) return exactIndex;
  if (normalized.includes("paint") || normalized.includes("texture") || normalized.includes("wallpaper")) return 0;
  if (normalized.includes("clean")) return 1;
  if (normalized.includes("carpent") || normalized.includes("wood")) return 2;
  if (normalized.includes("plumb")) return 3;
  if (normalized.includes("electr")) return 4;
  if (normalized.includes("waterproof") || normalized.includes("civil")) return 5;
  if (normalized.includes("repair") || normalized.includes("handyman")) return 6;
  return CORE_HEADINGS.length;
}

export function compareHeadingNames(a, b) {
  const rankDiff = headingSortIndex(a) - headingSortIndex(b);
  if (rankDiff !== 0) return rankDiff;
  return String(a || "").localeCompare(String(b || ""), undefined, { sensitivity: "base" });
}

export function inferHeadingFromText(text) {
  const candidate = String(text || "").trim();
  if (!candidate) return "Basic Repair";
  for (const [heading, patterns] of KEYWORD_REGEXES) {
    if (patterns.some((regex) => regex.test(candidate))) return heading;
  }
  return "Basic Repair";
}

export function findCategoryByHeadingName(categories = [], headingName) {
  const target = String(headingName || "").trim().toLowerCase();
  if (!target) return null;
  return categories.find((entry) => String(entry.name || "").trim().toLowerCase() === target) || null;
}

export function buildSingleLineSuggestions(masters = {}) {
  const categories = masters.categories || [];
  const units = masters.units || [];
  const categoryNameById = new Map(categories.map((c) => [String(c.id), c.name]));
  const unitNameById = new Map(units.map((u) => [String(u.id), u.name]));
  const suggestions = [];
  const seen = new Set();

  for (const product of masters.paintTypes || []) {
    const label = String(product.name || "").trim();
    if (!label) continue;
    const headingName =
      product.service_category_name ||
      categoryNameById.get(String(product.service_category)) ||
      inferHeadingFromText(label);
    const key = `product:${label.toLowerCase()}:${headingName.toLowerCase()}`;
    if (seen.has(key)) continue;
    seen.add(key);
    suggestions.push({
      id: product.id,
      kind: "product",
      label,
      headingId: product.service_category || findCategoryByHeadingName(categories, headingName)?.id || "",
      headingName,
      paintTypeId: product.id,
      serviceTypeId: "",
      defaultRate: product.default_price ?? "",
      defaultUnitId: product.default_unit || "",
      defaultUnitName: product.default_unit_name || unitNameById.get(String(product.default_unit)) || "",
      keyFeatures: product.key_features || "",
    });
  }

  for (const service of masters.services || []) {
    const label = String(service.name || "").trim();
    if (!label) continue;
    const headingName =
      categoryNameById.get(String(service.category_master)) ||
      service.category ||
      inferHeadingFromText(label);
    const key = `service:${label.toLowerCase()}:${headingName.toLowerCase()}`;
    if (seen.has(key)) continue;
    seen.add(key);
    suggestions.push({
      id: service.id,
      kind: "service",
      label,
      headingId: service.category_master || findCategoryByHeadingName(categories, headingName)?.id || "",
      headingName,
      paintTypeId: "",
      serviceTypeId: service.id,
      defaultRate: "",
      defaultUnitId: "",
      defaultUnitName: "",
      keyFeatures: "",
    });
  }

  for (const desc of masters.descriptions || []) {
    const label = String(desc.name || "").trim();
    if (!label) continue;
    const headingName =
      categoryNameById.get(String(desc.service_category)) ||
      inferHeadingFromText(label);
    const key = `description:${label.toLowerCase()}:${headingName.toLowerCase()}`;
    if (seen.has(key)) continue;
    seen.add(key);
    suggestions.push({
      id: desc.id,
      kind: "description",
      label,
      headingId: desc.service_category || findCategoryByHeadingName(categories, headingName)?.id || "",
      headingName,
      paintTypeId: "",
      serviceTypeId: desc.service_type || "",
      defaultRate: "",
      defaultUnitId: "",
      defaultUnitName: "",
      keyFeatures: "",
    });
  }

  return suggestions.sort(
    (a, b) => compareHeadingNames(a.headingName, b.headingName) || a.label.localeCompare(b.label),
  );
}

export function resolveSingleLineHeading(text, masters = {}) {
  const query = String(text || "").trim();
  const categories = masters.categories || [];
  if (!query) {
    const fallback = findCategoryByHeadingName(categories, "Basic Repair");
    return {
      headingId: fallback?.id || "",
      headingName: fallback?.name || "Basic Repair",
      matchedFromMaster: false,
      suggestion: null,
    };
  }

  const suggestions = buildSingleLineSuggestions(masters);
  const lower = query.toLowerCase();
  const exact = suggestions.find((entry) => entry.label.toLowerCase() === lower);
  if (exact) {
    return {
      headingId: exact.headingId,
      headingName: exact.headingName,
      matchedFromMaster: true,
      suggestion: exact,
    };
  }

  const inferred = inferHeadingFromText(query);
  const category = findCategoryByHeadingName(categories, inferred);
  return {
    headingId: category?.id || "",
    headingName: category?.name || inferred,
    matchedFromMaster: false,
    suggestion: null,
  };
}
