export const CORE_HEADINGS = [
  'Painting',
  'Cleaning',
  'Carpentry',
  'Plumbing',
  'Basic Repair',
] as const;

export type HeadingCategory = {
  id: number;
  name: string;
};

export type HeadingProduct = {
  id: number;
  name: string;
  service_category?: number | null;
  service_category_name?: string | null;
  default_price?: string | number | null;
  default_unit?: number | null;
  default_unit_name?: string | null;
  key_features?: string | null;
};

export type HeadingService = {
  id: number;
  name: string;
  category?: string | null;
  category_master?: number | null;
};

export type HeadingUnit = {
  id: number;
  name: string;
};

export type HeadingMasters = {
  categories?: HeadingCategory[];
  paintTypes?: HeadingProduct[];
  services?: HeadingService[];
  units?: HeadingUnit[];
};

export type SingleLineSuggestion = {
  id: number;
  kind: 'product' | 'service';
  label: string;
  headingId: string;
  headingName: string;
  paintTypeId: string;
  serviceTypeId: string;
  defaultRate: string;
  defaultUnitId: string;
  defaultUnitName: string;
  keyFeatures: string;
};

export type ResolvedHeading = {
  headingId: string;
  headingName: string;
  matchedFromMaster: boolean;
  suggestion: SingleLineSuggestion | null;
};

const HEADING_KEYWORDS: readonly [string, readonly string[]][] = [
  [
    'Plumbing',
    [
      'plumb', 'pipe', 'tap', 'faucet', 'sink', 'basin', 'drain', 'flush',
      'toilet', 'commode', 'cistern', 'valve', 'bibcock', 'angle cock',
      'shower', 'geyser', 'water tank', 'leak', 'leakage', 'pvc', 'cpvc',
      'upvc', 'trap', 'jet spray', 'health faucet', 'mixer', 'seepage',
    ],
  ],
  [
    'Carpentry',
    [
      'carpent', 'wood', 'timber', 'plywood', 'mdf', 'laminate', 'veneer',
      'door', 'hinge', 'lock', 'handle', 'latch', 'almirah', 'wardrobe',
      'cabinet', 'cupboard', 'drawer', 'channel', 'shelf', 'shelves',
      'modular kitchen', 'bed', 'furniture', 'polish', 'varnish', 'bead',
      'frame', 'chaukhat', 'stopper', 'tower bolt',
    ],
  ],
  [
    'Cleaning',
    [
      'clean', 'wash', 'scrub', 'sanitiz', 'disinfect', 'deep clean',
      'housekeeping', 'mop', 'sweep', 'vacuum', 'dust', 'degrease',
      'chimney clean', 'sofa', 'carpet', 'mattress', 'glass clean',
      'window clean', 'bathroom clean', 'kitchen clean', 'balcony clean',
      'tank clean', 'pressure wash', 'acid wash',
    ],
  ],
  [
    'Painting',
    [
      'paint', 'primer', 'putty', 'emulsion', 'enamel', 'distemper',
      'texture', 'stucco', 'royal', 'royale', 'apex', 'ultima', 'tractor',
      'ace', 'luster', 'lustre', 'velvet', 'acrylic', 'coat', 'repaint',
      'whitewash', 'lime wash', 'wall care', 'damp proof', 'waterproof',
      'stencil', 'wallpaper', 'wall paper',
    ],
  ],
  [
    'Basic Repair',
    [
      'repair', 'fix', 'patch', 'crack', 'grout', 'seal', 'silicone',
      'caulk', 'handyman', 'maintenance', 'minor', 'switch', 'socket',
      'holder', 'fan', 'bulb', 'mcb', 'wiring', 'bell', 'curtain rod',
      'drill', 'mount', 'bracket', 'screw', 'tile fix', 'cement',
      'masonry', 'plaster', 'mesh', 'mosquito net',
    ],
  ],
];

const KEYWORD_REGEXES: [string, RegExp[]][] = HEADING_KEYWORDS.map(([heading, terms]) => [
  heading,
  terms.map(term => new RegExp(`\\b${term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}`, 'i')),
]);

export function headingSortIndex(name: string): number {
  const normalized = String(name || '').trim().toLowerCase();
  const exactIndex = CORE_HEADINGS.findIndex(entry => entry.toLowerCase() === normalized);
  if (exactIndex >= 0) return exactIndex;
  if (normalized.includes('paint') || normalized.includes('texture') || normalized.includes('wallpaper') || normalized.includes('waterproof')) return 0;
  if (normalized.includes('clean')) return 1;
  if (normalized.includes('carpent') || normalized.includes('wood')) return 2;
  if (normalized.includes('plumb')) return 3;
  if (normalized.includes('repair') || normalized.includes('handyman')) return 4;
  return CORE_HEADINGS.length;
}

