import test from "node:test";
import assert from "node:assert/strict";
import {
  buildPropertyPayload,
  splitUnitDetails,
  validateQuickCustomerProperty,
} from "./quickCustomerProperty.js";

test("rejects missing customer mobile and name when needCustomer is true", () => {
  const errors = validateQuickCustomerProperty(
    {
      mobile: "   ",
      customerName: "",
      propertyName: "Green Valley Villa",
      address: "12 MG Road",
    },
    { needCustomer: true, needProperty: true },
  );
  assert.ok(errors.mobile);
  assert.ok(errors.customerName);
  assert.equal(errors.propertyName, undefined);
  assert.equal(errors.address, undefined);
});

test("rejects missing property name and address when needProperty is true", () => {
  const errors = validateQuickCustomerProperty(
    {
      mobile: "9876543210",
      customerName: "Ramesh Kumar",
      propertyName: "",
      address: "  ",
    },
    { needCustomer: true, needProperty: true },
  );
  assert.equal(errors.mobile, undefined);
  assert.equal(errors.customerName, undefined);
  assert.ok(errors.propertyName);
  assert.ok(errors.address);
});

test("allows optional fields to stay empty", () => {
  const draft = {
    mobile: "9876543210",
    customerName: "Anitha Rao",
    propertyName: "Sunrise Apartments",
    address: "4th Cross, Indiranagar",
    flat_number: "",
    block_name: "",
    city: "",
    pincode: "",
    google_maps_url: "",
  };
  assert.deepEqual(
    validateQuickCustomerProperty(draft, { needCustomer: true, needProperty: true }),
    {},
  );
  const payload = buildPropertyPayload(draft, 17);
  assert.equal(payload.customer, 17);
  assert.equal(payload.name, "Sunrise Apartments");
  assert.equal(payload.address, "4th Cross, Indiranagar");
  assert.equal(payload.flat_number, "");
  assert.equal(payload.block_name, "");
  assert.equal(payload.city, "");
  assert.equal(payload.pincode, "");
  assert.equal(payload.google_maps_url, "");
  assert.equal("contractor" in payload, false);
  assert.equal("connection" in payload, false);
});

test("rejects oversized flat_number (>50) and block_name (>100)", () => {
  const longFlat = "F".repeat(51);
  const longBlock = "B".repeat(101);

  assert.ok(
    validateQuickCustomerProperty({
      mobile: "9876543210",
      customerName: "Vikram",
      propertyName: "Tower One",
      address: "Whitefield",
      unitDetails: `${longFlat}, Block A`,
    }).unitDetails,
  );

  assert.ok(
    validateQuickCustomerProperty({
      mobile: "9876543210",
      customerName: "Vikram",
      propertyName: "Tower One",
      address: "Whitefield",
      unitDetails: `Flat 101, ${longBlock}`,
    }).unitDetails,
  );

  assert.ok(
    validateQuickCustomerProperty({
      mobile: "9876543210",
      customerName: "Vikram",
      propertyName: "Tower One",
      address: "Whitefield",
      flat_number: longFlat,
    }).unitDetails,
  );

  assert.ok(
    validateQuickCustomerProperty({
      mobile: "9876543210",
      customerName: "Vikram",
      propertyName: "Tower One",
      address: "Whitefield",
      block_name: longBlock,
    }).unitDetails,
  );

  assert.deepEqual(splitUnitDetails("Flat 1204, Block B"), {
    flat_number: "Flat 1204",
    block_name: "Block B",
    error: "",
  });

  const longSingleBlock = "North Wing ".repeat(6).trim(); // 65 chars <= 100
  assert.deepEqual(splitUnitDetails(longSingleBlock), {
    flat_number: "",
    block_name: longSingleBlock,
    error: "",
  });
});

test("skips customer validation when selecting an existing customer", () => {
  const errors = validateQuickCustomerProperty(
    {
      mobile: "",
      customerName: "",
      propertyName: "Lakeview Home",
      address: "Jayanagar 4th Block",
    },
    { needCustomer: false, needProperty: true },
  );
  assert.deepEqual(errors, {});

  const missingProperty = validateQuickCustomerProperty(
    {
      mobile: "",
      customerName: "",
      propertyName: "",
      address: "",
    },
    { needCustomer: false, needProperty: true },
  );
  assert.equal(missingProperty.mobile, undefined);
  assert.equal(missingProperty.customerName, undefined);
  assert.ok(missingProperty.propertyName);
  assert.ok(missingProperty.address);
});
