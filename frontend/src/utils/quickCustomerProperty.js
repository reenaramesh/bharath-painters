export const PROPERTY_TYPES = [
  "1RK",
  "1BHK",
  "2BHK",
  "3BHK",
  "4BHK",
  "VILLA",
  "OFFICE",
  "COMMERCIAL",
  "INTERIOR",
  "EXTERIOR",
  "OTHER",
];

const UNIT_LENGTH_ERROR =
  "Shorten the flat or block/tower details. Separate the flat and block/tower with a comma.";

/**
 * Split a single combined "Flat, Block / Tower" string into Property model fields.
 * Mirrors backend max lengths (flat_number <= 50, block_name <= 100) and PropertyForm rules.
 */
export function splitUnitDetails(value = "") {
  const raw = String(value ?? "");
  const separator = raw.indexOf(",");
  let flat = separator < 0 ? raw.trim() : raw.slice(0, separator).trim();
  let block = separator < 0 ? "" : raw.slice(separator + 1).trim();
  // A single longer block/tower name fits the existing block field.
  if (separator < 0 && flat.length > 50 && flat.length <= 100) {
    block = flat;
    flat = "";
  }
  const error = flat.length > 50 || block.length > 100 ? UNIT_LENGTH_ERROR : "";
  return { flat_number: flat, block_name: block, error };
}

/**
 * Validate the minimal inline Customer & Property draft.
 * Returns a map of field errors keyed by field name without mutating or dropping input.
 */
export function validateQuickCustomerProperty(
  draft = {},
  { needCustomer = true, needProperty = true } = {},
) {
  const errors = {};

  if (needCustomer) {
    if (!String(draft.mobile ?? "").trim()) {
      errors.mobile = "Enter the customer's mobile number.";
    }
    const customerName = String(draft.customerName ?? "").trim();
    if (!customerName) {
      errors.customerName = "Enter the customer's name.";
    }
  }

  if (needProperty) {
    const propertyName = String(draft.propertyName ?? draft.name ?? "").trim();
    if (!propertyName) {
      errors.propertyName = "Enter the property or site name.";
    } else if (propertyName.length > 150) {
      errors.propertyName = "Keep the property name under 150 characters.";
    }

    if (!String(draft.address ?? "").trim()) {
      errors.address = "Enter the site address.";
    }

    if (draft.unitDetails !== undefined && String(draft.unitDetails).trim() !== "") {
      const parsed = splitUnitDetails(draft.unitDetails);
      if (parsed.error) {
        errors.unitDetails = parsed.error;
      }
    } else {
      const flat = String(draft.flat_number ?? "").trim();
      const block = String(draft.block_name ?? "").trim();
      if (flat.length > 50 || block.length > 100) {
        errors.unitDetails = UNIT_LENGTH_ERROR;
      }
    }
  }

  return errors;
}

/**
 * Build the POST /quotations/properties/ payload without server-owned fields.
 */
export function buildPropertyPayload(draft = {}, customerId) {
  const unit =
    draft.unitDetails !== undefined
      ? splitUnitDetails(draft.unitDetails)
      : {
          flat_number: String(draft.flat_number ?? "").trim(),
          block_name: String(draft.block_name ?? "").trim(),
        };

  const propertyType = String(draft.property_type ?? draft.propertyType ?? "OTHER").trim() || "OTHER";
  const measurementType = ["INTERIOR", "EXTERIOR"].includes(propertyType)
    ? propertyType
    : String(draft.measurement_type ?? draft.measurementType ?? "INTERIOR").trim() || "INTERIOR";
  const measurementUnit =
    String(draft.measurement_unit ?? draft.measurementUnit ?? "FEET").trim() || "FEET";

  return {
    customer: Number(customerId),
    name: String(draft.propertyName ?? draft.name ?? "").trim(),
    flat_number: unit.flat_number,
    block_name: unit.block_name,
    address: String(draft.address ?? "").trim(),
    city: String(draft.city ?? "").trim(),
    pincode: String(draft.pincode ?? "").trim(),
    property_type: propertyType,
    measurement_type: measurementType,
    measurement_unit: measurementUnit,
    google_maps_url: String(draft.google_maps_url ?? draft.googleMapsUrl ?? "").trim(),
  };
}
