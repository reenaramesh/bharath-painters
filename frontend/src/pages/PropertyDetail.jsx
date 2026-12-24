import { useCallback, useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import {
  Calculator,
  Camera,
  ClipboardCheck,
  Download,
  Edit3,
  Eye,
  MapPin,
  Plus,
  Printer,
  Share2,
  Trash2,
} from "lucide-react";
import { formatINR } from "../utils/propertyManagementFormat.js";
import api from "../api/client";
import { confirmAction } from "../utils/confirmAction.js";
import useAuth from "../context/useAuth";
import PropertyForm from "../components/PropertyForm";
import SharePropertyDialog from "../components/SharePropertyDialog";
import BackButton from "../components/BackButton";
import { previewPdf } from "../components/PdfPreview";
import { Button, ErrorState, LoadingState, PageHeader, SectionCard, StatusBadge } from "../components/ui";
import "./quotation-measurement.css";
import { continueMeasurementPath } from "../utils/measurementRecords.js";
import { loadPropertyDetail } from "../utils/propertyDetailLoad.js";

export default function PropertyDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const { user } = useAuth();
  const [shareOpen, setShareOpen] = useState(false);
  const customerPath = location.state?.customerPath;
  const returnTo = location.state?.returnTo;
  const [property, setProperty] = useState(null);
  const [rooms, setRooms] = useState([]);
  const [measurements, setMeasurements] = useState([]);
  const [measurementRecords, setMeasurementRecords] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [editing, setEditing] = useState(false);
  const [propertyError, setPropertyError] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [measurementError, setMeasurementError] = useState("");
  const [customerError, setCustomerError] = useState("");
  const [inspectionSummary, setInspectionSummary] = useState(null);
  const backPath = returnTo || customerPath || "/properties";
  const returnsToCustomer = backPath.startsWith("/customers/");
  const measurementEditingAvailable = property?.measurement_editing_available !== false;

  const load = useCallback(async () => {
    try {
      const loaded = await loadPropertyDetail(api, id);
      setProperty(loaded.property);
      setRooms(loaded.rooms);
      setMeasurements(loaded.measurements);
      setMeasurementRecords(loaded.measurementRecords);
      setCustomers(loaded.customers);
      setMeasurementError(loaded.measurementError);
      setCustomerError(loaded.customerError);
      setError("");
      if (user?.role === "CONTRACTOR" || user?.role === "ADMIN") {
        api
          .get(`/quotations/properties/${id}/inspection-summary/`)
          .then(({ data }) => setInspectionSummary(data))
          .catch(() => setInspectionSummary(null));
      }
    } catch {
      setError("Property details could not be loaded.");
    }
  }, [id, user?.role]);

  useEffect(() => {
    load();
  }, [load]);

  async function saveProperty(values) {
    setSaving(true);
    setPropertyError("");
    try {
      const { data } = await api.patch(`/quotations/properties/${id}/`, values);
      setProperty(data);
      setEditing(false);
      setError("");
    } catch (requestError) {
      setPropertyError(requestError.response?.data || "Property could not be saved.");
      setError(
        Object.values(requestError.response?.data || {})
          .flat()
          .join(" "),
      );
    } finally {
      setSaving(false);
    }
  }

  async function deleteProperty() {
    if (!await confirmAction({ question: "Are you sure you want to remove this property?", detail: property.name || property.property_type }))
      return;
    try {
      await api.delete(`/quotations/properties/${id}/`);
      navigate(backPath);
    } catch {
      setError("Property could not be removed from your board.");
    }
  }

  function createMeasurement() {
    navigate(continueMeasurementPath(id, measurementRecords, user?.id));
  }

  async function deleteMeasurement(record) {
    if (!await confirmAction({ question: "Are you sure you want to delete this Area Calculation and its dimensions?", detail: record.reference_no })) return;
    try {
      await api.delete(`/quotations/measurement-records/${record.id}/`);
      await load();
      setError("");
    } catch (requestError) {
      setError(requestError.response?.data?.measurement || "Area Calculation could not be deleted.");
    }
  }

  async function downloadMeasurements(record) {
    try {
      const response = await api.get(
        `/quotations/properties/${id}/measurements/pdf/`,
        { params: { measurement: record?.id }, responseType: "blob" },
      );
      previewPdf(
        response.data,
        `${record?.reference_no || property.name || "property"}-area-calculation.pdf`,
      );
      setError("");
    } catch {
      setError("Area Calculation PDF could not be previewed.");
    }
  }

  if (!property)
    return error ? <ErrorState message={error} onRetry={load} /> : <LoadingState label="Loading property details..." />;
  const customer = customers.find((item) => item.id === property.customer);
  const roomById = new Map(rooms.map((room) => [room.id, room.name]));
  const totals = measurements.reduce(
    (v, item) => ({
      gross: v.gross + Number(item.gross_area || 0),
      deductions: v.deductions + Number(item.deduction_area || 0),
      additions: v.additions + Number(item.addition_area || 0),
      net: v.net + Number(item.net_area || 0),
    }),
    { gross: 0, deductions: 0, additions: 0, net: 0 },
  );
  const areas = [...new Set(measurements.map((item) => item.work_area))];
  const hasEditableMeasurement = measurementRecords.some(record => String(record.contractor) === String(user?.id) && ["DRAFT", "IN_PROGRESS"].includes(record.status) && !record.submitted_at);
  return (
    <div className="space-y-6 quotation-measurement-page bp-property-detail">
      <BackButton fallback={backPath} label={returnsToCustomer ? "Back to customer" : "Back to properties"} />
      <PageHeader eyebrow="Property" title={property.name || property.property_type} description={customer?.name ? `Customer · ${customer.name}` : "Project details and saved area calculations."} />
      {customerError && <p role="alert" className="rounded-xl bg-red-50 p-4 text-sm text-red-700">{customerError}</p>}
      {error && (
        <div className="rounded-xl bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}
      <section className="overflow-hidden rounded-2xl border bg-white">
        <div className="border-b p-4 sm:p-6">
          <div className="flex flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
            <h2 className="shrink-0 font-bold bp-ui-section-heading">Project overview</h2>

          <div className="property-overview-actions flex min-w-0 flex-wrap items-center gap-2 xl:justify-end">
            {user?.role === "CONTRACTOR" && <button type="button" onClick={() => setShareOpen(true)} className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-[#EA580C] px-3 text-sm font-semibold text-white hover:bg-[#C2410C] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#EA580C] bp-ui-action"><Share2 aria-hidden="true" className="h-4 w-4" />Share Access</button>}
            {property.google_maps_url && <a href={property.google_maps_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 rounded-xl border px-3 py-2 text-sm font-semibold"><MapPin className="h-4 w-4" />Open in Google Maps</a>}
            {user?.role === "CONTRACTOR" && <Link to={`/site-visits?customer=${property.customer}&property=${property.id}`} className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold text-slate-800 hover:bg-slate-50">Schedule Visit</Link>}
            {user?.role === "CONTRACTOR" && <Link to={`/quotations/quick?customer=${property.customer}&property=${property.id}`} className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-[var(--bp-color-brand,#5740ec)] px-3 py-2 text-sm font-semibold text-white hover:opacity-95">Live Quote Pad</Link>}
            <Link to={`/quotations/new?customer=${property.customer}&property=${property.id}`} className="inline-flex items-center gap-2 rounded-xl bg-emerald-700 px-3 py-2 text-sm font-semibold text-white"><Plus className="h-4 w-4" />Create Quotation</Link>
            <button
              type="button"
              onClick={() => setEditing(true)}
              className="inline-flex items-center gap-2 rounded-xl border px-3 py-2 text-sm font-semibold bp-ui-action"
            >
              <Edit3 className="h-4 w-4" />
              Edit
            </button>
            <button
              type="button"
              onClick={deleteProperty}
              aria-label="Delete property"
              title="Delete property"
              className="rounded-xl border border-red-200 p-2.5 text-red-600 hover:bg-red-50 bp-ui-icon-action"
            >
              <Trash2 className="h-4 w-4" />
            </button>
          </div>
          </div>
            <div className="property-overview-details mt-5 grid min-w-0 grid-cols-2 gap-x-6 gap-y-5 lg:grid-cols-4">
              <Detail label="Owner name" value={customer?.name} />
              <Detail label="Project name" value={property.name} />
              <Detail label="Flat / Block / Tower" value={[property.flat_number, property.block_name].filter(Boolean).join(", ") || "\u2014"} />
              <Detail
                label="Project address"
                value={[property.address, property.city, property.pincode]
                  .filter(Boolean)
                  .join(", ")}
                className="col-span-2 min-w-0 lg:col-span-3"
              />
              <Detail
                label="Measurement unit"
                value={property.linear_unit_label || property.measurement_unit}
              />
            </div>
        </div>
        <div className="px-4 pt-4 sm:px-6">
        <SectionCard title="Saved Room Measurements" description="Measure rooms & exterior surfaces, then carry sizes directly into your quotation." className="bp-measurement-records" bodyClassName="p-0" action={<div className="bp-page-actions measurement-record-actions"><Button disabled={Boolean(measurementError) || !measurementEditingAvailable} onClick={createMeasurement}><Plus className="h-4 w-4" aria-hidden="true" />{measurementEditingAvailable && hasEditableMeasurement ? "Continue measurement" : "Start measurement"}</Button>{!measurementError && measurementEditingAvailable && hasEditableMeasurement && <button type="button" onClick={() => navigate(`/properties/${id}/measurements?new=1`)} className="min-h-11 rounded-xl border px-3 text-sm font-semibold bp-ui-action">New</button>}</div>}>
        {!measurementError && !measurementEditingAvailable && <p role="status" className="p-4 text-sm text-slate-600">Saved measurements are available to view. Editing is temporarily unavailable.</p>}
        {measurementError ? (
          <div role="alert" className="space-y-3 p-6 text-sm text-red-700">
            <p>{measurementError}</p>
            <Button variant="secondary" onClick={load}>Retry measurements</Button>
          </div>
        ) : measurementRecords.length ? (
          <>
          <div className="grid gap-3 p-3 md:hidden">
            {measurementRecords.map((record) => {
              const editable = measurementEditingAvailable && (record.status === "DRAFT" || record.status === "IN_PROGRESS");
              return (
                <article key={record.id} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                  <div className="grid grid-cols-2 gap-3">
                    <Detail label="Measurement ID" value={record.reference_no} />
                    <Detail label="Date" value={new Date(`${record.measured_on}T00:00:00`).toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" })} />
                    <Detail label="Paintable area" value={`${Number(record.total_sqft || 0).toFixed(0)} sq ft`} />
                    <Detail label="Rooms" value={record.room_count || 0} />
                  </div>
                  <MeasurementAreaTotals record={record} />
                  <div className="mt-3"><StatusBadge status={record.status} label={record.status === "LOCKED" ? "Locked" : record.status === "DRAFT" ? "Draft" : record.status === "IN_PROGRESS" ? "In Progress" : record.status.replaceAll("_", " ")} tone={record.status === "LOCKED" ? "success" : record.status === "DRAFT" || record.status === "IN_PROGRESS" ? "warning" : "info"} /></div>
                  <div className="mt-4 grid grid-cols-[1fr_auto_auto] gap-2 border-t border-slate-100 pt-3">
                    <Link to={`/properties/${id}/measurements?measurement=${record.id}`} className="inline-flex h-10 items-center justify-center gap-1.5 rounded-xl bg-slate-950 px-3 text-sm font-bold text-white">
                      {editable ? <Edit3 className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                      {editable ? "Edit" : "View"}
                    </Link>
                    <button type="button" disabled={!record.surface_count} onClick={() => downloadMeasurements(record)} className="inline-flex h-10 items-center gap-1.5 rounded-xl border px-3 text-xs font-bold disabled:opacity-40 bp-ui-action"><Download className="h-4 w-4" />PDF</button>
                    <button type="button" disabled={!measurementEditingAvailable || record.status === "LOCKED"} onClick={() => deleteMeasurement(record)} aria-label={`Delete measurement ${record.reference_no}`} className="grid h-10 w-10 place-items-center rounded-xl border border-red-200 text-red-600 disabled:opacity-30 bp-ui-icon-action"><Trash2 className="h-4 w-4" /></button>
                  </div>
                </article>
              );
            })}
          </div>
          <div className="hidden overflow-x-auto md:block" data-mobile-table="keep">
            <table className="w-full min-w-[760px] text-left text-sm bp-ui-table">
              <thead className="bg-white text-xs font-bold uppercase tracking-wide text-slate-500">
                <tr>
                  {["Measurement ID", "Measured date", "Total Paintable Area", "Rooms", "Status", "Actions"].map((label) => (
                    <th key={label} className="px-5 py-3">
                      {label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y">
                {measurementRecords.map((record) => (
                  <tr key={record.id} className="hover:bg-slate-50">
                    <td className="px-5 py-4 font-bold text-slate-950"><div className="flex items-center gap-3">{record.reference_no}</div></td>
                    <td className="px-5 py-4">{new Date(`${record.measured_on}T00:00:00`).toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" })}</td>
                    <td className="px-5 py-4 font-bold">{Number(record.total_sqft || 0).toFixed(0)} sq ft<MeasurementAreaTotals record={record} /></td>
                    <td className="px-5 py-4">{record.room_count || 0}</td>
                    <td className="px-5 py-4"><StatusBadge status={record.status} label={record.status === "LOCKED" ? "Locked" : record.status === "DRAFT" ? "Draft" : record.status === "IN_PROGRESS" ? "In Progress" : record.status.replaceAll("_", " ")} tone={record.status === "LOCKED" ? "success" : record.status === "DRAFT" || record.status === "IN_PROGRESS" ? "warning" : "info"} /></td>
                    <td className="px-5 py-4"><div className="flex items-center gap-2"><Link to={`/properties/${id}/measurements?measurement=${record.id}`} className="inline-flex min-h-11 items-center gap-1.5 rounded-lg border px-3 py-2 text-sm font-semibold"><Eye className="h-4 w-4" />{measurementEditingAvailable && (record.status === "DRAFT" || record.status === "IN_PROGRESS") ? "Edit" : "View"}</Link><button type="button" disabled={!record.surface_count} onClick={() => downloadMeasurements(record)} className="inline-flex min-h-11 items-center gap-1.5 rounded-lg border px-3 py-2 text-sm font-semibold disabled:opacity-40 bp-ui-action"><Download className="h-4 w-4" />PDF</button><button type="button" disabled={!measurementEditingAvailable || record.status === "LOCKED"} onClick={() => deleteMeasurement(record)} aria-label={`Delete measurement ${record.reference_no}`} className="grid h-11 w-11 place-items-center rounded-lg border border-red-200 text-red-600 disabled:cursor-not-allowed disabled:opacity-30 bp-ui-icon-action"><Trash2 className="h-4 w-4" /></button></div></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          </>
        ) : (
          <p className="p-8 text-center text-sm text-slate-500">
            No room measurements yet. Tap Start measurement above to begin.
          </p>
        )}
        </SectionCard></div>
      </section>
      {(user?.role === "CONTRACTOR" || user?.role === "ADMIN") && (
        <SectionCard
          title="Inspection History & Evidence"
          description="Multi-trade inspection visits, photo evidence, responsibility split, and linked quotes for this property."
          action={
            <div className="flex flex-wrap items-center gap-2">
              <Link
                to="/property-management"
                className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-slate-300 bg-white px-3 text-sm font-semibold text-slate-800 hover:bg-slate-50"
              >
                <ClipboardCheck className="h-4 w-4" aria-hidden="true" />
                <span>Inspection Dashboard</span>
              </Link>
              <Link
                to={`/site-visits?customer=${property.customer}&property=${property.id}`}
                className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-[#EA580C] px-3 text-sm font-semibold text-white hover:bg-[#C2410C]"
              >
                <Plus className="h-4 w-4" aria-hidden="true" />
                <span>Schedule Inspection</span>
              </Link>
            </div>
          }
        >
          {!inspectionSummary ? (
            <p className="text-sm text-slate-500">
              Schedule a site visit to log multi-trade findings, evidence photos, and Owner/Tenant cost splits.
            </p>
          ) : (
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-xl bg-slate-50 p-3">
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Visits</p>
                  <p className="mt-1 text-lg font-extrabold text-slate-950">{inspectionSummary.summary?.visits_count || 0}</p>
                </div>
                <div className="rounded-xl bg-amber-50 p-3">
                  <p className="text-xs font-semibold uppercase tracking-wide text-amber-800">Urgent / Safety</p>
                  <p className="mt-1 text-lg font-extrabold text-amber-950">
                    {(inspectionSummary.summary?.urgent_findings || 0) + (inspectionSummary.summary?.safety_findings || 0)}
                  </p>
                </div>
                <div className="rounded-xl bg-sky-50 p-3">
                  <p className="text-xs font-semibold uppercase tracking-wide text-sky-800">Photos</p>
                  <p className="mt-1 text-lg font-extrabold text-sky-950">{inspectionSummary.summary?.photo_count || 0}</p>
                </div>
                <div className="rounded-xl bg-slate-950 p-3 text-white">
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-300">Est. Total</p>
                  <p className="mt-1 text-lg font-extrabold tabular-nums">
                    {formatINR(inspectionSummary.summary?.estimated_total)}
                  </p>
                  <p className="text-[11px] text-slate-300">
                    Owner {formatINR(inspectionSummary.summary?.owner_total)} · Tenant {formatINR(inspectionSummary.summary?.tenant_total)}
                  </p>
                </div>
              </div>

              {inspectionSummary.visits?.length > 0 && (
                <ul className="divide-y rounded-xl border border-slate-200 bg-white">
                  {inspectionSummary.visits.map((v) => (
                    <li key={v.id} className="flex flex-wrap items-center justify-between gap-2 p-3.5 text-sm">
                      <div>
                        <p className="font-bold text-slate-950">
                          {v.reference_no} · {v.scheduled_date}
                        </p>
                        <p className="text-xs text-slate-600">
                          {v.finding_count} finding{v.finding_count === 1 ? "" : "s"} · {v.photo_count} photo{v.photo_count === 1 ? "" : "s"} · {String(v.status || "").replaceAll("_", " ")}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <Link
                          to={`/site-visits/${v.id}/inspect`}
                          className="inline-flex min-h-10 items-center rounded-xl border border-slate-200 px-3 text-xs font-bold text-slate-800 hover:bg-slate-50"
                        >
                          Open Checklist
                        </Link>
                        <Link
                          to={`/site-visits/${v.id}/report`}
                          className="inline-flex min-h-10 items-center gap-1 rounded-xl bg-[#0F172A] px-3 text-xs font-bold text-white"
                        >
                          <Printer className="h-3.5 w-3.5" aria-hidden="true" />
                          <span>Report</span>
                        </Link>
                      </div>
                    </li>
                  ))}
                </ul>
              )}

              {inspectionSummary.evidence_photos?.length > 0 && (
                <div className="grid grid-cols-3 gap-2 sm:grid-cols-6">
                  {inspectionSummary.evidence_photos.slice(0, 6).map((img) => (
                    <Link
                      key={img.id}
                      to={`/site-visits/${img.site_visit_id}/inspect`}
                      className="group relative overflow-hidden rounded-lg border border-slate-200 bg-slate-50"
                    >
                      <img
                        src={img.image_url}
                        alt={img.caption || img.area_tag || "Inspection photo"}
                        className="h-20 w-full object-cover"
                      />
                      <span className="absolute bottom-1 right-1 rounded bg-slate-900/75 px-1.5 py-0.5 text-[10px] font-semibold text-white">
                        <Camera className="inline h-2.5 w-2.5" aria-hidden="true" />
                      </span>
                    </Link>
                  ))}
                </div>
              )}

              {inspectionSummary.linked_quotations?.length > 0 && (
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="font-bold text-slate-600">Quotes from inspections:</span>
                  {inspectionSummary.linked_quotations.map((q) => (
                    <Link
                      key={q.id}
                      to={`/quotations/${q.id}`}
                      className="inline-flex min-h-9 items-center rounded-lg border border-orange-200 bg-orange-50 px-2.5 font-bold text-[#C2410C] hover:bg-orange-100"
                    >
                      {q.quotation_number} ({formatINR(q.grand_total)})
                    </Link>
                  ))}
                </div>
              )}
            </div>
          )}
        </SectionCard>
      )}
      <SharePropertyDialog open={shareOpen} onClose={() => setShareOpen(false)} propertyId={property.id} propertyName={property.name || property.property_type} />
      {editing && (
        <PropertyForm
          customers={customers}
          initialValue={property}
          onSubmit={saveProperty}
          onClose={() => { setEditing(false); setPropertyError(""); }}
          saving={saving}
          error={propertyError}
        />
      )}
    </div>
  );
}

function Total({ label, value, strong }) {
  return (
    <div
      className={`rounded-xl p-3 ${strong ? "bg-slate-950 text-white" : "bg-slate-50"}`}
    >
      <p className={`text-xs ${strong ? "text-slate-300" : "text-slate-500"}`}>
        {label}
      </p>
      <p className="mt-1 font-bold">{Number(value).toFixed(0)} sq ft</p>
    </div>
  );
}
function MeasurementAreaTotals({ record }) {
  if (record.interior_sqft == null && record.exterior_sqft == null) return null;
  const format = value => Number(value || 0).toLocaleString("en-IN", { maximumFractionDigits: 2 });
  return <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-xs font-medium text-slate-600"><span>Interior: {format(record.interior_sqft)} sq ft</span><span>Exterior: {format(record.exterior_sqft)} sq ft</span></div>;
}
function Detail({ label, value, className = "" }) {
  return (
    <div className={className}>
      <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
        {label}
      </p>
      <p className="mt-1.5 text-sm font-medium text-slate-800">
        {value || "Not provided"}
      </p>
    </div>
  );
}
