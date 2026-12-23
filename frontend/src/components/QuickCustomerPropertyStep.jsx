import { useEffect, useId, useRef, useState } from "react";
import { ArrowRight, MapPin, Phone, UserCheck, UserRound } from "lucide-react";
import api from "../api/client";
import {
  PROPERTY_TYPES,
  buildPropertyPayload,
  splitUnitDetails,
  validateQuickCustomerProperty,
} from "../utils/quickCustomerProperty.js";

const initialDraft = {
  mobile: "",
  customerName: "",
  propertyName: "",
  address: "",
  unitDetails: "",
  city: "",
  pincode: "",
  property_type: "OTHER",
  measurement_type: "INTERIOR",
  measurement_unit: "FEET",
  google_maps_url: "",
};

function extractApiError(data, fallback) {
  if (!data) return fallback;
  if (typeof data === "string") {
    return data.trim().startsWith("<") ? fallback : data;
  }
  if (typeof data.detail === "string" && data.detail.trim()) return data.detail;
  if (typeof data.message === "string" && data.message.trim()) return data.message;
  const messages = Object.entries(data).flatMap(([field, value]) =>
    (Array.isArray(value) ? value : [value])
      .filter((entry) => typeof entry === "string" && entry.trim())
      .map((entry) =>
        ["detail", "non_field_errors"].includes(field)
          ? entry
          : `${["flat_number", "block_name"].includes(field) ? "Flat / Block / Tower" : field.replaceAll("_", " ")}: ${entry}`,
      ),
  );
  return messages.join(" ") || fallback;
}

