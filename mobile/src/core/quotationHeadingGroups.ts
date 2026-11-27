import { compareHeadingNames, inferHeadingFromText } from './serviceHeadingResolver.ts';

type RawRow = Record<string, unknown>;

export type GroupedQuotationEntry = {
  item: RawRow;
  index: number;
  description: string;
  summary: string;
  amount: number;
  included: boolean;
};

export type GroupedQuotationSection = {
  heading: string;
  entries: GroupedQuotationEntry[];
  subtotal: number;
};

const textValue = (value: unknown): string =>
  typeof value === 'string' || typeof value === 'number' ? String(value).trim() : '';

export function resolveQuotationItemHeading(item: RawRow): string {
  const explicit = textValue(item.service_category_name || item.custom_service_category);
  if (explicit) return explicit;

  const spec = item.specification_details && typeof item.specification_details === 'object'
    ? (item.specification_details as RawRow)
    : null;
  const specHeading = spec ? textValue(spec.single_line_heading) : '';
  if (specHeading) return specHeading;

  const serviceName = textValue(item.service_name);
  if (serviceName) return serviceName;

  const fallback = textValue(item.paint_type_name || item.custom_product_type || item.description);
  return inferHeadingFromText(fallback);
}

export function resolveQuotationItemArea(item: RawRow): string {
  const explicit = textValue(item.area_tag);
  if (explicit) return explicit;
  const spec = item.specification_details && typeof item.specification_details === 'object'
    ? (item.specification_details as RawRow)
    : null;
  const specArea = spec ? textValue(spec.area_tag) : '';
  if (specArea) return specArea;
  const room = textValue(item.room_name);
  if (room) return room;
  const areas = Array.isArray(item.included_areas) ? textValue(item.included_areas[0]) : '';
  return areas || 'General';
}

export function groupQuotationItemsByHeading(
  items: RawRow[] = [],
  mode: 'trade' | 'area' = 'trade',
): GroupedQuotationSection[] {
  const buckets = new Map<string, { heading: string; entries: GroupedQuotationEntry[]; subtotalCents: number }>();

  items.forEach((item, index) => {
    const heading = mode === 'area' ? resolveQuotationItemArea(item) : resolveQuotationItemHeading(item);
    const key = heading.toLowerCase();
    const isOptional = Boolean(item.is_optional);
    const included = !isOptional || item.customer_selected !== false;
    const paidBy = textValue(item.paid_by).toUpperCase();
    const areaTag = resolveQuotationItemArea(item);

    const badges: string[] = [];
    if (isOptional) badges.push(included ? 'Optional' : 'Optional · Excluded');
    if (paidBy === 'TENANT') badges.push('Tenant');
    else if (paidBy === 'SHARED') badges.push('50/50');
    if (mode === 'trade' && areaTag && areaTag.toLowerCase() !== 'general') badges.push(areaTag);

    const description =
      textValue(item.description || item.paint_type_name || item.custom_product_type || item.service_name) ||
      `Quotation line ${index + 1}`;
    const quantity = textValue(item.quantity);
    const unit = textValue(item.unit_name || item.custom_unit || item.unit);
    const rate = textValue(item.rate);
    const rawTotal = textValue(item.net_amount ?? item.amount);
    const numericTotal = Number(rawTotal);
    const safeTotal = Number.isFinite(numericTotal) ? numericTotal : 0;

    const summary = [
      quantity && `${quantity}${unit ? ` ${unit}` : ''}`,
      rate && `₹${rate}`,
      rawTotal && `₹${rawTotal}`,
      ...badges,
    ]
      .filter(Boolean)
      .join(' · ');

    if (!buckets.has(key)) {
      buckets.set(key, { heading, entries: [], subtotalCents: 0 });
    }
    const bucket = buckets.get(key)!;
    bucket.entries.push({
      item,
      index,
      description,
      summary,
      amount: safeTotal,
      included,
    });
    if (included) {
      bucket.subtotalCents += Math.round(safeTotal * 100);
    }
  });

  return [...buckets.values()]
    .sort((a, b) => {
      if (mode === 'area') {
        const aGen = a.heading.toLowerCase() === 'general';
        const bGen = b.heading.toLowerCase() === 'general';
        if (aGen !== bGen) return aGen ? 1 : -1;
        return a.heading.localeCompare(b.heading, undefined, { sensitivity: 'base' });
      }
      return compareHeadingNames(a.heading, b.heading);
    })
    .map(bucket => ({
      heading: bucket.heading,
      entries: bucket.entries,
      subtotal: bucket.subtotalCents / 100,
    }));
}
