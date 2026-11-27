import test from 'node:test';
import assert from 'node:assert/strict';
import {
  buildSingleLineSuggestions,
  compareHeadingNames,
  inferHeadingFromText,
  resolveSingleLineHeading,
  type HeadingMasters,
} from '../src/core/serviceHeadingResolver.ts';
import {
  expandTurnkeyPack,
  parseBatchServiceLines,
  PROPERTY_TURNKEY_PACKS,
} from '../src/core/batchServiceParser.ts';
import { groupQuotationItemsByHeading } from '../src/core/quotationHeadingGroups.ts';
import { buildManualQuotationPayload } from '../src/core/manualQuotationDraft.ts';
import { mapRecord } from '../src/core/moduleRecords.ts';

const masters: HeadingMasters = {
  categories: [
    { id: 1, name: 'Painting' },
    { id: 2, name: 'Cleaning' },
    { id: 3, name: 'Carpentry' },
    { id: 4, name: 'Plumbing' },
    { id: 5, name: 'Basic Repair' },
  ],
  paintTypes: [
    {
      id: 101,
      name: 'Interior Emulsion Painting',
      service_category: 1,
      service_category_name: 'Painting',
      default_price: '22.00',
      default_unit: 10,
      default_unit_name: 'Sq ft',
    },
    {
      id: 102,
      name: 'Tap / Faucet Replacement',
      service_category: 4,
      service_category_name: 'Plumbing',
      default_price: '450.00',
      default_unit: 11,
      default_unit_name: 'Nos',
    },
  ],
  services: [
    { id: 201, name: 'Deep Home Cleaning', category_master: 2 },
  ],
  units: [
    { id: 10, name: 'Sq ft' },
    { id: 11, name: 'Nos' },
    { id: 12, name: 'Job' },
    { id: 13, name: 'Point' },
  ],
};

test('infers all five property management trade headings and orders them canonically', () => {
  assert.equal(inferHeadingFromText('Royale interior emulsion coat'), 'Painting');
  assert.equal(inferHeadingFromText('Bathroom deep clean'), 'Cleaning');
  assert.equal(inferHeadingFromText('Cupboard hinge alignment'), 'Carpentry');
  assert.equal(inferHeadingFromText('Kitchen sink angle cock leak'), 'Plumbing');
  assert.equal(inferHeadingFromText('Curtain rod drill & crack patch'), 'Basic Repair');

  const sorted = ['Basic Repair', 'Plumbing', 'Painting', 'Cleaning', 'Carpentry'].sort(compareHeadingNames);
  assert.deepEqual(sorted, ['Painting', 'Cleaning', 'Carpentry', 'Plumbing', 'Basic Repair']);
});

test('resolves single-line master suggestions with default price and MOU', () => {
  const suggestions = buildSingleLineSuggestions(masters);
  assert.equal(suggestions.length, 3);
  const resolved = resolveSingleLineHeading('Tap / Faucet Replacement', masters);
  assert.equal(resolved.matchedFromMaster, true);
  assert.equal(resolved.headingName, 'Plumbing');
  assert.equal(resolved.suggestion?.defaultRate, '450.00');
  assert.equal(resolved.suggestion?.defaultUnitId, '11');
});

test('parses WhatsApp-style batch lines with inline qty, units, rates, and 2 BHK guard', () => {
  const parsed = parseBatchServiceLines(
    '1. Interior Emulsion Painting 800 sqft @ 22\n- 2 kitchen tap leak fixes @ 450\n3) 2 BHK deep cleaning Rs 3500',
    masters,
  );
  assert.equal(parsed.length, 3);
  assert.equal(parsed[0]!.headingName, 'Painting');
  assert.equal(parsed[0]!.quantity, '800');
  assert.equal(parsed[0]!.unit, '10');
  assert.equal(parsed[0]!.rate, '22');

  assert.equal(parsed[1]!.headingName, 'Plumbing');
  assert.equal(parsed[1]!.quantity, '2');
  assert.equal(parsed[1]!.rate, '450');

  assert.equal(parsed[2]!.headingName, 'Cleaning');
  assert.equal(parsed[2]!.quantity, '1');
  assert.match(parsed[2]!.description, /2 BHK deep cleaning/i);
  assert.equal(parsed[2]!.rate, '3500');
});

test('expands turnkey property packs across all 5 headings with master defaults', () => {
  assert.equal(PROPERTY_TURNKEY_PACKS.length, 4);
  const lines = expandTurnkeyPack('tenant-turnover', masters);
  assert.equal(lines.length, 5);
  assert.deepEqual(
    lines.map(line => line.headingName),
    ['Painting', 'Cleaning', 'Carpentry', 'Plumbing', 'Basic Repair'],
  );
  assert.equal(lines[0]!.paintType, '101');
  assert.equal(lines[0]!.rate, '22');
});

test('groups quotation detail items by trade heading and computes server-derived section subtotals', () => {
  const sections = groupQuotationItemsByHeading([
    { id: 1, description: 'Wall crack patch', quantity: '1', custom_unit: 'Job', rate: '800', net_amount: '800.00', specification_details: { single_line_heading: 'Basic Repair' } },
    { id: 2, description: 'Interior paint', service_category_name: 'Painting', quantity: '500', unit_name: 'Sq ft', rate: '20', amount: '10000.00' },
    { id: 3, description: 'Tap replacement', service_category_name: 'Plumbing', quantity: '2', unit_name: 'Nos', rate: '450', net_amount: '900.00' },
  ]);
  assert.deepEqual(sections.map(section => section.heading), ['Painting', 'Plumbing', 'Basic Repair']);
  assert.equal(sections[0]!.subtotal, 10000);
  assert.equal(sections[1]!.subtotal, 900);
  assert.equal(sections[2]!.subtotal, 800);
});