export function compareHeadingNames(a: string, b: string): number {
  const rankDiff = headingSortIndex(a) - headingSortIndex(b);
  if (rankDiff !== 0) return rankDiff;
  return String(a || '').localeCompare(String(b || ''), undefined, { sensitivity: 'base' });
}

export function inferHeadingFromText(text: string): string {
  const candidate = String(text || '').trim();
  if (!candidate) return 'Basic Repair';
  for (const [heading, patterns] of KEYWORD_REGEXES) {
    if (patterns.some(regex => regex.test(candidate))) return heading;
  }
  return 'Basic Repair';
}

export function findCategoryByHeadingName(
  categories: HeadingCategory[] = [],
  headingName: string,
): HeadingCategory | null {
  const target = String(headingName || '').trim().toLowerCase();
  if (!target) return null;
  return categories.find(entry => String(entry.name || '').trim().toLowerCase() === target) || null;
}

export function buildSingleLineSuggestions(masters: HeadingMasters = {}): SingleLineSuggestion[] {
  const categories = masters.categories || [];
  const units = masters.units || [];
  const categoryNameById = new Map(categories.map(category => [String(category.id), category.name]));
  const unitNameById = new Map(units.map(unit => [String(unit.id), unit.name]));
  const suggestions: SingleLineSuggestion[] = [];
  const seen = new Set<string>();

  for (const product of masters.paintTypes || []) {
    const label = String(product.name || '').trim();
    if (!label) continue;
    const headingName =
      product.service_category_name ||
      (product.service_category != null ? categoryNameById.get(String(product.service_category)) : undefined) ||
      inferHeadingFromText(label);
    const key = `product:${label.toLowerCase()}:${headingName.toLowerCase()}`;
    if (seen.has(key)) continue;
    seen.add(key);
    suggestions.push({
      id: product.id,
      kind: 'product',
      label,
      headingId: String(product.service_category || findCategoryByHeadingName(categories, headingName)?.id || ''),
      headingName,
      paintTypeId: String(product.id),
      serviceTypeId: '',
      defaultRate: product.default_price != null ? String(product.default_price) : '',
      defaultUnitId: product.default_unit != null ? String(product.default_unit) : '',
      defaultUnitName: product.default_unit_name || (product.default_unit != null ? unitNameById.get(String(product.default_unit)) : '') || '',
      keyFeatures: product.key_features || '',
    });
  }

  for (const service of masters.services || []) {
    const label = String(service.name || '').trim();
    if (!label) continue;
    const headingName =
      (service.category_master != null ? categoryNameById.get(String(service.category_master)) : undefined) ||
      service.category ||
      inferHeadingFromText(label);
    const key = `service:${label.toLowerCase()}:${headingName.toLowerCase()}`;
    if (seen.has(key)) continue;
    seen.add(key);
    suggestions.push({
      id: service.id,
      kind: 'service',
      label,
      headingId: String(service.category_master || findCategoryByHeadingName(categories, headingName)?.id || ''),
      headingName,
      paintTypeId: '',
      serviceTypeId: String(service.id),
      defaultRate: '',
      defaultUnitId: '',
      defaultUnitName: '',
      keyFeatures: '',
    });
  }

  return suggestions.sort(
    (a, b) => compareHeadingNames(a.headingName, b.headingName) || a.label.localeCompare(b.label),
  );
}

export function resolveSingleLineHeading(text: string, masters: HeadingMasters = {}): ResolvedHeading {
  const query = String(text || '').trim();
  const categories = masters.categories || [];
  if (!query) {
    const fallback = findCategoryByHeadingName(categories, 'Basic Repair');
    return {
      headingId: fallback ? String(fallback.id) : '',
      headingName: fallback?.name || 'Basic Repair',
      matchedFromMaster: false,
      suggestion: null,
    };
  }

  const suggestions = buildSingleLineSuggestions(masters);
  const lower = query.toLowerCase();
  const exact = suggestions.find(entry => entry.label.toLowerCase() === lower);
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
    headingId: category ? String(category.id) : '',
    headingName: category?.name || inferred,
    matchedFromMaster: false,
    suggestion: null,
  };
}
