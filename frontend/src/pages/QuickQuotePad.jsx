import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { CalendarCheck2, ChevronDown, ChevronUp, History, Save, Send, Trash2 } from "lucide-react";
import api from "../api/client";
import BackButton from "../components/BackButton";
import SearchableSelect from "../components/SearchableSelect";
import SingleLineServiceQuickAdd from "../components/SingleLineServiceQuickAdd";
import QuotationGroupingToggle from "../components/QuotationGroupingToggle";
import LineItemImageStrip from "../components/LineItemImageStrip";
import { LoadingState, PageHeader } from "../components/ui";
import { deleteQuotationLineItemImage, uploadStagedLineItemImage } from "../utils/lineItemImages.js";
import { COMMON_AREA_TAGS } from "../utils/batchServiceParser";
import { groupQuotationItems } from "../utils/quotationHeadingGroups";
import { costSplitBreakdown, quotationTotals } from "../utils/quotationPricing";
import { CORE_HEADINGS, findCategoryByHeadingName } from "../utils/serviceHeadingResolver";
import "./quick-quote-pad.css";

const money = (value) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number(value || 0));

const rowsOf = (res) => (Array.isArray(res?.data) ? res.data : res?.data?.results || []);
const PAID_BY = [["OWNER", "Owner"], ["TENANT", "Tenant"], ["SHARED", "50/50"]];

function headingOfItem(item, categories) {
  if (item._headingName) return item._headingName;
  const byId = categories.find((entry) => String(entry.id) === String(item.service_category));
  return byId?.name || item.custom_service_category || item.specification_details?.single_line_heading || "Basic Repair";
}

