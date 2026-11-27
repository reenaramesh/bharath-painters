import test from "node:test";
import assert from "node:assert/strict";
import { groupQuotationItems, groupQuotationItemsByHeading } from "./quotationHeadingGroups.js";

const masters = {
  categories: [
    { id: 1, name: "Painting" },
    { id: 2, name: "Cleaning" },
    { id: 3, name: "Carpentry" },
    { id: 4, name: "Plumbing" },
    { id: 5, name: "Basic Repair" },
  ],
  paintTypes: [],
  services: [],
  units: [{ id: 1, name: "Job" }],
};

test("groups mixed single-line items under canonical trade headings with subtotals", () => {
  const items = [
    { service_category: 4, description: "Tap replacement", quantity: 2, rate: "450" },
    { service_category: 1, description: "Bedroom emulsion", quantity: 100, rate: "20" },
    { custom_product_type: "Door hinge fix", description: "Door hinge fix", quantity: 1, rate: "500" },
    { service_category: 4, description: "Flush tank repair", quantity: 1, rate: "700" },
  ];

  const groups = groupQuotationItemsByHeading(items, masters, { discount_mode: "OVERALL" });
  assert.deepEqual(
    groups.map((g) => g.heading),
    ["Painting", "Carpentry", "Plumbing"],
  );
  assert.equal(groups[0].subtotal, 2000);
  assert.equal(groups[1].subtotal, 500);
  assert.equal(groups[2].subtotal, 1600);
  assert.deepEqual(groups[2].entries.map((e) => e.index), [0, 3]);
});

test("dual grouping switches cleanly between Trade and Room/Area and excludes unselected optional items from subtotals", () => {
  const items = [
    { service_category: 4, area_tag: "Kitchen", description: "Sink valve fix", quantity: 1, rate: "600", is_optional: false },
    { service_category: 1, area_tag: "Kitchen", description: "Kitchen ceiling", quantity: 1, rate: "1200", is_optional: true, customer_selected: false },
    { service_category: 2, area_tag: "Bathroom", description: "Bathroom wash", quantity: 2, rate: "750", is_optional: false },
  ];
  const byArea = groupQuotationItems(items, masters, { discount_mode: "OVERALL" }, "area");
  assert.deepEqual(byArea.map((g) => g.heading), ["Bathroom", "Kitchen"]);
  assert.equal(byArea[0].netTotal, 1500);
  assert.equal(byArea[1].netTotal, 600);
});
