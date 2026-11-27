import {
  buildSingleLineSuggestions,
  findCategoryByHeadingName,
  resolveSingleLineHeading,
  type HeadingMasters,
  type HeadingUnit,
  type SingleLineSuggestion,
} from './serviceHeadingResolver.ts';
import type { ManualQuotationLine } from './manualQuotationDraft.ts';

export type TurnkeyPackItem = {
  label: string;
  quantity: number;
  unitName: string;
  rate: number;
  heading: string;
};

export type TurnkeyPack = {
  id: string;
  title: string;
  subtitle: string;
  items: TurnkeyPackItem[];
};

export const PROPERTY_TURNKEY_PACKS: TurnkeyPack[] = [
  {
    id: 'tenant-turnover',
    title: 'Tenant Move-Out Turnover',
    subtitle: 'All 5 trades: painting touch-up, deep clean, hinges, tap check & crack patch',
    items: [
      { label: 'Interior Emulsion Painting', quantity: 1, unitName: 'Job', rate: 4500, heading: 'Painting' },
      { label: 'Deep Home Cleaning', quantity: 1, unitName: 'Job', rate: 3500, heading: 'Cleaning' },
      { label: 'Door Hinge & Alignment Repair', quantity: 2, unitName: 'Nos', rate: 450, heading: 'Carpentry' },
      { label: 'Tap / Faucet Replacement', quantity: 2, unitName: 'Nos', rate: 450, heading: 'Plumbing' },
      { label: 'Wall Crack Patch & Touch-up', quantity: 1, unitName: 'Job', rate: 800, heading: 'Basic Repair' },
    ],
  },
  {
    id: 'bhk-refresh',
    title: '2 BHK Quick Refresh',
    subtitle: 'Putty, emulsion repaint, deep cleaning & minor hardware fixes',
    items: [
      { label: 'Wall Putty & Primer', quantity: 500, unitName: 'Sq ft', rate: 16, heading: 'Painting' },
      { label: 'Interior Emulsion Painting', quantity: 500, unitName: 'Sq ft', rate: 22, heading: 'Painting' },
      { label: 'Deep Home Cleaning', quantity: 1, unitName: 'Job', rate: 3500, heading: 'Cleaning' },
      { label: 'Minor Switch / Hardware Fixing', quantity: 2, unitName: 'Point', rate: 300, heading: 'Basic Repair' },
    ],
  },
  {
    id: 'wet-area-care',
    title: 'Kitchen & Bathroom Care',
    subtitle: 'Degreasing, bathroom deep clean, drain/flush repair & grouting',
    items: [
      { label: 'Kitchen Degreasing & Cleaning', quantity: 1, unitName: 'Job', rate: 1500, heading: 'Cleaning' },
      { label: 'Bathroom Deep Cleaning', quantity: 2, unitName: 'Nos', rate: 750, heading: 'Cleaning' },
      { label: 'Sink / Drain Leakage Fix', quantity: 1, unitName: 'Job', rate: 600, heading: 'Plumbing' },
      { label: 'Flush Tank / Cistern Repair', quantity: 1, unitName: 'Nos', rate: 700, heading: 'Plumbing' },
      { label: 'Tile Grouting & Silicone Sealing', quantity: 1, unitName: 'Job', rate: 900, heading: 'Basic Repair' },
    ],
  },
  {
    id: 'monsoon-seepage',
    title: 'Monsoon & Seepage Check',
    subtitle: 'Exterior weatherproof coat, drain leak fix, crack patch & silicone seal',
    items: [
      { label: 'Exterior Weatherproof Painting', quantity: 300, unitName: 'Sq ft', rate: 28, heading: 'Painting' },
      { label: 'Sink / Drain Leakage Fix', quantity: 1, unitName: 'Job', rate: 600, heading: 'Plumbing' },
      { label: 'Wall Crack Patch & Touch-up', quantity: 1, unitName: 'Job', rate: 800, heading: 'Basic Repair' },
      { label: 'Tile Grouting & Silicone Sealing', quantity: 1, unitName: 'Job', rate: 900, heading: 'Basic Repair' },
    ],
  },
];

const UNIT_ALIASES: [RegExp, string][] = [
  [/\b(?:sq\.?\s*ft|sqft|sft|square\s*feet|square\s*foot)\b/i, 'Sq ft'],
  [/\b(?:nos?|no\.|pieces?|pcs|units?)\b/i, 'Nos'],
  [/\b(?:jobs?|lump\s*sum|ls)\b/i, 'Job'],
  [/\b(?:points?|pts?)\b/i, 'Point'],
  [/\b(?:rft|running\s*feet)\b/i, 'Rft'],
  [/\b(?:litres?|liters?|ltrs?)\b/i, 'Litres'],
  [/\b(?:kgs?|kilograms?)\b/i, 'Kg'],
];

function matchUnit(units: HeadingUnit[] = [], targetName = ''): HeadingUnit | null {
  const lower = String(targetName || '').trim().toLowerCase();
  if (!lower) return null;
  return units.find(unit => String(unit.name || '').trim().toLowerCase() === lower) || null;
}

function defaultUnitForHeading(units: HeadingUnit[] = [], headingName = ''): HeadingUnit | null {
  const preferredName = String(headingName || '').toLowerCase().includes('paint') ? 'Sq ft' : 'Job';
  return (
    matchUnit(units, preferredName) ||
    units.find(unit => /^(job|nos|no\.?|unit)$/i.test(String(unit.name || '').trim())) ||
    units[0] ||
    null
  );
}