test('serializes single-line heading metadata for manual quotation creation when supplied', () => {
  const [line] = expandTurnkeyPack('tenant-turnover', masters);
  const payload = buildManualQuotationPayload({
    customer: '12',
    property: '19',
    items: [{ ...line!, saveToMaster: false, areaTag: 'Living Room', isOptional: true, customerSelected: true, paidBy: 'TENANT' }],
    discountMode: 'OVERALL',
    discountType: 'FIXED',
    discountValue: '0',
    gstMode: 'GST_EXTRA',
    gstPercentage: '18',
    groupByMode: 'AREA',
    inspectionFeeCredit: '500',
    notes: '',
  });
  assert.equal(payload.items[0]!.service_category, 1);
  assert.equal(payload.items[0]!.paint_type, 101);
  assert.equal(payload.items[0]!.unit, 10);
  assert.equal(payload.items[0]!.is_additional_service, false);
  assert.equal(payload.items[0]!.area_tag, 'Living Room');
  assert.equal(payload.items[0]!.is_optional, true);
  assert.equal(payload.items[0]!.paid_by, 'TENANT');
  assert.equal(payload.group_by_mode, 'AREA');
  assert.equal(payload.inspection_fee_credit, '500');
});

test('supports dual grouping by Room/Area and parses cost split on quotation detail records', () => {
  const areaSections = groupQuotationItemsByHeading(
    [
      { id: 1, description: 'Sink tap fix', area_tag: 'Kitchen', quantity: '1', rate: '450', amount: '450.00', paid_by: 'TENANT' },
      { id: 2, description: 'Optional coat', area_tag: 'Kitchen', quantity: '1', rate: '1200', amount: '1200.00', is_optional: true, customer_selected: false },
      { id: 3, description: 'Balcony wash', area_tag: 'Balcony', quantity: '1', rate: '600', amount: '600.00' },
    ],
    'area',
  );
  assert.deepEqual(areaSections.map(s => s.heading), ['Balcony', 'Kitchen']);
  assert.equal(areaSections[0]!.subtotal, 600);
  assert.equal(areaSections[1]!.subtotal, 450);

  const detail = mapRecord(
    {
      id: 99,
      quotation_number: 'BA-2026-0099',
      status: 'SENT',
      group_by_mode: 'AREA',
      inspection_fee_credit: '300.00',
      cost_split: { owner_total: '450.00', tenant_total: '150.00', core_total: '600.00', optional_selected_total: '0.00', optional_available_total: '0.00', inspection_credit_applied: '300.00', has_cost_split: true, has_optional_items: false },
      items: [{ id: 1, description: 'Sink fix', area_tag: 'Kitchen', quantity: '1', rate: '450', amount: '450.00' }],
    },
    'quotations',
  );
  assert.equal(detail.groupByMode, 'AREA');
  assert.equal(detail.groupedSectionsByArea![0]!.heading, 'Kitchen');
  assert.equal(detail.costSplit?.tenantTotal, '150.00');
});

test('supports dual Trade vs Area grouping, excludes unselected optional items, and serializes inspection credit & paid_by', () => {
  const byArea = groupQuotationItemsByHeading([
    { id: 1, description: 'Sink valve fix', area_tag: 'Kitchen', quantity: '1', rate: '600', net_amount: '600.00', paid_by: 'TENANT' },
    { id: 2, description: 'Ceiling repaint', area_tag: 'Kitchen', quantity: '1', rate: '1200', net_amount: '1200.00', is_optional: true, customer_selected: false },
    { id: 3, description: 'Deep wash', area_tag: 'Bathroom', quantity: '2', rate: '750', net_amount: '1500.00', paid_by: 'SHARED' },
  ], 'area');
  assert.deepEqual(byArea.map(section => section.heading), ['Bathroom', 'Kitchen']);
  assert.equal(byArea[0]!.subtotal, 1500);
  assert.equal(byArea[1]!.subtotal, 600);

  const payload = buildManualQuotationPayload({
    customer: '12',
    property: '19',
    groupByMode: 'AREA',
    inspectionFeeCredit: '500',
    items: [{
      description: 'Kitchen tap repair',
      quantity: '1',
      rate: '600',
      headingName: 'Plumbing',
      areaTag: 'Kitchen',
      paidBy: 'TENANT',
      isOptional: true,
      customerSelected: false,
    }],
    discountMode: 'OVERALL',
    discountType: 'FIXED',
    discountValue: '0',
    gstMode: 'GST_EXTRA',
    gstPercentage: '18',
    notes: '',
  });
  assert.equal(payload.group_by_mode, 'AREA');
  assert.equal(payload.inspection_fee_credit, '500');
  assert.equal(payload.items[0]!.area_tag, 'Kitchen');
  assert.equal(payload.items[0]!.paid_by, 'TENANT');
  assert.equal(payload.items[0]!.is_optional, true);
  assert.equal(payload.items[0]!.customer_selected, false);
});
