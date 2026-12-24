import assert from "node:assert/strict";
import test from "node:test";
import {
  buildDashboardQuery,
  computeLineAmountPaisa,
  formatINR,
  groupItemsByArea,
  percentageOf,
  responsibilityMeta,
  severityMeta,
  summarizeInspectionItems,
} from "./propertyManagementFormat.js";

test("formatINR formats valid values and guards empty or invalid values", () => {
  assert.equal(formatINR(16500), "₹16,500");
  assert.equal(formatINR("1500.5", { decimals: 2 }), "₹1,500.50");
  assert.equal(formatINR(null), "₹0");
  assert.equal(formatINR("not-a-number"), "₹0");
});

test("severity and responsibility labels never expose raw enum strings", () => {
  assert.equal(severityMeta("SAFETY").label, "Safety Risk");
  assert.equal(severityMeta("URGENT").label, "Urgent");
  assert.equal(severityMeta("ROUTINE").label, "Routine");
  assert.equal(responsibilityMeta("OWNER").label, "Owner");
  assert.equal(responsibilityMeta("TENANT").label, "Tenant");
  assert.equal(responsibilityMeta("SHARED").label, "50/50 Split");
});

test("percentageOf handles zero, negative, and overflow safely", () => {
  assert.equal(percentageOf(50, 0), 0);
  assert.equal(percentageOf(-10, 100), 0);
  assert.equal(percentageOf(25, 100), 25);
  assert.equal(percentageOf(150, 100), 100);
});

test("summarizeInspectionItems uses exact paisa totals and groups by area", () => {
  const items = [
    { area_tag: "Living Room", severity: "ROUTINE", paid_by: "OWNER", quantity: "1.00", estimated_rate: "12000.00", images: [{ id: 1 }] },
    { area_tag: "Kitchen", severity: "SAFETY", paid_by: "TENANT", quantity: "2.00", estimated_rate: "750.00", images: [{ id: 2 }, { id: 3 }] },
    { area_tag: "Master Bathroom", severity: "URGENT", paid_by: "SHARED", quantity: "1.00", estimated_rate: "3000.00", images: [] },
    { area_tag: "Kitchen", severity: "ROUTINE", paid_by: "OWNER", quantity: "1.00", estimated_rate: "", images: [] },
  ];
  assert.equal(computeLineAmountPaisa("2.00", "750.00"), 150000);
  assert.equal(computeLineAmountPaisa("1.00", ""), null);

  const summary = summarizeInspectionItems(items);
  assert.deepEqual(summary, {
    totalFindings: 4,
    routineCount: 2,
    urgentCount: 1,
    safetyCount: 1,
    photoCount: 3,
    unpricedCount: 1,
    ownerTotal: 12000,
    tenantTotal: 1500,
    sharedTotal: 3000,
    estimatedTotal: 16500,
  });

  const grouped = groupItemsByArea(items);
  assert.equal(grouped.length, 3);
  assert.equal(grouped.find((g) => g.area === "Kitchen").items.length, 2);
});

test("buildDashboardQuery omits blanks and appends export=csv when requested", () => {
  assert.equal(buildDashboardQuery({ q: "  ", severity: "" }), "");
  assert.equal(
    buildDashboardQuery({ q: "Whitefield", severity: "SAFETY", paid_by: "TENANT", exportCsv: true }),
    "?q=Whitefield&severity=SAFETY&paid_by=TENANT&export=csv",
  );
});
