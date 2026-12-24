import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Building2, Camera, MapPin, Printer } from "lucide-react";
import api from "../api/client";
import useAuth from "../context/useAuth";
import { ErrorState, LoadingState } from "../components/ui";
import {
  computeLineAmountPaisa,
  formatINR,
  groupItemsByArea,
  responsibilityMeta,
  severityMeta,
  summarizeInspectionItems,
} from "../utils/propertyManagementFormat.js";
import "./site-visit-report.css";

function formatDisplayDate(raw) {
  if (!raw) return "Not scheduled";
  const parsed = new Date(`${raw}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) return raw;
  return parsed.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
}

export default function SiteVisitInspectionReport() {
  const { id } = useParams();
  const { user } = useAuth();
  const [visit, setVisit] = useState(null);
  const [property, setProperty] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get(`/quotations/site-visits/${id}/`);
      setVisit(data);
      if (data?.property) {
        try {
          const propRes = await api.get(`/quotations/properties/${data.property}/`);
          setProperty(propRes.data);
        } catch {
          setProperty(null);
        }
      } else {
        setProperty(null);
      }
    } catch (err) {
      setError(err?.response?.data?.detail || "Inspection report could not be loaded.");
      setVisit(null);
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  const items = useMemo(() => (Array.isArray(visit?.inspection_items) ? visit.inspection_items : []), [visit]);
  const summary = useMemo(() => summarizeInspectionItems(items), [items]);
  const grouped = useMemo(() => groupItemsByArea(items), [items]);

  const companyName =
    user?.branding?.company_name ||
    user?.company_name ||
    [user?.first_name, user?.last_name].filter(Boolean).join(" ").trim() ||
    "Bharath Apps";

  useEffect(() => {
    if (!visit) return undefined;
    const prevTitle = document.title;
    const label = visit.property_name || property?.name || "Property";
    document.title = `Inspection Report — ${label} (${visit.reference_no || id})`;
    return () => {
      document.title = prevTitle;
    };
  }, [visit, property, id]);

  if (loading) return <LoadingState label="Preparing printable inspection report..." />;
  if (error || !visit) return <ErrorState message={error || "Inspection report not found."} onRetry={load} />;

  const propertyAddress = [property?.address, property?.city, property?.pincode].filter(Boolean).join(", ");

  return (
    <div className="bp-report-wrap mx-auto max-w-4xl space-y-4 pb-12">
      {/* Screen-only toolbar */}
      <div className="bp-report-no-print flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-3 sm:p-4">
        <div className="flex flex-wrap items-center gap-2">
          <Link
            to={`/site-visits/${id}/inspect`}
            className="inline-flex min-h-[44px] items-center gap-2 rounded-xl border border-slate-200 px-3.5 text-sm font-semibold text-slate-800 hover:bg-slate-50"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            <span>Back to Inspection</span>
          </Link>
          {visit.property && (
            <Link
              to={`/properties/${visit.property}`}
              className="inline-flex min-h-[44px] items-center gap-2 rounded-xl border border-slate-200 px-3.5 text-sm font-semibold text-slate-800 hover:bg-slate-50"
            >
              <Building2 className="h-4 w-4" aria-hidden="true" />
              <span>Property Record</span>
            </Link>
          )}
        </div>
        <button
          type="button"
          onClick={() => window.print()}
          className="inline-flex min-h-[44px] items-center gap-2 rounded-xl bg-[#EA580C] px-5 text-sm font-bold text-white hover:bg-[#C2410C]"
        >
          <Printer className="h-4 w-4" aria-hidden="true" />
          <span>Print / Save PDF</span>
        </button>
      </div>

      {/* Printable A4 Sheet */}
      <article className="bp-report-sheet rounded-2xl border border-slate-200 bg-white p-6 sm:p-8 space-y-6 text-slate-900">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b-2 border-[#0F172A] pb-5">
          <div className="space-y-1">
            <p className="text-xs font-extrabold uppercase tracking-[0.16em] text-[#EA580C]">
              Property Inspection Report
            </p>
            <h1 className="text-2xl font-extrabold tracking-tight text-[#0F172A]">
              {visit.property_name || property?.name || "Site Inspection"}
            </h1>
            {propertyAddress && (
              <p className="flex items-center gap-1.5 text-sm text-slate-600">
                <MapPin className="h-3.5 w-3.5 shrink-0 text-slate-400" aria-hidden="true" />
                <span>{propertyAddress}</span>
              </p>
            )}
          </div>
          <div className="text-left sm:text-right text-sm space-y-1">
            <p className="font-extrabold text-[#0F172A]">{companyName}</p>
            <p className="text-xs font-semibold text-slate-500">
              Ref: <span className="font-mono text-slate-800">{visit.reference_no}</span>
            </p>
            <p className="text-xs text-slate-600">
              Date: <strong>{formatDisplayDate(visit.scheduled_date)}</strong>
            </p>
            <p className="text-xs text-slate-600">
              Status: <strong>{String(visit.status || "").replaceAll("_", " ")}</strong>
            </p>
          </div>
        </div>

        {/* Client & Property Details */}
        <section className="grid gap-3 rounded-xl bg-slate-50 p-4 sm:grid-cols-3 text-sm bp-report-card">
          <div>
            <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">Customer / Owner</p>
            <p className="mt-0.5 font-bold text-slate-900">{visit.customer_name || visit.contact_person || "Not specified"}</p>
            {visit.contact_mobile && <p className="text-xs text-slate-600">{visit.contact_mobile}</p>}
          </div>
          <div>
            <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">Property Type</p>
            <p className="mt-0.5 font-bold text-slate-900">{property?.property_type || "Residential / Managed Site"}</p>
          </div>
          <div>
            <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">Total Evidence</p>
            <p className="mt-0.5 font-bold text-slate-900">
              {summary.totalFindings} finding{summary.totalFindings === 1 ? "" : "s"} · {summary.photoCount} photo{summary.photoCount === 1 ? "" : "s"}
            </p>
          </div>
        </section>

        {/* Executive Summary Strip */}
        <section className="grid grid-cols-2 gap-3 sm:grid-cols-5 bp-report-card">
          <div className="rounded-xl border border-slate-200 p-3">
            <p className="text-[11px] font-bold uppercase tracking-wide text-slate-500">Findings</p>
            <p className="mt-1 text-xl font-extrabold tabular-nums text-[#0F172A]">{summary.totalFindings}</p>
            <p className="text-[11px] text-slate-600">
              {summary.urgentCount} Urgent · {summary.safetyCount} Safety
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 p-3">
            <p className="text-[11px] font-bold uppercase tracking-wide text-slate-500">Owner Share</p>
            <p className="mt-1 text-lg font-extrabold tabular-nums text-slate-900">{formatINR(summary.ownerTotal)}</p>
          </div>
          <div className="rounded-xl border border-slate-200 p-3">
            <p className="text-[11px] font-bold uppercase tracking-wide text-slate-500">Tenant Share</p>
            <p className="mt-1 text-lg font-extrabold tabular-nums text-sky-900">{formatINR(summary.tenantTotal)}</p>
          </div>
          <div className="rounded-xl border border-slate-200 p-3">
            <p className="text-[11px] font-bold uppercase tracking-wide text-slate-500">50/50 Split</p>
            <p className="mt-1 text-lg font-extrabold tabular-nums text-[#C2410C]">{formatINR(summary.sharedTotal)}</p>
          </div>
          <div className="col-span-2 sm:col-span-1 rounded-xl border-2 border-[#0F172A] bg-[#0F172A] p-3 text-white">
            <p className="text-[11px] font-bold uppercase tracking-wide text-slate-300">Estimated Total</p>
            <p className="mt-1 text-lg font-extrabold tabular-nums">{formatINR(summary.estimatedTotal)}</p>
            {summary.unpricedCount > 0 && (
              <p className="text-[10px] text-orange-300">{summary.unpricedCount} unpriced item{summary.unpricedCount === 1 ? "" : "s"}</p>
            )}
          </div>
        </section>

        {visit.notes && (
          <section className="rounded-xl border border-slate-200 p-4 text-sm bp-report-card">
            <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">Inspection Overview Notes</p>
            <p className="mt-1 whitespace-pre-wrap text-slate-700">{visit.notes}</p>
          </section>
        )}

        {/* Room / Area Findings */}
        <section className="space-y-5">
          <h2 className="border-b border-slate-200 pb-2 text-base font-extrabold text-[#0F172A]">
            Room-by-Room Findings &amp; Photo Evidence
          </h2>

          {!grouped.length ? (
            <p className="rounded-xl border border-dashed border-slate-300 p-6 text-center text-sm text-slate-500">
              No inspection findings have been recorded for this visit yet.
            </p>
          ) : (
            grouped.map(({ area, items: areaItems }) => (
              <div key={area} className="bp-report-area space-y-2.5">
                <div className="flex items-center justify-between gap-2 rounded-lg bg-[#0F172A] px-3.5 py-2 text-white">
                  <span className="text-sm font-bold">{area}</span>
                  <span className="text-xs font-semibold text-slate-300">
                    {areaItems.length} item{areaItems.length === 1 ? "" : "s"}
                  </span>
                </div>

                <div className="space-y-2.5">
                  {areaItems.map((item) => {
                    const sev = severityMeta(item.severity);
                    const resp = responsibilityMeta(item.paid_by);
                    const linePaisa = computeLineAmountPaisa(item.quantity, item.estimated_rate);
                    const images = Array.isArray(item.images) ? item.images : [];
                    return (
                      <div key={item.id} className="bp-report-card rounded-xl border border-slate-200 p-3.5 space-y-2.5">
                        <div className="flex flex-wrap items-start justify-between gap-2">
                          <div className="min-w-0 flex-1 space-y-1">
                            <div className="flex flex-wrap items-center gap-1.5 text-[11px] font-bold">
                              <span className="rounded border border-slate-200 bg-slate-100 px-2 py-0.5 text-slate-800">
                                {item.service_category_name || "Basic Repair"}
                              </span>
                              <span className={`rounded border px-2 py-0.5 ${sev.className}`}>{sev.label}</span>
                              <span className={`rounded border px-2 py-0.5 ${resp.className}`}>{resp.label}</span>
                              {item.is_optional && (
                                <span className="rounded border border-slate-300 bg-white px-2 py-0.5 text-slate-600">
                                  Optional
                                </span>
                              )}
                            </div>
                            <p className="text-sm font-bold text-slate-950">{item.description}</p>
                            {item.notes && <p className="text-xs text-slate-600">{item.notes}</p>}
                          </div>
                          <div className="text-left sm:text-right text-xs tabular-nums">
                            <p className="font-bold text-slate-950">
                              {linePaisa !== null ? formatINR(linePaisa / 100) : "To be quoted"}
                            </p>
                            <p className="text-slate-500">
                              {item.quantity} {item.unit_name || "Job"}
                              {item.estimated_rate ? ` × ${formatINR(item.estimated_rate)}` : ""}
                            </p>
                          </div>
                        </div>

                        {images.length > 0 && (
                          <div className="grid grid-cols-2 gap-2.5 pt-1 sm:grid-cols-3">
                            {images.map((img) => (
                              <figure key={img.id} className="bp-report-photo overflow-hidden rounded-lg border border-slate-200 bg-slate-50">
                                <img
                                  src={img.image_url}
                                  alt={img.caption || `${area} inspection photo`}
                                  loading="eager"
                                  className="h-32 w-full object-cover"
                                />
                                <figcaption className="flex items-center gap-1 px-2 py-1 text-[11px] text-slate-600">
                                  <Camera className="h-3 w-3 shrink-0 text-slate-400" aria-hidden="true" />
                                  <span className="truncate">{img.caption || area}</span>
                                </figcaption>
                              </figure>
                            ))}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            ))
          )}
        </section>

        {/* Sign-off Block */}
        <section className="bp-report-card grid gap-6 border-t border-slate-300 pt-6 sm:grid-cols-3 text-xs text-slate-600">
          <div className="space-y-8">
            <p className="font-bold uppercase tracking-wider text-slate-500">Inspected By</p>
            <div className="border-t border-slate-400 pt-1.5">{companyName}</div>
          </div>
          <div className="space-y-8">
            <p className="font-bold uppercase tracking-wider text-slate-500">Property Owner / Manager</p>
            <div className="border-t border-slate-400 pt-1.5">{visit.customer_name || "Signature & Name"}</div>
          </div>
          <div className="space-y-8">
            <p className="font-bold uppercase tracking-wider text-slate-500">Date &amp; Acknowledgement</p>
            <div className="border-t border-slate-400 pt-1.5">____ / ____ / ______</div>
          </div>
        </section>

        <footer className="border-t border-slate-200 pt-3 text-center text-[11px] text-slate-500">
          Powered by Bharath Apps · Property Inspection &amp; Data Platform
        </footer>
      </article>
    </div>
  );
}