export function buildMobileLineFromService({
  label,
  headingName,
  quantity,
  rate,
  unitName,
  matchedSuggestion,
  masters = {},
  saveToMaster = false,
}: {
  label: string;
  headingName: string;
  quantity: number | string;
  rate?: number | string;
  unitName?: string;
  matchedSuggestion?: SingleLineSuggestion | null;
  masters?: HeadingMasters;
  saveToMaster?: boolean;
}): ManualQuotationLine {
  const categories = masters.categories || [];
  const units = masters.units || [];
  const category = findCategoryByHeadingName(categories, headingName);
  const resolvedUnit =
    (matchedSuggestion?.defaultUnitId ? units.find(unit => String(unit.id) === String(matchedSuggestion.defaultUnitId)) : null) ||
    matchUnit(units, unitName) ||
    matchUnit(units, matchedSuggestion?.defaultUnitName) ||
    defaultUnitForHeading(units, headingName);

  const numericQty = Number(quantity);
  const resolvedQty = Number.isFinite(numericQty) && numericQty > 0 ? String(numericQty) : '1';
  const rawRate = rate !== undefined && rate !== '' ? rate : matchedSuggestion?.defaultRate;
  const numericRate = rawRate !== undefined && rawRate !== '' ? Number(rawRate) : 0;

  return {
    description: label.trim(),
    quantity: resolvedQty,
    rate: String(Number.isFinite(numericRate) && numericRate >= 0 ? numericRate : 0),
    unit: resolvedUnit ? String(resolvedUnit.id) : '',
    customUnit: resolvedUnit?.name || unitName || 'Job',
    serviceCategory: category ? String(category.id) : '',
    headingName,
    paintType: matchedSuggestion?.paintTypeId || '',
    serviceType: matchedSuggestion?.serviceTypeId || '',
    saveToMaster: Boolean(saveToMaster && !matchedSuggestion?.paintTypeId),
    discountType: 'FIXED',
    discountValue: '0',
  };
}

function parseSingleRawLine(rawLine: string, masters: HeadingMasters = {}): ManualQuotationLine | null {
  let text = String(rawLine || '').trim();
  if (!text) return null;

  text = text.replace(/^(?:[-*•]+|\d+[.)])\s+/, '').trim();
  if (!text) return null;

  let explicitRate = '';
  const rateMatch = text.match(/(?:\s*[@=]\s*(?:rs\.?|inr|₹)?|\s+-\s*(?:rs\.?|inr|₹)?|\s+(?:rs\.?|inr|₹))\s*(\d+(?:\.\d{1,2})?)\s*$/i);
  if (rateMatch && rateMatch.index !== undefined) {
    explicitRate = rateMatch[1] || '';
    text = text.slice(0, rateMatch.index).trim();
  }

  let quantity: number | null = null;
  let unitName = '';
  for (const [pattern, canonicalUnit] of UNIT_ALIASES) {
    const qtyUnitRegex = new RegExp(`(\\d+(?:\\.\\d+)?)\\s*${pattern.source}`, 'i');
    const match = text.match(qtyUnitRegex);
    if (match && match.index !== undefined) {
      quantity = Number(match[1]);
      unitName = canonicalUnit;
      text = `${text.slice(0, match.index)} ${text.slice(match.index + match[0].length)}`.replace(/\s+/g, ' ').trim();
      break;
    }
  }

  if (quantity === null) {
    const leadMatch = text.match(/^(\d+(?:\.\d+)?)\s*(?:x\b|\*)?\s+(.*)$/i);
    if (leadMatch) {
      const rest = (leadMatch[2] || '').trim();
      if (!/^(?:bhk|rk|floor|floors|coat|coats|way|inch|mm|cm)\b/i.test(rest)) {
        quantity = Number(leadMatch[1]);
        text = rest;
      }
    }
  }

  const label = text.replace(/^[-–—:\s]+|[-–—:\s]+$/g, '').trim();
  if (!label) return null;

  const suggestions = buildSingleLineSuggestions(masters);
  const lower = label.toLowerCase();
  const resolved = resolveSingleLineHeading(label, masters);
  const partialSuggestion =
    resolved.suggestion ||
    suggestions.find(
      entry => entry.label.toLowerCase().includes(lower) || lower.includes(entry.label.toLowerCase()),
    ) ||
    null;

  const headingName = partialSuggestion?.headingName || resolved.headingName;
  return buildMobileLineFromService({
    label,
    headingName,
    quantity: quantity ?? 1,
    rate: explicitRate,
    unitName,
    matchedSuggestion: partialSuggestion,
    masters,
  });
}

export function parseBatchServiceLines(rawText: string, masters: HeadingMasters = {}): ManualQuotationLine[] {
  const chunks = String(rawText || '')
    .split(/\r?\n|;/)
    .map(line => line.trim())
    .filter(Boolean);
  return chunks.map(line => parseSingleRawLine(line, masters)).filter((item): item is ManualQuotationLine => item !== null);
}

export function expandTurnkeyPack(packId: string, masters: HeadingMasters = {}): ManualQuotationLine[] {
  const pack = PROPERTY_TURNKEY_PACKS.find(entry => entry.id === packId);
  if (!pack) return [];
  const suggestions = buildSingleLineSuggestions(masters);
  return pack.items.map(item => {
    const matched = suggestions.find(entry => entry.label.toLowerCase() === item.label.toLowerCase()) || null;
    const headingName = matched?.headingName || item.heading;
    return buildMobileLineFromService({
      label: item.label,
      headingName,
      quantity: item.quantity,
      rate: matched?.defaultRate ? matched.defaultRate : item.rate,
      unitName: item.unitName,
      matchedSuggestion: matched,
      masters,
    });
  });
}
