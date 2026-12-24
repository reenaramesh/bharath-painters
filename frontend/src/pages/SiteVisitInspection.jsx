import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  AlertTriangle,
  Camera,
  CheckCircle2,
  ClipboardCheck,
  FilePlus2,
  MapPin,
  Plus,
  Printer,
  Trash2,
} from "lucide-react";
import api from "../api/client";
import BackButton from "../components/BackButton";
import LineItemImageStrip from "../components/LineItemImageStrip";
import { Button, ErrorState, LoadingState, PageHeader, SectionCard } from "../components/ui";
import { COMMON_AREA_TAGS } from "../utils/batchServiceParser.js";
import {
  MAX_LINE_ITEM_PHOTOS,
  deleteInspectionItemImage,
  uploadInspectionItemImage,
} from "../utils/lineItemImages.js";
import { CORE_HEADINGS, findCategoryByHeadingName } from "../utils/serviceHeadingResolver.js";

const TRADE_QUICK_PRESETS = {
  Painting: ["Interior Wall Touch-up", "Ceiling Repainting", "Full Room Putty & Emulsion"],
  Cleaning: ["Deep Bathroom Cleaning", "Kitchen Degreasing", "Full Flat Move-Out Clean"],
  Carpentry: ["Door Hinge / Alignment Fix", "Wardrobe Channel / Lock Repair", "Cabinet Shutter Fix"],
  Plumbing: ["Tap / Angle Cock Replacement", "Sink / Drain Pipe Leakage", "Flush Tank / Jet Spray Fix"],
  Electrical: ["Switch / Socket Replacement", "Ceiling Fan / Regulator Fix", "MCB / Light Fixture Repair"],
  "Waterproofing & Civil": ["Bathroom Tile Grouting & Seal", "Wall Dampness Treatment"],
  "Basic Repair": ["Wall Crack Patch & Touch-up", "Window Mesh / Curtains Fix"],
};

const SEVERITIES = [
  ["ROUTINE", "Routine", "bg-slate-100 text-slate-700"],
  ["URGENT", "Urgent", "bg-amber-100 text-amber-800"],
  ["SAFETY", "Safety Risk", "bg-red-100 text-red-800"],
];

const PAID_BY_OPTIONS = [
  ["OWNER", "Owner"],
  ["TENANT", "Tenant"],
  ["SHARED", "50/50 Split"],
];

const rowsOf = (res) => (Array.isArray(res?.data) ? res.data : res?.data?.results || []);

const extractApiError = (err, fallback) => {
  const data = err?.response?.data;
  if (typeof data === "string") return fallback;
  if (data && typeof data === "object") {
    if (typeof data.detail === "string" && data.detail.trim()) return data.detail;
    const joined = Object.values(data).flat().filter(Boolean).join(" ").trim();
    if (joined) return joined;
  }
  return fallback;
};

