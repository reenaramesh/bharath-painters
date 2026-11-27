import test from "node:test";
import assert from "node:assert/strict";
import { expandTurnkeyPack, parseBatchServiceLines, PROPERTY_TURNKEY_PACKS } from "./batchServiceParser.js";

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
  ],
  services: [],
  descriptions: [],
  units: [
    { id: 1, name: "Sq ft" },
    { id: 2, name: "Nos" },
    { id: 3, name: "Job" },
    { id: 4, name: "Point" },
  ],
};

test("parses WhatsApp multi-line list into trade headings, quantities, units, and rates", () => {
  const text = `
    1. 2 bathroom tap leaks @ 500
    - 3x door hinge adjustment
    • 2 BHK deep cleaning
    Hall repainting 800 sqft @ 22
    Wall crack patch & touch-up - ₹900
  `;
  const parsed = parseBatchServiceLines(text, masters, { propertyRoomId: 7, name: "Master Suite" });
  assert.equal(parsed.length, 5);

  assert.equal(parsed[0].description, "bathroom tap leaks");
  assert.equal(parsed[0].quantity, 2);
  assert.equal(parsed[0].rate, "500");
  assert.equal(parsed[0]._headingName, "Plumbing");
  assert.equal(parsed[0].room_name, "Master Suite");

  assert.equal(parsed[1].description, "door hinge adjustment");
  assert.equal(parsed[1].quantity, 3);
  assert.equal(parsed[1]._headingName, "Carpentry");

  assert.equal(parsed[2].description, "2 BHK deep cleaning");
  assert.equal(parsed[2].quantity, 1);
  assert.equal(parsed[2]._headingName, "Cleaning");

  assert.equal(parsed[3].description, "Hall repainting");
  assert.equal(parsed[3].quantity, 800);
  assert.equal(parsed[3]._unitLabel, "Sq ft");
  assert.equal(parsed[3].rate, "22");
  assert.equal(parsed[3]._headingName, "Painting");

  assert.equal(parsed[4].description, "Wall crack patch & touch-up");
  assert.equal(parsed[4].rate, "900");
  assert.equal(parsed[4]._headingName, "Basic Repair");
});

test("expands turnkey property pack using master IDs and rates when matched", () => {
  const lines = expandTurnkeyPack(PROPERTY_TURNKEY_PACKS[0].id, masters);
  assert.equal(lines.length, 5);
  assert.deepEqual(
    lines.map((item) => item._headingName),
    ["Painting", "Cleaning", "Carpentry", "Plumbing", "Basic Repair"],
  );
  const cleaning = lines[1];
  assert.equal(cleaning.paint_type, 11);
  assert.equal(cleaning.rate, "3500");
  assert.equal(cleaning.unit, "3");
});
