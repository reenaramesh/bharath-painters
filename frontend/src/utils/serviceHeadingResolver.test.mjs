import test from "node:test";
import assert from "node:assert/strict";
import {
  CORE_HEADINGS,
  buildSingleLineSuggestions,
  compareHeadingNames,
  inferHeadingFromText,
  resolveSingleLineHeading,
} from "./serviceHeadingResolver.js";

const masters = {
  categories: [
    { id: 1, name: "Painting" },
    { id: 2, name: "Cleaning" },
    { id: 3, name: "Carpentry" },
    { id: 4, name: "Plumbing" },
    { id: 5, name: "Basic Repair" },
  ],
  paintTypes: [
    { id: 10, name: "Tap / Faucet Replacement", service_category: 4, default_price: "450.00", default_unit: 2 },
    { id: 11, name: "Deep Home Cleaning", service_category: 2, default_price: "3500.00", default_unit: 3 },
    { id: 12, name: "Interior Emulsion Painting", service_category: 1, default_price: "22.00", default_unit: 1 },
  ],
  services: [],
  descriptions: [],
  units: [
    { id: 1, name: "Sq ft" },
    { id: 2, name: "Nos" },
    { id: 3, name: "Job" },
  ],
};

test("infers all 5 core property management headings from single-line text", () => {
  assert.equal(inferHeadingFromText("Asian Paints Royale Emulsion"), "Painting");
  assert.equal(inferHeadingFromText("Bathroom deep cleaning and degreasing"), "Cleaning");
  assert.equal(inferHeadingFromText("Main door hinge alignment"), "Carpentry");
  assert.equal(inferHeadingFromText("Kitchen sink pipe leakage fix"), "Plumbing");
  assert.equal(inferHeadingFromText("Wall crack patch and grout sealing"), "Basic Repair");
  assert.equal(inferHeadingFromText("Ceiling fan regulator & switch replacement"), "Electrical");
  assert.equal(inferHeadingFromText("Bathroom dampness seepage waterproofing"), "Waterproofing & Civil");
  assert.equal(inferHeadingFromText("Miscellaneous checkup"), "Basic Repair");
});

test("resolves exact master entries with default rate and unit", () => {
  const result = resolveSingleLineHeading("Tap / Faucet Replacement", masters);
  assert.equal(result.matchedFromMaster, true);
  assert.equal(result.headingId, 4);
  assert.equal(result.headingName, "Plumbing");
  assert.equal(result.suggestion.defaultRate, "450.00");
  assert.equal(result.suggestion.defaultUnitId, 2);
  assert.equal(result.suggestion.defaultUnitName, "Nos");
});

test("sorts core headings in canonical property management order", () => {
  const shuffled = ["Basic Repair", "Electrical", "Plumbing", "Painting", "Waterproofing & Civil", "Carpentry", "Cleaning"];
  assert.deepEqual([...shuffled].sort(compareHeadingNames), CORE_HEADINGS);
});

test("builds unified suggestions across masters", () => {
  const suggestions = buildSingleLineSuggestions(masters);
  assert.equal(suggestions.length, 3);
  assert.deepEqual(
    suggestions.map((entry) => entry.headingName),
    ["Painting", "Cleaning", "Plumbing"],
  );
});