export default function QuickQuotePad() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const initialCustomer = searchParams.get("customer") || "";
  const initialProperty = searchParams.get("property") || "";
  const initialSiteVisit = searchParams.get("site_visit") || "";
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [customers, setCustomers] = useState([]);
  const [properties, setProperties] = useState([]);
  const [siteVisits, setSiteVisits] = useState([]);
  const [masters, setMasters] = useState({ categories: [], paintTypes: [], services: [], descriptions: [], units: [] });
  const [customerId, setCustomerId] = useState(initialCustomer);
  const [propertyId, setPropertyId] = useState(initialProperty);
  const [groupBy, setGroupBy] = useState("trade");
  const [defaultAreaTag, setDefaultAreaTag] = useState("General");
  const [defaultPaidBy, setDefaultPaidBy] = useState("OWNER");
  const [defaultOptional, setDefaultOptional] = useState(false);
  const [expanded, setExpanded] = useState({});
  const [photoBusyIndex, setPhotoBusyIndex] = useState(null);
  const [form, setForm] = useState({
    discount_mode: "OVERALL",
    discount_type: "FIXED",
    discount_value: "0",
    inspection_fee_credit: initialSiteVisit ? "499" : "0",
    linked_site_visit: initialSiteVisit,
    gst_mode: "GST_EXTRA",
    gst_percentage: "18",
    notes: "",
  });
  const [items, setItems] = useState([]);
  const [rateMemory, setRateMemory] = useState({ community_label: "", property_history: [], community_rates: [] });

  useEffect(() => {
    let active = true;
    Promise.allSettled([
      api.get("/quotations/customers/", { params: { include_saved: 1 } }),
      api.get("/quotations/properties/"),
      api.get("/quotations/service-categories/"),
      api.get("/quotations/paint-types/"),
      api.get("/quotations/service-types/"),
      api.get("/quotations/work-descriptions/"),
      api.get("/quotations/units/"),
      api.get("/quotations/site-visits/"),
    ]).then(([cRes, pRes, catRes, ptRes, svcRes, descRes, unitRes, visitRes]) => {
      if (!active) return;
      if (cRes.status === "fulfilled") setCustomers(rowsOf(cRes.value).filter((c) => c.connection_status === "CONNECTED"));
      if (pRes.status === "fulfilled") setProperties(rowsOf(pRes.value));
      if (visitRes.status === "fulfilled") setSiteVisits(rowsOf(visitRes.value));
      setMasters({
        categories: catRes.status === "fulfilled" ? rowsOf(catRes.value) : [],
        paintTypes: ptRes.status === "fulfilled" ? rowsOf(ptRes.value) : [],
        services: svcRes.status === "fulfilled" ? rowsOf(svcRes.value) : [],
        descriptions: descRes.status === "fulfilled" ? rowsOf(descRes.value) : [],
        units: unitRes.status === "fulfilled" ? rowsOf(unitRes.value) : [],
      });
      setLoading(false);
    });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!propertyId) {
      setRateMemory({ community_label: "", property_history: [], community_rates: [] });
      return undefined;
    }
    let active = true;
    api
      .get("/quotations/rate-memory/", { params: { property_id: propertyId } })
      .then(({ data }) => { if (active) setRateMemory(data); })
      .catch(() => { if (active) setRateMemory({ community_label: "", property_history: [], community_rates: [] }); });
    return () => { active = false; };
  }, [propertyId]);

  const customerProperties = useMemo(
    () => properties.filter((prop) => String(prop.customer?.id ?? prop.customer) === String(customerId)),
    [properties, customerId],
  );
  const customerSiteVisits = useMemo(
    () => siteVisits.filter((visit) =>
      String(visit.customer?.id ?? visit.customer) === String(customerId)
      && (!propertyId || !visit.property || String(visit.property) === String(propertyId))),
    [siteVisits, customerId, propertyId],
  );

  const totals = useMemo(() => quotationTotals(items, form), [items, form]);
  const split = useMemo(() => costSplitBreakdown(items, form), [items, form]);
  const grouped = useMemo(() => groupQuotationItems(items, masters, form, groupBy), [items, masters, form, groupBy]);

  const appendLines = (incoming) => {
    const stamped = (incoming || []).map((line) => ({
      ...line,
      area_tag: line.area_tag || (defaultAreaTag === "General" ? "" : defaultAreaTag),
      paid_by: line.paid_by || defaultPaidBy,
      is_optional: line.is_optional ?? defaultOptional,
      customer_selected: true,
      specification_details: {
        ...(line.specification_details || {}),
        ...(defaultAreaTag !== "General" ? { area_tag: defaultAreaTag } : {}),
      },
    }));
    setItems((current) => [...current, ...stamped]);
    setError("");
  };

  const applyMemoryRate = (entry) => {
    const category = findCategoryByHeadingName(masters.categories, entry.heading);
    appendLines([{
      service_category: entry.service_category || category?.id || "",
      custom_service_category: category ? "" : entry.heading,
      paint_type: entry.paint_type || "",
      service_type: entry.service_type || "",
      custom_product_type: entry.paint_type ? "" : entry.label,
      description: entry.label,
      calculation_method: "MANUAL",
      is_additional_service: !String(entry.heading || "").toLowerCase().includes("paint"),
      quantity: Number(entry.quantity || 1) || 1,
      unit: entry.unit_id ? String(entry.unit_id) : "",
      custom_unit: entry.unit_id ? "" : entry.unit_name || "Job",
      rate: String(entry.rate || "0"),
      area_tag: entry.area_tag || "",
      paid_by: entry.paid_by || defaultPaidBy,
      is_optional: defaultOptional,
      customer_selected: true,
      specification_details: {
        single_line_heading: entry.heading,
        ...(entry.area_tag ? { area_tag: entry.area_tag } : {}),
      },
      _headingName: entry.heading,
    }]);
  };

  const updateItem = (index, patch) =>
    setItems((current) => current.map((row, idx) => (idx === index ? { ...row, ...patch } : row)));

  const handleUploadRowPhotos = async (index, files) => {
    setPhotoBusyIndex(index);
    try {
      const uploaded = [];
      for (const file of files) {
        uploaded.push(await uploadStagedLineItemImage(file));
      }
      setItems((current) =>
        current.map((row, idx) => {
          if (idx !== index) return row;
          const nextImages = [...(row.images || []), ...uploaded].slice(0, 3);
          const nextStagedIds = [
            ...(row.staged_image_ids || []),
            ...uploaded.map((img) => img.id),
          ];
          return { ...row, images: nextImages, staged_image_ids: nextStagedIds };
        }),
      );
    } finally {
      setPhotoBusyIndex(null);
    }
  };

  const handleDeleteRowPhoto = async (index, img) => {
    setPhotoBusyIndex(index);
    try {
      if (img?.id) {
        try { await deleteQuotationLineItemImage(img.id); } catch { /* ignore */ }
      }
      setItems((current) =>
        current.map((row, idx) => {
          if (idx !== index) return row;
          return {
            ...row,
            images: (row.images || []).filter((entry) => entry.id !== img.id),
            staged_image_ids: (row.staged_image_ids || []).filter((id) => id !== img.id),
          };
        }),
      );
    } finally {
      setPhotoBusyIndex(null);
    }
  };

  const setItemHeading = (index, headingName) => {
    const category = findCategoryByHeadingName(masters.categories, headingName);
    updateItem(index, {
      service_category: category?.id || "",
      custom_service_category: category ? "" : headingName,
      _headingName: headingName,
      is_additional_service: !headingName.toLowerCase().includes("paint"),
      specification_details: { ...(items[index]?.specification_details || {}), single_line_heading: headingName },
    });
  };

  const saveQuote = async (submitAfterSave = false) => {
    if (!customerId) return setError("Choose a connected customer.");
    if (!propertyId) return setError("Choose a property for this quotation.");
    if (!items.length) return setError("Add at least one service line.");
    const badRow = items.findIndex((item) => !String(item.description || "").trim() || Number(item.quantity) <= 0 || Number(item.rate) < 0);
    if (badRow >= 0) return setError(`Line ${badRow + 1} needs a valid description, quantity, and rate.`);

    setSaving(true);
    setError("");
    try {
      const payload = {
        customer: Number(customerId),
        property: Number(propertyId),
        quotation_type: "MANUAL_LUMPSUM",
        group_by_mode: groupBy === "area" ? "AREA" : "TRADE",
        discount_mode: form.discount_mode,
        discount_type: form.discount_type,
        discount_value: form.discount_value || "0",
        inspection_fee_credit: form.inspection_fee_credit || "0",
        linked_site_visit: form.linked_site_visit ? Number(form.linked_site_visit) : null,
        gst_mode: form.gst_mode,
        gst_percentage: form.gst_mode === "NO_GST" ? "0" : form.gst_percentage || "18",
        notes: form.notes.trim(),
        rooms: [],
        items: items.map((item) => ({
          service_category: item.service_category ? Number(item.service_category) : null,
          custom_service_category: item.service_category ? "" : item.custom_service_category || item._headingName || "",
          save_service_category_to_master: Boolean(item.save_service_category_to_master),
          service_type: item.service_type ? Number(item.service_type) : null,
          paint_type: item.paint_type ? Number(item.paint_type) : null,
          custom_product_type: item.paint_type ? "" : item.custom_product_type || item.description,
          save_product_type_to_master: Boolean(item.save_product_type_to_master),
          description: String(item.description || "").trim(),
          calculation_method: "MANUAL",
          is_additional_service: Boolean(item.is_additional_service),
          quantity: item.quantity,
          unit: item.unit ? Number(item.unit) : null,
          custom_unit: item.unit ? "" : item.custom_unit || "Job",
          rate: item.rate,
          area_tag: item.area_tag || "",
          is_optional: Boolean(item.is_optional),
          customer_selected: item.is_optional ? item.customer_selected !== false : true,
          paid_by: item.paid_by || "OWNER",
          discount_type: item.discount_type || "FIXED",
          discount_value: item.discount_value || "0",
          staged_image_ids: (item.staged_image_ids || []).filter(Boolean),
          specification_details: item.specification_details || {},
        })),
      };
      const { data } = await api.post("/quotations/create/", payload);
      if (submitAfterSave) await api.post(`/quotations/${data.id}/submit/`);
      navigate(`/quotations/${data.id}`, { state: { draftSaved: !submitAfterSave } });
    } catch (err) {
      setError(
        err?.response?.data?.detail
          || Object.values(err?.response?.data || {}).flat().join(" ")
          || "Could not save quotation.",
      );
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingState label="Loading Live Quote Pad…" />;

  const memoryItems = [
    ...(rateMemory.property_history || []).map((entry) => ({ ...entry, _source: "This flat" })),
    ...(rateMemory.community_rates || []).map((entry) => ({ ...entry, _source: rateMemory.community_label || "Community" })),
  ];
  const canSave = !saving && items.length > 0;

  return (
    <div className="qqp quotation-measurement-page">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <BackButton fallback="/quotations" label="Back to quotations" />
        <Link to="/quotations/new-measured" className="text-xs font-semibold text-orange-700 hover:underline">
          Need to quote from saved room measurements? Switch to Measured Quote →
        </Link>
      </div>

      <PageHeader
        title="Quick Quote"
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Link to="/quotations/new-measured" className="bp-button bp-button-secondary bp-button-sm">
              Measured quote
            </Link>
            <QuotationGroupingToggle mode={groupBy} onChange={setGroupBy} />
          </div>
        }
      />

      {error && <p role="alert" className="qqp-alert">{error}</p>}

      <div className="qqp-layout">
        <div className="qqp-main">
          <section className="qqp-card" aria-labelledby="qqp-s1">
            <div className="qqp-card-head">
              <h2 className="qqp-step" id="qqp-s1"><span className="qqp-step-num">1</span>Customer &amp; property</h2>
            </div>
            <div className="qqp-card-body">
              <div className="qqp-fields">
                <div>
                  <SearchableSelect
                    label="Connected customer"
                    value={customerId}
                    placeholder="Search by name or mobile…"
                    options={customers.map((c) => ({ value: String(c.id), label: `${c.name}${c.mobile ? ` · ${c.mobile}` : ""}` }))}
                    onChange={(val) => {
                      setCustomerId(val);
                      const props = properties.filter((p) => String(p.customer?.id ?? p.customer) === String(val));
                      setPropertyId(props[0] ? String(props[0].id) : "");
                    }}
                  />
                </div>
                <label className="qqp-label">
                  Property
                  <select className="qqp-select" value={propertyId} disabled={!customerId} onChange={(e) => setPropertyId(e.target.value)}>
                    <option value="">{customerId ? "Select property…" : "Select a customer first"}</option>
                    {customerProperties.map((prop) => (
                      <option key={prop.id} value={prop.id}>
                        {prop.name || prop.property_type}{prop.flat_number ? ` (${prop.flat_number})` : ""}{prop.city ? ` · ${prop.city}` : ""}
                      </option>
                    ))}
                  </select>
                </label>
                <div>
                  <label className="qqp-label" htmlFor="qqp-credit">Inspection fee credit (₹)</label>
                  <input
                    id="qqp-credit"
                    className="qqp-input"
                    type="number"
                    inputMode="decimal"
                    min="0"
                    step="1"
                    value={form.inspection_fee_credit}
                    onChange={(e) => setForm((c) => ({ ...c, inspection_fee_credit: e.target.value }))}
                  />
                  <div className="qqp-chips" style={{ marginTop: 6 }}>
                    {[300, 500].map((amt) => (
                      <button key={amt} type="button" className="qqp-chip" aria-pressed={String(form.inspection_fee_credit) === String(amt)} onClick={() => setForm((c) => ({ ...c, inspection_fee_credit: String(amt) }))}>₹{amt}</button>
                    ))}
                  </div>
                  {customerSiteVisits.length > 0 && (
                    <label className="qqp-label" style={{ marginTop: 8 }}>
                      <span className="inline-flex items-center gap-1"><CalendarCheck2 className="h-3.5 w-3.5" aria-hidden="true" />Linked site visit</span>
                      <select className="qqp-select" value={form.linked_site_visit} onChange={(e) => setForm((c) => ({ ...c, linked_site_visit: e.target.value }))}>
                        <option value="">None</option>
                        {customerSiteVisits.map((visit) => (
                          <option key={visit.id} value={visit.id}>{visit.reference_no || `Visit #${visit.id}`} · {visit.scheduled_date}</option>
                        ))}
                      </select>
                    </label>
                  )}
                </div>
              </div>
            </div>
          </section>

          <section className="qqp-card" aria-labelledby="qqp-s2">
            <div className="qqp-card-head">
              <div>
                <h2 className="qqp-step" id="qqp-s2"><span className="qqp-step-num">2</span>Add services</h2>
              </div>
            </div>
            <div className="qqp-card-body">
              {memoryItems.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <p className="qqp-label" style={{ marginBottom: 6 }}><History className="mr-1 inline h-3.5 w-3.5" aria-hidden="true" />Reuse from this flat or community</p>
                  <div className="qqp-chips">
                    {memoryItems.slice(0, 10).map((entry, idx) => (
                      <button key={`${entry.id}-${idx}`} type="button" className="qqp-chip is-memory" onClick={() => applyMemoryRate(entry)}>
                        {entry.label} · ₹{entry.rate}/{entry.unit_name} · {entry._source}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              <div className="qqp-defaults">
                <div className="qqp-defaults-row">
                  <span className="qqp-defaults-title">Area</span>
                  {COMMON_AREA_TAGS.map((tag) => (
                    <button key={tag} type="button" className="qqp-chip" aria-pressed={defaultAreaTag === tag} onClick={() => setDefaultAreaTag(tag)}>{tag}</button>
                  ))}
                </div>
                <div className="qqp-defaults-row">
                  <span className="qqp-defaults-title">Paid by</span>
                  {PAID_BY.map(([val, lbl]) => (
                    <button key={val} type="button" className="qqp-chip" aria-pressed={defaultPaidBy === val} onClick={() => setDefaultPaidBy(val)}>{lbl}</button>
                  ))}
                  <button type="button" className="qqp-chip" aria-pressed={defaultOptional} onClick={() => setDefaultOptional((v) => !v)}>Optional add-on</button>
                </div>
              </div>

              <SingleLineServiceQuickAdd masters={masters} onAdd={(line) => appendLines([line])} onAddMany={appendLines} />
            </div>
          </section>

          <section className="qqp-card" aria-labelledby="qqp-s3">
            <div className="qqp-card-head">
              <h2 className="qqp-step" id="qqp-s3">
                <span className="qqp-step-num">3</span>Estimate · {items.length} {items.length === 1 ? "line" : "lines"}
              </h2>
            </div>
            <div className="qqp-card-body" style={{ display: "grid", gap: 16 }}>
              {grouped.length === 0 ? (
                <p className="qqp-empty">Nothing here yet. Add a service above and it will appear grouped by {groupBy === "area" ? "room / area" : "trade"}.</p>
              ) : grouped.map((group) => (
                <div key={group.heading} className="qqp-group">
                  <div className="qqp-group-head" data-trade={group.heading.toLowerCase()}>
                    <h3 className="qqp-group-title">{group.heading}</h3>
                    <span className="qqp-group-meta">{group.entries.length} {group.entries.length === 1 ? "item" : "items"} · {money(group.netTotal)}</span>
                  </div>
                  {group.entries.map(({ item, index, line }) => {
                    const open = Boolean(expanded[index]);
                    const heading = headingOfItem(item, masters.categories);
                    return (
                      <div key={`${index}-${item.description}`} className={`qqp-line${line.included === false ? " is-excluded" : ""}`}>
                        <div className="qqp-line-main">
                          <label className="qqp-label">
                            <span className="sr-only">Description line {index + 1}</span>
                            <input className="qqp-input" style={{ marginTop: 0 }} type="text" value={item.description || ""} onChange={(e) => updateItem(index, { description: e.target.value })} aria-label={`Description line ${index + 1}`} />
                          </label>
                          <div className="qqp-line-numbers">
                            <label className="qqp-label">Qty
                              <input className="qqp-input" type="number" inputMode="decimal" min="0.01" step="0.01" value={item.quantity} onChange={(e) => updateItem(index, { quantity: e.target.value })} />
                            </label>
                            <label className="qqp-label">Unit
                              <select className="qqp-select" value={item.unit || ""} onChange={(e) => updateItem(index, { unit: e.target.value, custom_unit: "" })}>
                                <option value="">{item.custom_unit || "Job"}</option>
                                {masters.units.map((u) => <option key={u.id} value={u.id}>{u.name}</option>)}
                              </select>
                            </label>
                            <label className="qqp-label">Rate (₹)
                              <input className="qqp-input" type="number" inputMode="decimal" min="0" step="0.01" value={item.rate} onChange={(e) => updateItem(index, { rate: e.target.value })} />
                            </label>
                          </div>
                          <output className="qqp-amount">{money(line.net)}</output>
                          <div className="qqp-line-actions">
                            <button type="button" className="qqp-icon-btn" aria-expanded={open} aria-label={`${open ? "Hide" : "Show"} details for line ${index + 1}`} onClick={() => setExpanded((c) => ({ ...c, [index]: !c[index] }))}>
                              {open ? <ChevronUp className="h-4 w-4" aria-hidden="true" /> : <ChevronDown className="h-4 w-4" aria-hidden="true" />}
                            </button>
                            <button type="button" className="qqp-icon-btn is-danger" aria-label={`Delete line ${index + 1}`} onClick={() => setItems((current) => current.filter((_, idx) => idx !== index))}>
                              <Trash2 className="h-4 w-4" aria-hidden="true" />
                            </button>
                          </div>
                        </div>
                        {!open && (item.is_optional || item.paid_by !== "OWNER" || item.area_tag || (item.images || []).length > 0) && (
                          <div className="qqp-line-tags">
                            {item.area_tag && <span className="qqp-tag">{item.area_tag}</span>}
                            {item.is_optional && <span className="qqp-tag is-optional">Optional</span>}
                            {item.paid_by === "TENANT" && <span className="qqp-tag is-tenant">Tenant</span>}
                            {item.paid_by === "SHARED" && <span className="qqp-tag is-tenant">50/50</span>}
                            {(item.images || []).length > 0 && (
                              <span className="qqp-tag">{item.images.length} photo{item.images.length === 1 ? "" : "s"}</span>
                            )}
                          </div>
                        )}
                        {(open || (item.images || []).length > 0) && (
                        <div className="mt-2 pt-2 border-t border-slate-100">
                          <LineItemImageStrip
                            images={item.images || []}
                            editable
                            compact
                            busy={photoBusyIndex === index}
                            itemLabel={item.description || `Line ${index + 1}`}
                            onUploadFiles={(files) => handleUploadRowPhotos(index, files)}
                            onDeleteImage={(img) => handleDeleteRowPhoto(index, img)}
                          />
                        </div>
                        )}
                        {open && (
                          <div className="qqp-details">
                            <label className="qqp-label">Trade heading
                              <select className="qqp-select" value={heading} onChange={(e) => setItemHeading(index, e.target.value)}>
                                {CORE_HEADINGS.map((h) => <option key={h} value={h}>{h}</option>)}
                              </select>
                            </label>
                            <label className="qqp-label">Room / area
                              <select className="qqp-select" value={item.area_tag || "General"} onChange={(e) => updateItem(index, { area_tag: e.target.value === "General" ? "" : e.target.value })}>
                                {COMMON_AREA_TAGS.map((tag) => <option key={tag} value={tag}>{tag}</option>)}
                              </select>
                            </label>
                            <label className="qqp-label">Paid by
                              <select className="qqp-select" value={item.paid_by || "OWNER"} onChange={(e) => updateItem(index, { paid_by: e.target.value })}>
                                {PAID_BY.map(([val, lbl]) => <option key={val} value={val}>{lbl}</option>)}
                              </select>
                            </label>
                            <label className="qqp-label">Scope
                              <select className="qqp-select" value={item.is_optional ? "optional" : "must"} onChange={(e) => updateItem(index, { is_optional: e.target.value === "optional" })}>
                                <option value="must">Must-do</option>
                                <option value="optional">Optional add-on</option>
                              </select>
                            </label>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              ))}
            </div>
          </section>
        </div>

        <aside className="qqp-rail" aria-label="Quotation summary">
          <div className="qqp-total">
            <span className="qqp-total-label">Grand total</span>
            <span className="qqp-total-value">{money(totals.total)}</span>
          </div>
          <section className="qqp-card">
            <dl className="qqp-summary">
              <div className="qqp-summary-row"><dt>Subtotal</dt><dd>{money(totals.subtotal)}</dd></div>
              {totals.discount > 0 && <div className="qqp-summary-row"><dt>Discount</dt><dd>- {money(totals.discount)}</dd></div>}
              {totals.inspectionCredit > 0 && <div className="qqp-summary-row is-credit"><dt>Inspection credit</dt><dd>- {money(totals.inspectionCredit)}</dd></div>}
              <div className="qqp-summary-row"><dt>GST</dt><dd>{money(totals.gst)}</dd></div>
              {split.hasOptionalItems && (
                <div className="qqp-summary-row"><dt>Optional selected</dt><dd>{money(split.optionalSelectedTotal)} / {money(split.optionalAvailableTotal)}</dd></div>
              )}
              {split.hasCostSplit && (
                <>
                  <div className="qqp-summary-row"><dt>Owner share</dt><dd>{money(split.ownerTotal)}</dd></div>
                  <div className="qqp-summary-row is-tenant"><dt>Tenant share</dt><dd>{money(split.tenantTotal)}</dd></div>
                </>
              )}
            </dl>
            {grouped.length > 0 && (
              <div className="qqp-rail-groups">
                <p className="qqp-rail-groups-title">
                  {groupBy === "area" ? "By room / area" : "By trade"}
                </p>
                {grouped.map((group) => (
                  <div key={group.heading} className="qqp-rail-group-row">
                    <span className="qqp-rail-group-name">
                      {groupBy !== "area" && (
                        <span className="qqp-trade-dot" data-trade={group.heading.toLowerCase()} aria-hidden="true" />
                      )}
                      {group.heading} ({group.entries.length})
                    </span>
                    <strong className="tabular-nums">{money(group.netTotal)}</strong>
                  </div>
                ))}
              </div>
            )}
            <div className="qqp-card-body" style={{ borderTop: "1px solid var(--bp-color-border)", display: "grid", gap: 12 }}>
              <label className="qqp-label">GST
                <select className="qqp-select" value={form.gst_mode} onChange={(e) => setForm((c) => ({ ...c, gst_mode: e.target.value }))}>
                  <option value="GST_EXTRA">Extra ({form.gst_percentage}%)</option>
                  <option value="GST_INCLUDED">Included ({form.gst_percentage}%)</option>
                  <option value="NO_GST">No GST</option>
                </select>
              </label>
              <label className="qqp-label">Overall discount (₹)
                <input className="qqp-input" type="number" inputMode="decimal" min="0" step="0.01" value={form.discount_value} onChange={(e) => setForm((c) => ({ ...c, discount_value: e.target.value }))} />
              </label>
              <label className="qqp-label">Notes
                <input className="qqp-input" type="text" value={form.notes} onChange={(e) => setForm((c) => ({ ...c, notes: e.target.value }))} placeholder="Handover remarks or warranty…" />
              </label>
            </div>
          </section>
          <div className="qqp-actions">
            <button type="button" className="qqp-btn is-primary" disabled={!canSave} onClick={() => saveQuote(true)}>
              <Send className="h-4 w-4" aria-hidden="true" />Save &amp; send
            </button>
            <button type="button" className="qqp-btn" disabled={!canSave} onClick={() => saveQuote(false)}>
              <Save className="h-4 w-4" aria-hidden="true" />{saving ? "Saving…" : "Save draft"}
            </button>
          </div>
        </aside>
      </div>

      <div className="qqp-mobile-bar">
        <div>
          <span className="qqp-total-label" style={{ display: "block" }}>Grand total</span>
          <strong style={{ fontSize: "1.125rem", fontVariantNumeric: "tabular-nums" }}>{money(totals.total)}</strong>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button type="button" className="qqp-btn" disabled={!canSave} onClick={() => saveQuote(false)}>
            <Save className="h-4 w-4" aria-hidden="true" />Draft
          </button>
          <button type="button" className="qqp-btn is-primary" disabled={!canSave} onClick={() => saveQuote(true)}>
            <Send className="h-4 w-4" aria-hidden="true" />Send
          </button>
        </div>
      </div>
    </div>
  );
}