export default function QuickCustomerPropertyStep({
  useMeasurements = true,
  onCreatedAndMeasure,
  onUseExistingCustomer,
  onCancel,
}) {
  const formId = useId();
  const optionalDetailsRef = useRef(null);
  const submittingRef = useRef(false);
  const unitEditedRef = useRef(false);
  const lastLookupUrlRef = useRef("");
  const mountedRef = useRef(true);

  const [draft, setDraft] = useState(initialDraft);
  const [resolvedCustomer, setResolvedCustomer] = useState(null);
  const [fieldErrors, setFieldErrors] = useState({});
  const [submitError, setSubmitError] = useState("");
  const [lookupNotice, setLookupNotice] = useState(null);
  const [busyStage, setBusyStage] = useState("");
  const [mapLoading, setMapLoading] = useState(false);
  const [mapError, setMapError] = useState("");
  const [mapSuccess, setMapSuccess] = useState("");

  useEffect(() => {
    mountedRef.current = true;
    api
      .get("/accounts/contractor-profile/")
      .then(({ data }) => {
        if (mountedRef.current && !unitEditedRef.current && data?.default_measurement_unit) {
          setDraft((current) => ({ ...current, measurement_unit: data.default_measurement_unit }));
        }
      })
      .catch(() => {});
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const isBusy = Boolean(busyStage);
  const busyLabel = {
    checking: "Checking mobile...",
    customer: "Saving customer...",
    property: "Saving property...",
    selecting: "Opening customer...",
  }[busyStage];

  function updateField(name, value) {
    if (name === "measurement_unit") unitEditedRef.current = true;
    setDraft((current) => ({
      ...current,
      [name]: value,
      ...(name === "property_type" && ["INTERIOR", "EXTERIOR"].includes(value)
        ? { measurement_type: value }
        : {}),
    }));
    setFieldErrors((current) => {
      if (!current[name] && !(name === "unitDetails" && current.unitDetails)) return current;
      const next = { ...current };
      delete next[name];
      return next;
    });
    setSubmitError("");
    if (name === "mobile") {
      setLookupNotice(null);
    }
  }

  async function fetchMapAddress(url = draft.google_maps_url.trim(), force = false) {
    if (!url || (!force && lastLookupUrlRef.current === url)) return;
    lastLookupUrlRef.current = url;
    setMapLoading(true);
    setMapError("");
    setMapSuccess("");
    try {
      const { data } = await api.post("/accounts/profile-card/projects/map-lookup/", { url });
      if (!mountedRef.current) return;
      setDraft((current) =>
        current.google_maps_url.trim() === url
          ? {
              ...current,
              propertyName: current.propertyName || data.apartment_community || "",
              address: data.address || current.address,
              city: data.city || current.city,
              pincode: data.pincode || current.pincode,
            }
          : current,
      );
      setMapSuccess("Location found. Check the details and save.");
    } catch (error) {
      if (!mountedRef.current) return;
      setMapError(
        extractApiError(
          error?.response?.data,
          "Could not read that location link. You can enter the address manually.",
        ),
      );
    } finally {
      if (mountedRef.current) setMapLoading(false);
    }
  }

  async function handleUseExistingMatch() {
    if (!lookupNotice?.customer || !lookupNotice.can_use || isBusy) return;
    setBusyStage("selecting");
    setSubmitError("");
    try {
      const customer = onUseExistingCustomer
        ? await onUseExistingCustomer(lookupNotice.customer)
        : lookupNotice.customer;
      if (!mountedRef.current) return;
      const chosen = customer || lookupNotice.customer;
      if (chosen.connection_status && chosen.connection_status !== "CONNECTED") {
        setLookupNotice({
          ...lookupNotice,
          customer: chosen,
          can_use: false,
        });
        return;
      }
      setResolvedCustomer(chosen);
      setLookupNotice(null);
      setFieldErrors((current) => {
        const next = { ...current };
        delete next.mobile;
        delete next.customerName;
        return next;
      });
    } catch (error) {
      if (!mountedRef.current) return;
      setSubmitError(
        error?.message && !error?.response?.data
          ? error.message
          : extractApiError(error?.response?.data, "Could not select this customer. Please retry."),
      );
    } finally {
      if (mountedRef.current) setBusyStage("");
    }
  }

  function clearResolvedCustomer() {
    setResolvedCustomer(null);
    setLookupNotice(null);
    setSubmitError("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (submittingRef.current || isBusy) return;

    const needCustomer = !resolvedCustomer;
    const errors = validateQuickCustomerProperty(draft, { needCustomer, needProperty: true });
    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors);
      if (errors.unitDetails && optionalDetailsRef.current) {
        optionalDetailsRef.current.open = true;
      }
      return;
    }

    if (needCustomer && (lookupNotice?.state === "UNAVAILABLE" || (lookupNotice?.state === "FOUND" && !lookupNotice.can_use))) {
      return;
    }

    submittingRef.current = true;
    setSubmitError("");

    try {
      let customer = resolvedCustomer;

      if (!customer) {
        setBusyStage("checking");
        const { data: lookup } = await api.post("/quotations/customers/lookup-contact/", {
          mobile: draft.mobile.trim(),
        });
        if (!mountedRef.current) return;

        if (lookup?.state === "FOUND") {
          setLookupNotice(lookup);
          return;
        }
        if (lookup?.state === "UNAVAILABLE") {
          setLookupNotice(lookup);
          return;
        }
        if (lookup?.state !== "NEW") {
          setSubmitError("Could not check this mobile number. Please retry.");
          return;
        }

        setBusyStage("customer");
        const { data: createdCustomer } = await api.post("/quotations/customers/", {
          name: draft.customerName.trim(),
          mobile: lookup.normalized_mobile || draft.mobile.trim(),
          only_if_new_contact: true,
        });
        if (!mountedRef.current) return;

        if (createdCustomer?.already_saved || createdCustomer?.connection_status !== "CONNECTED") {
          setLookupNotice({
            state: "FOUND",
            normalized_mobile: lookup.normalized_mobile || draft.mobile.trim(),
            customer: createdCustomer,
            can_use: createdCustomer?.connection_status === "CONNECTED",
          });
          return;
        }

        customer = createdCustomer;
        setResolvedCustomer(customer);
      }

      setBusyStage("property");
      const payload = buildPropertyPayload(draft, customer.id);
      const { data: createdProperty } = await api.post("/quotations/properties/", payload);
      if (!mountedRef.current) return;

      onCreatedAndMeasure?.({ customer, property: createdProperty });
    } catch (error) {
      if (!mountedRef.current) return;
      const data = error?.response?.data;
      if (data && typeof data === "object" && (data.flat_number || data.block_name || data.city || data.pincode || data.google_maps_url || data.property_type || data.measurement_unit)) {
        if (optionalDetailsRef.current) optionalDetailsRef.current.open = true;
      }
      setSubmitError(
        error?.message && !data
          ? error.message
          : extractApiError(data, "Could not save details. Please check the fields and retry."),
      );
    } finally {
      submittingRef.current = false;
      if (mountedRef.current) setBusyStage("");
    }
  }

  const inputClass =
    "mt-1.5 min-h-[44px] w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-base text-slate-900 outline-none focus:border-[#EA580C] focus:ring-2 focus:ring-orange-100";
  const unitWarning = draft.unitDetails ? splitUnitDetails(draft.unitDetails).error : "";
  const blockedByLookup =
    !resolvedCustomer &&
    (lookupNotice?.state === "UNAVAILABLE" ||
      (lookupNotice?.state === "FOUND" && !lookupNotice.can_use));

  return (
    <form
      id={formId}
      noValidate
      onSubmit={handleSubmit}
      onInvalidCapture={(event) => {
        const details = event.target.closest("details");
        if (details) details.open = true;
      }}
      aria-busy={isBusy}
      className="space-y-4 rounded-2xl border border-slate-200 bg-slate-50/70 p-4 sm:p-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm font-bold text-slate-900">
          Add customer &amp; site in one quick step
        </p>
        {onCancel && (
          <button
            type="button"
            disabled={isBusy}
            onClick={onCancel}
            className="min-h-[44px] px-2 text-xs font-semibold text-slate-600 hover:text-slate-900 disabled:opacity-50"
          >
            Back to existing
          </button>
        )}
      </div>

      {resolvedCustomer ? (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-200 bg-emerald-50 p-3.5">
          <div className="flex min-w-0 items-center gap-2.5">
            <UserCheck className="h-5 w-5 shrink-0 text-emerald-700" aria-hidden="true" />
            <div className="min-w-0">
              <p className="text-xs font-semibold text-emerald-800">Using saved customer</p>
              <p className="truncate text-sm font-bold text-slate-900">
                {resolvedCustomer.name}
                {resolvedCustomer.mobile ? ` · ${resolvedCustomer.mobile}` : ""}
              </p>
            </div>
          </div>
          <button
            type="button"
            disabled={isBusy}
            onClick={clearResolvedCustomer}
            className="min-h-[44px] rounded-lg px-3 text-xs font-bold text-emerald-800 hover:bg-emerald-100 disabled:opacity-50"
          >
            Change
          </button>
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="block text-sm font-semibold text-slate-800">
            Customer mobile *
            <span className="relative mt-1.5 block">
              <Phone
                aria-hidden="true"
                className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
              />
              <input
                type="tel"
                inputMode="tel"
                autoComplete="tel"
                disabled={isBusy}
                value={draft.mobile}
                onChange={(event) => updateField("mobile", event.target.value)}
                placeholder="e.g. 98765 43210"
                className={`${inputClass} mt-0 pl-10`}
                aria-invalid={Boolean(fieldErrors.mobile)}
              />
            </span>
            {fieldErrors.mobile && (
              <span role="alert" className="mt-1 block text-xs font-medium text-red-700">
                {fieldErrors.mobile}
              </span>
            )}
          </label>

          <label className="block text-sm font-semibold text-slate-800">
            Customer name *
            <span className="relative mt-1.5 block">
              <UserRound
                aria-hidden="true"
                className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
              />
              <input
                type="text"
                autoComplete="name"
                disabled={isBusy}
                value={draft.customerName}
                onChange={(event) => updateField("customerName", event.target.value)}
                placeholder="Customer full name"
                className={`${inputClass} mt-0 pl-10`}
                aria-invalid={Boolean(fieldErrors.customerName)}
              />
            </span>
            {fieldErrors.customerName && (
              <span role="alert" className="mt-1 block text-xs font-medium text-red-700">
                {fieldErrors.customerName}
              </span>
            )}
          </label>
        </div>
      )}

      {lookupNotice && !resolvedCustomer && (
        <div
          role={lookupNotice.state === "UNAVAILABLE" || !lookupNotice.can_use ? "alert" : "status"}
          className={`rounded-xl border p-3.5 text-sm ${
            lookupNotice.state === "FOUND" && lookupNotice.can_use
              ? "border-amber-200 bg-amber-50 text-amber-950"
              : "border-red-200 bg-red-50 text-red-800"
          }`}
        >
          {lookupNotice.state === "FOUND" ? (
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="min-w-0">
                <p className="font-bold">This mobile number is already saved</p>
                <p className="mt-0.5 break-words text-xs">
                  {lookupNotice.customer?.name} · {lookupNotice.customer?.mobile}
                </p>
                {!lookupNotice.can_use && (
                  <p className="mt-1 text-xs font-medium">
                    This customer is currently{" "}
                    {String(lookupNotice.customer?.connection_status || "unavailable")
                      .toLowerCase()
                      .replaceAll("_", " ")}{" "}
                    and cannot be used for a new quotation.
                  </p>
                )}
              </div>
              {lookupNotice.can_use && (
                <button
                  type="button"
                  disabled={isBusy}
                  onClick={handleUseExistingMatch}
                  className="inline-flex min-h-[44px] shrink-0 items-center justify-center rounded-xl bg-slate-900 px-4 py-2 text-xs font-bold text-white hover:bg-slate-800 disabled:opacity-50 bp-ui-action"
                >
                  Use existing customer
                </button>
              )}
            </div>
          ) : (
            <p className="font-medium">
              {lookupNotice.message || "This mobile number cannot be used right now."}
            </p>
          )}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        <label className="block text-sm font-semibold text-slate-800 sm:col-span-2">
          Property name *
          <input
            type="text"
            maxLength={150}
            disabled={isBusy}
            value={draft.propertyName}
            onChange={(event) => updateField("propertyName", event.target.value)}
            placeholder="e.g. Sunrise Apartments or Ramesh Villa"
            className={inputClass}
            aria-invalid={Boolean(fieldErrors.propertyName)}
          />
          {fieldErrors.propertyName && (
            <span role="alert" className="mt-1 block text-xs font-medium text-red-700">
              {fieldErrors.propertyName}
            </span>
          )}
        </label>

        <label className="block text-sm font-semibold text-slate-800 sm:col-span-2">
          Address *
          <textarea
            rows={2}
            disabled={isBusy}
            value={draft.address}
            onChange={(event) => updateField("address", event.target.value)}
            placeholder="Street, area, landmark"
            className={inputClass}
            aria-invalid={Boolean(fieldErrors.address)}
          />
          {fieldErrors.address && (
            <span role="alert" className="mt-1 block text-xs font-medium text-red-700">
              {fieldErrors.address}
            </span>
          )}
        </label>
      </div>

      <details ref={optionalDetailsRef} className="rounded-xl border border-slate-200 bg-white">
        <summary className="flex min-h-[44px] cursor-pointer items-center px-4 py-2.5 text-sm font-semibold text-slate-700">
          More details (optional)
        </summary>
        <div className="grid gap-4 border-t border-slate-200 p-4 sm:grid-cols-2">
          <label className="block text-sm font-medium text-slate-700 sm:col-span-2">
            Flat / Block / Tower
            <input
              type="text"
              maxLength={152}
              disabled={isBusy}
              value={draft.unitDetails}
              onChange={(event) => updateField("unitDetails", event.target.value)}
              placeholder="e.g. Flat 1204, Block B"
              className={inputClass}
              aria-invalid={Boolean(fieldErrors.unitDetails || unitWarning)}
            />
            {(fieldErrors.unitDetails || unitWarning) && (
              <span role="alert" className="mt-1 block text-xs font-medium text-red-700">
                {fieldErrors.unitDetails || unitWarning}
              </span>
            )}
          </label>

          <label className="block text-sm font-medium text-slate-700">
            City
            <input
              type="text"
              disabled={isBusy}
              value={draft.city}
              onChange={(event) => updateField("city", event.target.value)}
              placeholder="City"
              className={inputClass}
            />
          </label>

          <label className="block text-sm font-medium text-slate-700">
            Pincode
            <input
              type="text"
              inputMode="numeric"
              maxLength={10}
              disabled={isBusy}
              value={draft.pincode}
              onChange={(event) => updateField("pincode", event.target.value)}
              placeholder="e.g. 560038"
              className={inputClass}
            />
          </label>

          <label className="block text-sm font-medium text-slate-700">
            Property type
            <select
              disabled={isBusy}
              value={draft.property_type}
              onChange={(event) => updateField("property_type", event.target.value)}
              className={inputClass}
            >
              {PROPERTY_TYPES.map((type) => (
                <option key={type} value={type}>
                  {type}
                </option>
              ))}
            </select>
          </label>

          <label className="block text-sm font-medium text-slate-700">
            Measurement unit
            <select
              disabled={isBusy}
              value={draft.measurement_unit}
              onChange={(event) => updateField("measurement_unit", event.target.value)}
              className={inputClass}
            >
              <option value="FEET">Feet (ft)</option>
              <option value="METRES">Metres (m)</option>
            </select>
          </label>

          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-slate-700">
              Google Maps link
              <span className="relative mt-1.5 flex items-center">
                <MapPin
                  aria-hidden="true"
                  className="pointer-events-none absolute left-3.5 h-4 w-4 text-[#4285f4]"
                />
                <input
                  type="url"
                  disabled={isBusy}
                  value={draft.google_maps_url}
                  onChange={(event) => updateField("google_maps_url", event.target.value)}
                  onPaste={(event) => {
                    const pasted = event.clipboardData.getData("text").trim();
                    if (pasted) fetchMapAddress(pasted);
                  }}
                  onBlur={() => fetchMapAddress()}
                  placeholder="Paste a Google Maps place or pin link"
                  className={`${inputClass} mt-0 pl-10`}
                />
              </span>
            </label>
            <div className="mt-2 flex flex-wrap items-center gap-2">
              <a
                href="https://www.google.com/maps/"
                target="_blank"
                rel="noreferrer"
                className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-lg border border-slate-200 px-3 text-xs font-semibold text-[#4285f4] hover:bg-blue-50"
              >
                <MapPin className="h-4 w-4" aria-hidden="true" />
                Open Google Maps
              </a>
              <button
                type="button"
                disabled={!draft.google_maps_url.trim() || mapLoading || isBusy}
                onClick={() => fetchMapAddress(draft.google_maps_url.trim(), true)}
                className="min-h-[44px] rounded-lg border border-slate-300 bg-white px-4 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50 bp-ui-action"
              >
                {mapLoading ? "Finding..." : "Fill address from link"}
              </button>
            </div>
            {mapError && (
              <p role="alert" className="mt-2 text-xs text-red-700">
                {mapError}
              </p>
            )}
            {mapSuccess && (
              <p role="status" className="mt-2 text-xs text-emerald-700">
                {mapSuccess}
              </p>
            )}
          </div>
        </div>
      </details>

      {submitError && (
        <p role="alert" className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {submitError}
        </p>
      )}

      <div className="flex flex-col-reverse gap-2 sm:flex-row sm:items-center sm:justify-end">
        <button
          type="submit"
          disabled={isBusy || blockedByLookup}
          className="inline-flex min-h-[44px] w-full items-center justify-center gap-2 rounded-xl bg-[#EA580C] px-5 py-2.5 text-sm font-bold text-white shadow-sm transition hover:bg-[#C2410C] disabled:cursor-not-allowed disabled:opacity-60 sm:w-auto bp-ui-action"
        >
          {busyLabel || (useMeasurements ? "Save & Measure Rooms" : "Save Customer & Property")}
          {!isBusy && <ArrowRight className="h-4 w-4 shrink-0" aria-hidden="true" />}
        </button>
      </div>
    </form>
  );
}