export default function SiteVisitInspection() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [visit, setVisit] = useState(null);
  const [items, setItems] = useState([]);
  const [masters, setMasters] = useState({ categories: [], units: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [savingItem, setSavingItem] = useState(false);
  const [buildingQuote, setBuildingQuote] = useState(false);
  const [busyPhotoItemId, setBusyPhotoItemId] = useState(null);

  const [areaTag, setAreaTag] = useState("Living Room");
  const [tradeName, setTradeName] = useState("Plumbing");
  const [description, setDescription] = useState("");
  const [severity, setSeverity] = useState("ROUTINE");
  const [quantity, setQuantity] = useState("1");
  const [unitId, setUnitId] = useState("");
  const [estimatedRate, setEstimatedRate] = useState("");
  const [paidBy, setPaidBy] = useState("OWNER");
  const [isOptional, setIsOptional] = useState(false);
  const [notes, setNotes] = useState("");
  const [pendingFiles, setPendingFiles] = useState([]);
  const [formError, setFormError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [visitRes, catRes, unitRes] = await Promise.all([
        api.get(`/quotations/site-visits/${id}/`),
        api.get("/quotations/service-categories/"),
        api.get("/quotations/units/"),
      ]);
      setVisit(visitRes.data);
      setItems(visitRes.data.inspection_items || []);
      const loadedUnits = rowsOf(unitRes);
      setMasters({
        categories: rowsOf(catRes),
        units: loadedUnits,
      });
      const defaultJob = loadedUnits.find((u) => /^(nos|job)$/i.test(String(u.name || "").trim())) || loadedUnits[0];
      setUnitId((prev) => prev || (defaultJob ? String(defaultJob.id) : ""));
    } catch (err) {
      setError(err?.response?.data?.detail || "Inspection details could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  const totalPhotos = useMemo(
    () => items.reduce((sum, entry) => sum + (entry.images?.length || 0), 0),
    [items],
  );

  const tradeChoices = useMemo(() => {
    const names = [...CORE_HEADINGS];
    masters.categories.forEach((cat) => {
      if (cat.name && !names.some((n) => n.toLowerCase() === cat.name.toLowerCase())) {
        names.push(cat.name);
      }
    });
    return names;
  }, [masters.categories]);

  const handleSelectTrade = (name) => {
    setTradeName(name);
    const lower = name.toLowerCase();
    const targetUnit = lower.includes("paint") || lower.includes("waterproof")
      ? masters.units.find((u) => /sq/i.test(u.name))
      : lower.includes("electr")
        ? masters.units.find((u) => /^(nos|point|job)$/i.test(u.name))
        : masters.units.find((u) => /^(nos|job)$/i.test(u.name));
    if (targetUnit) setUnitId(String(targetUnit.id));
  };

  const handlePendingPhotos = (event) => {
    const chosen = [...(event.target.files || [])].slice(0, MAX_LINE_ITEM_PHOTOS - pendingFiles.length);
    event.target.value = "";
    if (!chosen.length) return;
    setPendingFiles((prev) => [...prev, ...chosen].slice(0, MAX_LINE_ITEM_PHOTOS));
  };

  const addInspectionItem = async (event) => {
    event.preventDefault();
    if (savingItem) return;
    const desc = description.trim();
    if (!desc) {
      setFormError("Describe the issue or work needed for this line item.");
      return;
    }
    setSavingItem(true);
    setFormError("");
    try {
      const cat = findCategoryByHeadingName(masters.categories, tradeName);
      const { data: created } = await api.post(`/quotations/site-visits/${id}/inspection-items/`, {
        area_tag: areaTag.trim() || "General",
        service_category: cat?.id || null,
        custom_service_category: cat ? "" : tradeName,
        description: desc,
        severity,
        quantity: quantity || "1",
        unit: unitId ? Number(unitId) : null,
        estimated_rate: estimatedRate === "" ? null : estimatedRate,
        paid_by: paidBy,
        is_optional: isOptional,
        notes: notes.trim(),
      });

      const uploadedPhotos = [];
      for (const file of pendingFiles.slice(0, MAX_LINE_ITEM_PHOTOS)) {
        uploadedPhotos.push(await uploadInspectionItemImage(created.id, file));
      }
      setItems((prev) => [...prev, { ...created, images: uploadedPhotos }]);
      setDescription("");
      setQuantity("1");
      setEstimatedRate("");
      setNotes("");
      setIsOptional(false);
      setSeverity("ROUTINE");
      setPendingFiles([]);
    } catch (err) {
      setFormError(extractApiError(err, "Could not save inspection line item."));
    } finally {
      setSavingItem(false);
    }
  };

  const uploadMorePhotos = async (itemId, files) => {
    setBusyPhotoItemId(itemId);
    try {
      const added = [];
      for (const file of files) {
        added.push(await uploadInspectionItemImage(itemId, file));
      }
      setItems((prev) =>
        prev.map((row) =>
          row.id === itemId ? { ...row, images: [...(row.images || []), ...added].slice(0, MAX_LINE_ITEM_PHOTOS) } : row,
        ),
      );
    } finally {
      setBusyPhotoItemId(null);
    }
  };

  const removePhoto = async (itemId, img) => {
    setBusyPhotoItemId(itemId);
    try {
      await deleteInspectionItemImage(img.id);
      setItems((prev) =>
        prev.map((row) =>
          row.id === itemId ? { ...row, images: (row.images || []).filter((p) => p.id !== img.id) } : row,
        ),
      );
    } finally {
      setBusyPhotoItemId(null);
    }
  };

  const removeItem = async (itemId) => {
    try {
      await api.delete(`/quotations/site-visits/${id}/inspection-items/${itemId}/`);
      setItems((prev) => prev.filter((row) => row.id !== itemId));
    } catch {
      setError("Line item could not be removed.");
    }
  };

  const buildQuotation = async () => {
    if (!items.length || buildingQuote) return;
    setBuildingQuote(true);
    setError("");
    try {
      const { data } = await api.post(`/quotations/site-visits/${id}/build-quotation/`, {
        group_by_mode: "AREA",
      });
      navigate(`/quotations/${data.id}/edit`, { state: { fromInspection: id } });
    } catch (err) {
      setError(extractApiError(err, "Could not build quotation from inspection."));
      setBuildingQuote(false);
    }
  };

  if (loading) return <LoadingState label="Loading property inspection..." />;
  if (error && !visit) return <ErrorState message={error} onRetry={load} />;

  return (
    <div className="mx-auto max-w-4xl space-y-5 pb-12">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <BackButton fallback="/site-visits" label="Back to Site Visits" />
        {visit?.property && (
          <Link
            to={`/properties/${visit.property}`}
            className="text-xs font-semibold text-indigo-700 hover:underline"
          >
            Open Property Record →
          </Link>
        )}
      </div>

      <PageHeader
        eyebrow={`Site Inspection · ${visit?.reference_no || ""}`}
        title={visit?.property_name || visit?.opportunity_title || "Property Inspection"}
        description={`${visit?.customer_name || "Customer"}${visit?.scheduled_date ? ` · Visit ${visit.scheduled_date}` : ""} · ${items.length} line item${items.length === 1 ? "" : "s"} · ${totalPhotos} photo${totalPhotos === 1 ? "" : "s"}`}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Link
              to={`/site-visits/${id}/report`}
              className="inline-flex min-h-[44px] items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-semibold text-slate-800 hover:bg-slate-50"
            >
              <Printer className="h-4 w-4" aria-hidden="true" />
              <span>Printable Report</span>
            </Link>
            <Button
              type="button"
              disabled={!items.length || buildingQuote}
              loading={buildingQuote}
              onClick={buildQuotation}
            >
              <FilePlus2 className="h-4 w-4" aria-hidden="true" />
              {buildingQuote ? "Building Quotation..." : `Build Quotation (${items.length})`}
            </Button>
          </div>
        }
      />

      {error && (
        <p role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </p>
      )}

      <SectionCard
        title="Add Inspection Line Item & Photo"
        description="Log each room defect or service need with its inspection photo so it carries straight into the quotation."
      >
        <form onSubmit={addInspectionItem} className="space-y-4">
          {formError && (
            <p role="alert" className="rounded-xl bg-red-50 px-3.5 py-2.5 text-sm font-medium text-red-700">
              {formError}
            </p>
          )}

          <div>
            <p className="mb-1.5 text-xs font-bold uppercase tracking-wide text-slate-500">
              1. Room / Area
            </p>
            <div className="flex flex-wrap gap-1.5">
              {COMMON_AREA_TAGS.map((tag) => (
                <button
                  key={tag}
                  type="button"
                  aria-pressed={areaTag === tag}
                  onClick={() => setAreaTag(tag)}
                  className={`min-h-[40px] rounded-full border px-3 text-xs font-semibold transition ${
                    areaTag === tag
                      ? "border-slate-900 bg-slate-900 text-white"
                      : "border-slate-200 bg-white text-slate-700 hover:border-slate-400"
                  }`}
                >
                  {tag}
                </button>
              ))}
            </div>
          </div>

          <div>
            <p className="mb-1.5 text-xs font-bold uppercase tracking-wide text-slate-500">
              2. Trade / Service Category
            </p>
            <div className="flex flex-wrap gap-1.5">
              {tradeChoices.map((name) => (
                <button
                  key={name}
                  type="button"
                  aria-pressed={tradeName === name}
                  onClick={() => handleSelectTrade(name)}
                  className={`min-h-[40px] rounded-full border px-3 text-xs font-semibold transition ${
                    tradeName === name
                      ? "border-indigo-600 bg-indigo-600 text-white"
                      : "border-slate-200 bg-white text-slate-700 hover:border-indigo-400"
                  }`}
                >
                  {name}
                </button>
              ))}
            </div>
            {(TRADE_QUICK_PRESETS[tradeName] || []).length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {TRADE_QUICK_PRESETS[tradeName].map((preset) => (
                  <button
                    key={preset}
                    type="button"
                    onClick={() => setDescription(preset)}
                    className="min-h-[36px] rounded-lg border border-indigo-200 bg-indigo-50/70 px-2.5 text-xs font-semibold text-indigo-800 hover:bg-indigo-100"
                  >
                    + {preset}
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <label className="block text-sm font-semibold sm:col-span-2">
              Work / Defect Description *
              <input
                type="text"
                required
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder={`e.g. ${TRADE_QUICK_PRESETS[tradeName]?.[0] || "Tap leak near kitchen sink"}`}
                className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm bp-ui-control"
              />
            </label>

            <label className="block text-sm font-semibold">
              Quantity
              <input
                type="number"
                inputMode="decimal"
                min="0.01"
                step="0.01"
                value={quantity}
                onChange={(e) => setQuantity(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm bp-ui-control"
              />
            </label>

            <label className="block text-sm font-semibold">
              Unit
              <select
                value={unitId}
                onChange={(e) => setUnitId(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm bp-ui-control"
              >
                {masters.units.map((u) => (
                  <option key={u.id} value={String(u.id)}>
                    {u.name}
                  </option>
                ))}
              </select>
            </label>

            <label className="block text-sm font-semibold">
              Estimated Rate ₹ (optional)
              <input
                type="number"
                inputMode="decimal"
                min="0"
                step="0.01"
                placeholder="Can enter later in Quotation"
                value={estimatedRate}
                onChange={(e) => setEstimatedRate(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm bp-ui-control"
              />
            </label>

            <label className="block text-sm font-semibold">
              Paid By / Cost Split
              <select
                value={paidBy}
                onChange={(e) => setPaidBy(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm bp-ui-control"
              >
                {PAID_BY_OPTIONS.map(([val, lbl]) => (
                  <option key={val} value={val}>
                    {lbl}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-bold uppercase tracking-wide text-slate-500">Priority:</span>
              {SEVERITIES.map(([val, lbl, cls]) => (
                <button
                  key={val}
                  type="button"
                  aria-pressed={severity === val}
                  onClick={() => setSeverity(val)}
                  className={`min-h-[38px] rounded-full px-3 text-xs font-bold ${
                    severity === val ? "ring-2 ring-slate-900 " + cls : "bg-slate-50 text-slate-600 border border-slate-200"
                  }`}
                >
                  {lbl}
                </button>
              ))}
            </div>
            <label className="inline-flex min-h-[44px] cursor-pointer items-center gap-2 text-sm font-semibold text-slate-700">
              <input
                type="checkbox"
                checked={isOptional}
                onChange={(e) => setIsOptional(e.target.checked)}
                className="h-4 w-4 accent-indigo-600"
              />
              Mark as Optional Add-on
            </label>
          </div>

          <div className="rounded-xl border border-dashed border-indigo-300 bg-indigo-50/50 p-3.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="text-sm font-bold text-slate-900">
                  Defect / Inspection Photos ({pendingFiles.length}/{MAX_LINE_ITEM_PHOTOS})
                </p>
                <p className="text-xs text-slate-600">
                  Snap photo now so it attaches automatically to this quotation line item.
                </p>
              </div>
              {pendingFiles.length < MAX_LINE_ITEM_PHOTOS && (
                <label className="inline-flex min-h-[44px] cursor-pointer items-center gap-2 rounded-xl bg-indigo-600 px-4 text-xs font-bold text-white hover:bg-indigo-700">
                  <Camera className="h-4 w-4" aria-hidden="true" />
                  <span>Capture / Select Photo</span>
                  <input
                    type="file"
                    accept="image/*"
                    capture="environment"
                    multiple
                    onChange={handlePendingPhotos}
                    className="sr-only"
                  />
                </label>
              )}
            </div>
            {pendingFiles.length > 0 && (
              <div className="mt-2.5 flex flex-wrap gap-2">
                {pendingFiles.map((file, idx) => (
                  <div
                    key={`${file.name}-${idx}`}
                    className="flex items-center gap-2 rounded-lg border border-indigo-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-800"
                  >
                    <span className="max-w-[140px] truncate">{file.name}</span>
                    <button
                      type="button"
                      onClick={() => setPendingFiles((prev) => prev.filter((_, i) => i !== idx))}
                      aria-label={`Remove ${file.name}`}
                      className="text-red-600 hover:text-red-800"
                    >
                      <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          <label className="block text-sm font-semibold">
            Inspector Notes (optional)
            <input
              type="text"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="e.g. Tenant agreed to 50/50 split; replace valve inside concealed box"
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm bp-ui-control"
            />
          </label>

          <div className="flex justify-end">
            <Button type="submit" loading={savingItem} disabled={savingItem || !description.trim()}>
              <Plus className="h-4 w-4" aria-hidden="true" />
              {savingItem ? "Saving Line Item..." : "Add to Inspection Checklist"}
            </Button>
          </div>
        </form>
      </SectionCard>

      <SectionCard
        title={`Captured Inspection Line Items (${items.length})`}
        description="Review photos or snap additional evidence per line item before building the quotation."
      >
        {!items.length ? (
          <div className="rounded-xl border border-dashed border-slate-200 p-8 text-center text-sm text-slate-500">
            <ClipboardCheck className="mx-auto mb-2 h-8 w-8 text-slate-400" aria-hidden="true" />
            No items inspected yet. Log your first room issue above.
          </div>
        ) : (
          <ul className="space-y-3">
            {items.map((item, idx) => (
              <li
                key={item.id}
                className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 flex-1 space-y-1">
                    <div className="flex flex-wrap items-center gap-1.5 text-xs">
                      <span className="rounded-md bg-slate-900 px-2 py-0.5 font-bold text-white">
                        #{idx + 1}
                      </span>
                      <span className="inline-flex items-center gap-1 rounded-md bg-slate-100 px-2 py-0.5 font-semibold text-slate-700">
                        <MapPin className="h-3 w-3" aria-hidden="true" />
                        {item.area_tag}
                      </span>
                      <span className="rounded-md bg-indigo-50 px-2 py-0.5 font-bold text-indigo-700">
                        {item.service_category_name}
                      </span>
                      {item.severity !== "ROUTINE" && (
                        <span className="inline-flex items-center gap-1 rounded-md bg-amber-100 px-2 py-0.5 font-bold text-amber-800">
                          <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                          {item.severity === "SAFETY" ? "Safety Risk" : "Urgent"}
                        </span>
                      )}
                      {item.paid_by !== "OWNER" && (
                        <span className="rounded-md bg-sky-50 px-2 py-0.5 font-bold text-sky-800">
                          {item.paid_by === "TENANT" ? "Tenant" : "50/50 Split"}
                        </span>
                      )}
                    </div>
                    <p className="text-sm font-bold text-slate-950">{item.description}</p>
                    <p className="text-xs text-slate-600 tabular-nums">
                      Qty: <strong>{item.quantity} {item.unit_name}</strong>
                      {item.estimated_rate ? ` · Est. ₹${item.estimated_rate}` : " · Rate to be finalized in quotation"}
                    </p>
                    {item.notes && <p className="text-xs text-slate-500">{item.notes}</p>}
                  </div>
                  <button
                    type="button"
                    onClick={() => removeItem(item.id)}
                    aria-label={`Delete inspected item ${item.description}`}
                    className="grid h-11 w-11 place-items-center rounded-xl border border-red-200 text-red-600 hover:bg-red-50"
                  >
                    <Trash2 className="h-4 w-4" aria-hidden="true" />
                  </button>
                </div>

                <LineItemImageStrip
                  images={item.images || []}
                  editable
                  busy={busyPhotoItemId === item.id}
                  itemLabel={item.description}
                  onUploadFiles={(files) => uploadMorePhotos(item.id, files)}
                  onDeleteImage={(img) => removePhoto(item.id, img)}
                />
              </li>
            ))}
          </ul>
        )}

        {items.length > 0 && (
          <div className="mt-5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-200 bg-emerald-50/70 p-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-emerald-950">
              <CheckCircle2 className="h-5 w-5 text-emerald-600" aria-hidden="true" />
              <span>
                Ready: {items.length} item{items.length === 1 ? "" : "s"} &amp; {totalPhotos} attached photo{totalPhotos === 1 ? "" : "s"} will carry into your draft quotation.
              </span>
            </div>
            <Button type="button" disabled={buildingQuote} loading={buildingQuote} onClick={buildQuotation}>
              <FilePlus2 className="h-4 w-4" aria-hidden="true" />
              Build Quotation Now
            </Button>
          </div>
        )}
      </SectionCard>
    </div>
  );
}
