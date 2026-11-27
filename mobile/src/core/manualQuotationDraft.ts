export type ManualQuotationLine = {
  description: string;
  quantity: string;
  rate: string;
  unit?: string;
  customUnit?: string;
  serviceCategory?: string;
  headingName?: string;
  paintType?: string;
  serviceType?: string;
  saveToMaster?: boolean;
  areaTag?: string;
  isOptional?: boolean;
  customerSelected?: boolean;
  paidBy?: 'OWNER' | 'TENANT' | 'SHARED';
  discountType?: 'FIXED' | 'PERCENTAGE';
  discountValue?: string;
};

export type ManualQuotationDraft = {
  customer: string;
  property: string;
  items: ManualQuotationLine[];
  discountMode: 'OVERALL' | 'LINE' | 'BOTH';
  discountType: 'FIXED' | 'PERCENTAGE';
  discountValue: string;
  gstMode: 'GST_EXTRA' | 'GST_INCLUDED' | 'NO_GST';
  gstPercentage: string;
  notes: string;
  groupByMode?: 'TRADE' | 'AREA';
  inspectionFeeCredit?: string;
};

const positive = (raw: string) => Number.isFinite(Number(raw)) && Number(raw) > 0;
const nonNegative = (raw: string) => Number.isFinite(Number(raw)) && Number(raw) >= 0;

export function validateManualQuotationDraft(draft: ManualQuotationDraft): string {
  if (!/^\d+$/.test(draft.customer)) return 'Choose a connected customer.';
  if (!/^\d+$/.test(draft.property)) return 'Choose a property for this quotation.';
  if (!draft.items.length) return 'Add at least one quotation line.';
  for (const [index, item] of draft.items.entries()) {
    if (!item.description.trim()) return `Enter a description for line ${index + 1}.`;
    if (!positive(item.quantity)) return `Enter a quantity greater than zero for line ${index + 1}.`;
    if (!nonNegative(item.rate)) return `Enter a valid rate for line ${index + 1}.`;
    if (!nonNegative(item.discountValue || '0') || (item.discountType === 'PERCENTAGE' && Number(item.discountValue) > 100)) return `Enter a valid discount for line ${index + 1}.`;
  }
  if (!nonNegative(draft.discountValue)) return 'Enter a valid discount amount.';
  if (draft.inspectionFeeCredit && !nonNegative(draft.inspectionFeeCredit)) return 'Enter a valid inspection fee credit.';
  if (draft.gstMode !== 'NO_GST' && !nonNegative(draft.gstPercentage)) return 'Enter a valid GST percentage.';
  return '';
}

export type ManualQuotationPayloadItem = {
  description: string;
  calculation_method: 'MANUAL';
  quantity: string;
  rate: string;
  unit: number | null;
  custom_unit: string;
  discount_type: 'FIXED' | 'PERCENTAGE';
  discount_value: string;
  service_category?: number;
  custom_service_category?: string;
  service_type?: number;
  paint_type?: number;
  custom_product_type?: string;
  save_product_type_to_master?: boolean;
  is_additional_service?: boolean;
  area_tag?: string;
  is_optional?: boolean;
  customer_selected?: boolean;
  paid_by?: 'OWNER' | 'TENANT' | 'SHARED';
  specification_details?: { single_line_heading?: string; area_tag?: string };
};

/** Serialize user inputs only. The existing Django quotation serializer calculates all amounts. */
export function buildManualQuotationPayload(draft: ManualQuotationDraft) {
  const hasInspectionCredit = draft.inspectionFeeCredit !== undefined && Number(draft.inspectionFeeCredit || 0) > 0;
  return {
    customer: Number(draft.customer),
    property: Number(draft.property),
    quotation_type: 'MANUAL_LUMPSUM',
    rooms: [],
    ...(draft.groupByMode ? { group_by_mode: draft.groupByMode } : {}),
    ...(hasInspectionCredit ? { inspection_fee_credit: draft.inspectionFeeCredit } : {}),
    gst_mode: draft.gstMode,
    gst_percentage: draft.gstMode === 'NO_GST' ? '0' : draft.gstPercentage,
    discount_mode: draft.discountMode,
    discount_type: draft.discountType,
    discount_value: draft.discountValue,
    notes: draft.notes.trim(),
    items: draft.items.map((item): ManualQuotationPayloadItem => {
      const hasHeadingMeta = Boolean(
        item.headingName ||
          item.serviceCategory ||
          item.paintType ||
          item.serviceType ||
          item.saveToMaster ||
          item.areaTag ||
          item.isOptional ||
          item.paidBy,
      );
      const unitId = item.unit && /^\d+$/.test(item.unit) ? Number(item.unit) : null;
      const categoryId = item.serviceCategory && /^\d+$/.test(item.serviceCategory) ? Number(item.serviceCategory) : null;
      const serviceId = item.serviceType && /^\d+$/.test(item.serviceType) ? Number(item.serviceType) : null;
      const productId = item.paintType && /^\d+$/.test(item.paintType) ? Number(item.paintType) : null;
      const resolvedHeading = item.headingName?.trim() || '';
      const areaTag = item.areaTag?.trim() || '';
      return {
        description: item.description.trim(),
        calculation_method: 'MANUAL',
        quantity: item.quantity,
        rate: item.rate,
        unit: unitId,
        custom_unit: unitId ? '' : (item.customUnit?.trim() || 'Job'),
        discount_type: item.discountType || 'FIXED',
        discount_value: item.discountValue || '0',
        ...(hasHeadingMeta ? {
          ...(categoryId ? { service_category: categoryId } : {}),
          ...(!categoryId && resolvedHeading ? { custom_service_category: resolvedHeading } : {}),
          ...(serviceId ? { service_type: serviceId } : {}),
          ...(productId ? { paint_type: productId } : { custom_product_type: item.description.trim() }),
          ...(item.saveToMaster && !productId ? { save_product_type_to_master: true } : {}),
          ...(areaTag ? { area_tag: areaTag } : {}),
          ...(item.isOptional !== undefined ? { is_optional: Boolean(item.isOptional), customer_selected: item.customerSelected ?? true } : {}),
          ...(item.paidBy ? { paid_by: item.paidBy } : {}),
          ...(resolvedHeading || areaTag ? {
            is_additional_service: resolvedHeading ? !resolvedHeading.toLowerCase().includes('paint') : false,
            specification_details: {
              ...(resolvedHeading ? { single_line_heading: resolvedHeading } : {}),
              ...(areaTag ? { area_tag: areaTag } : {}),
            },
          } : {}),
        } : {}),
      };
    }),
  };
}
