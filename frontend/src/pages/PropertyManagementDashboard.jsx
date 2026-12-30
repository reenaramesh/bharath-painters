import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  Building2,
  Camera,
  ClipboardCheck,
  Download,
  FileText,
  Plus,
  Printer,
  RefreshCw,
  Search,
  Wallet,
} from "lucide-react";
import api from "../api/client";
import useAuth from "../context/useAuth";
import {
  Button,
  EmptyState,
  ErrorState,
  LoadingState,
  PageHeader,
  SectionCard,
  StatCard,
} from "../components/ui";
import {
  buildDashboardQuery,
  formatINR,
  percentageOf,
  responsibilityMeta,
  severityMeta,
} from "../utils/propertyManagementFormat.js";

import { CORE_HEADINGS } from "../utils/serviceHeadingResolver.js";

const controlCls =
  "min-h-[38px] rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-900 outline-none focus:border-[var(--ui-secondary,#0F766E)]";

const EMPTY_FILTERS = { q: "", severity: "", paid_by: "", trade: "", date_from: "", date_to: "" };
const TRADE_OPTIONS = CORE_HEADINGS;

export default function PropertyManagementDashboard() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState("");

  const allowed = user?.role === "CONTRACTOR" || user?.role === "ADMIN" || Boolean(user?.is_superuser);

  const load = useCallback(async () => {
    if (!allowed) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError("");
    try {
      const qs = buildDashboardQuery(filters);
      const { data: payload } = await api.get(`/quotations/property-management/dashboard/${qs}`);
      setData(payload);
    } catch (err) {
      setError(err?.response?.data?.detail || "Property inspection dashboard could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, [allowed, filters]);

  useEffect(() => {
    load();
  }, [load]);

  const exportCsv = async () => {
    setExporting(true);
    setError("");
    try {
      const qs = buildDashboardQuery({ ...filters, exportCsv: true });
      const res = await api.get(`/quotations/property-management/dashboard/${qs}`, {
        responseType: "blob",
      });
      const url = URL.createObjectURL(res.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = `property-inspections-${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch {
      setError("CSV export could not be downloaded.");
    } finally {
      setExporting(false);
    }
  };

  if (!allowed) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-6 text-sm text-slate-700">
        Property management inspection dashboard is available to contractors and administrators.
      </div>
    );
  }

  const summary = data?.summary || {};
  const tradeRows = Array.isArray(data?.trade_breakdown) ? data.trade_breakdown : [];
  const respRows = Array.isArray(data?.responsibility_breakdown) ? data.responsibility_breakdown : [];
  const findings = Array.isArray(data?.recent_findings) ? data.recent_findings : [];
  const inspections = Array.isArray(data?.recent_inspections) ? data.recent_inspections : [];
  const hasFilters = Object.values(filters).some(Boolean);
  const maxTradeCount = Math.max(1, ...tradeRows.map((r) => Number(r.count || 0)));
  const totalEstimated = Number(summary.estimated_total || 0);

  return (
    <div className="space-y-5 pb-12">
      <PageHeader
        eyebrow="Inspection & Data Hub"
        title="Property Management"
        description="Track site inspections, room-level findings, photo evidence, responsibility splits, and quotation conversions across your managed properties."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Button type="button" variant="secondary" onClick={load}>
              <RefreshCw className="h-4 w-4" aria-hidden="true" />
              Refresh
            </Button>
            <Button type="button" variant="secondary" loading={exporting} disabled={exporting} onClick={exportCsv}>
              <Download className="h-4 w-4" aria-hidden="true" />
              Export CSV
            </Button>
            <Link
              to="/properties?action=add"
              className="inline-flex min-h-[44px] items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-semibold text-slate-900 hover:bg-slate-50"
            >
              <Plus className="h-4 w-4" aria-hidden="true" />
              Add Property
            </Link>
            <Link
              to="/site-visits"
              className="inline-flex min-h-[44px] items-center gap-2 rounded-xl bg-[#EA580C] px-4 text-sm font-bold text-white hover:bg-[#C2410C]"
            >
              <ClipboardCheck className="h-4 w-4" aria-hidden="true" />
              Schedule Inspection
            </Link>
          </div>
        }
      />

      {error && <ErrorState message={error} onRetry={load} />}
      {loading && !data && <LoadingState label="Loading inspection analytics..." />}

      {data && (
        <>
          {/* KPI Strip */}
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
            <StatCard
              icon={Building2}
              label="Managed Properties"
              value={`${summary.inspected_properties || 0}/${summary.total_properties || 0}`}
              hint="Inspected / total"
              tone="brand"
            />
            <StatCard
              icon={AlertTriangle}
              label="Open Findings"
              value={summary.open_findings || 0}
              hint={`${summary.urgent_findings || 0} urgent · ${summary.safety_findings || 0} safety`}
              tone="warning"
            />
            <StatCard
              icon={Camera}
              label="Evidence Photos"
              value={summary.evidence_photos || 0}
              hint="Attached across rooms"
              tone="info"
            />
            <StatCard
              icon={Wallet}
              label="Estimated Total"
              value={formatINR(summary.estimated_total)}
              hint={`Owner ${formatINR(summary.owner_total)} · Tenant ${formatINR(summary.tenant_total)}`}
              tone="brand"
            />
            <StatCard
              icon={FileText}
              label="Inspection Quotes"
              value={summary.quotes_from_inspections || 0}
              hint={`${summary.overdue_visits || 0} overdue visit${summary.overdue_visits === 1 ? "" : "s"}`}
              tone="success"
            />
          </div>

          {/* Breakdowns */}
          <div className="grid gap-4 lg:grid-cols-2">
            <SectionCard title="Issues by Trade" description="Count and estimated value across service categories.">
              {!tradeRows.length ? (
                <p className="text-sm text-slate-500">No findings logged for the selected filters.</p>
              ) : (
                <ul className="space-y-3">
                  {tradeRows.map((row) => (
                    <li key={row.trade} className="space-y-1">
                      <div className="flex items-center justify-between gap-2 text-sm">
                        <span className="font-semibold text-slate-900">{row.trade}</span>
                        <span className="text-xs font-bold tabular-nums text-slate-700">
                          {row.count} item{row.count === 1 ? "" : "s"} · {formatINR(row.estimated_total)}
                        </span>
                      </div>
                      <div className="h-2.5 overflow-hidden rounded-full bg-slate-100">
                        <div
                          className="h-full rounded-full bg-[#0F172A]"
                          style={{ width: `${percentageOf(row.count, maxTradeCount)}%` }}
                        />
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </SectionCard>

            <SectionCard title="Cost Responsibility Split" description="Estimated repair value grouped by who pays.">
              <div className="space-y-3">
                {respRows.map((row) => {
                  const meta = responsibilityMeta(row.paid_by);
                  const pct = percentageOf(row.estimated_total, totalEstimated);
                  const barColor =
                    row.paid_by === "TENANT"
                      ? "bg-sky-600"
                      : row.paid_by === "SHARED"
                        ? "bg-[#EA580C]"
                        : "bg-[#0F172A]";
                  return (
                    <div key={row.paid_by} className="space-y-1">
                      <div className="flex items-center justify-between gap-2 text-sm">
                        <span className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-bold ${meta.className}`}>
                          {meta.label}
                        </span>
                        <span className="text-xs font-bold tabular-nums text-slate-800">
                          {formatINR(row.estimated_total)} ({pct}% · {row.count} item{row.count === 1 ? "" : "s"})
                        </span>
                      </div>
                      <div className="h-2.5 overflow-hidden rounded-full bg-slate-100">
                        <div className={`h-full rounded-full ${barColor}`} style={{ width: `${pct}%` }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            </SectionCard>
          </div>

          {/* Recent Inspected Sites */}
          {inspections.length > 0 && (
            <SectionCard title="Recent Inspected Sites" description="Open the checklist or print a formatted handover PDF.">
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {inspections.map((visit) => (
                  <article key={visit.site_visit_id} className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-white p-3.5">
                    <div className="space-y-1">
                      <p className="text-xs font-bold text-[#EA580C]">{visit.reference_no} · {visit.scheduled_date}</p>
                      <h3 className="text-sm font-bold text-slate-950">{visit.property_name || "Site Inspection"}</h3>
                      <p className="text-xs text-slate-600">
                        {visit.customer_name} · {visit.finding_count} finding{visit.finding_count === 1 ? "" : "s"} · {visit.photo_count} photo{visit.photo_count === 1 ? "" : "s"}
                      </p>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <Link
                        to={`/site-visits/${visit.site_visit_id}/inspect`}
                        className="inline-flex min-h-[40px] flex-1 items-center justify-center rounded-xl border border-slate-200 px-3 text-xs font-bold text-slate-800 hover:bg-slate-50"
                      >
                        Inspect
                      </Link>
                      <Link
                        to={`/site-visits/${visit.site_visit_id}/report`}
                        className="inline-flex min-h-[40px] flex-1 items-center justify-center gap-1 rounded-xl bg-[#0F172A] px-3 text-xs font-bold text-white hover:bg-slate-800"
                      >
                        <Printer className="h-3.5 w-3.5" aria-hidden="true" />
                        <span>Report</span>
                      </Link>
                    </div>
                  </article>
                ))}
              </div>
            </SectionCard>
          )}

          {/* Filterable Findings Register */}
          <SectionCard
            title={`Inspection Findings Register (${findings.length})`}
            description="Filter room-level issues and jump straight to the inspection, property record, or quote."
          >
            <div className="mb-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-6">
              <label className="relative lg:col-span-2">
                <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" aria-hidden="true" />
                <input
                  type="search"
                  aria-label="Search inspection findings"
                  placeholder="Search property, customer, area, issue..."
                  value={filters.q}
                  onChange={(e) => setFilters((f) => ({ ...f, q: e.target.value }))}
                  className={`${controlCls} w-full pl-9`}
                />
              </label>
              <select
                aria-label="Filter by severity"
                value={filters.severity}
                onChange={(e) => setFilters((f) => ({ ...f, severity: e.target.value }))}
                className={controlCls}
              >
                <option value="">All priorities</option>
                <option value="ROUTINE">Routine</option>
                <option value="URGENT">Urgent</option>
                <option value="SAFETY">Safety Risk</option>
              </select>
              <select
                aria-label="Filter by responsibility"
                value={filters.paid_by}
                onChange={(e) => setFilters((f) => ({ ...f, paid_by: e.target.value }))}
                className={controlCls}
              >
                <option value="">All payers</option>
                <option value="OWNER">Owner</option>
                <option value="TENANT">Tenant</option>
                <option value="SHARED">50/50 Split</option>
              </select>
              <select
                aria-label="Filter by trade"
                value={filters.trade}
                onChange={(e) => setFilters((f) => ({ ...f, trade: e.target.value }))}
                className={controlCls}
              >
                <option value="">All trades</option>
                {TRADE_OPTIONS.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
              <input
                type="date"
                aria-label="Filter from date"
                value={filters.date_from}
                onChange={(e) => setFilters((f) => ({ ...f, date_from: e.target.value }))}
                className={controlCls}
              />
              <input
                type="date"
                aria-label="Filter to date"
                value={filters.date_to}
                onChange={(e) => setFilters((f) => ({ ...f, date_to: e.target.value }))}
                className={controlCls}
              />
              {hasFilters && (
                <Button type="button" variant="secondary" size="sm" onClick={() => setFilters(EMPTY_FILTERS)}>
                  Clear filters
                </Button>
              )}
            </div>

            {!findings.length ? (
              <EmptyState
                title={hasFilters ? "No findings match these filters" : "No inspection records yet"}
                description={
                  hasFilters
                    ? "Try clearing filters to view all logged property findings."
                    : "Schedule a site visit to start logging findings and photos."
                }
              />
            ) : (
              <>
                {/* Mobile Cards */}
                <div className="grid gap-3 md:hidden">
                  {findings.map((row) => {
                    const sev = severityMeta(row.severity);
                    const resp = responsibilityMeta(row.paid_by);
                    return (
                      <article key={row.id} className="space-y-2 rounded-xl border border-slate-200 bg-white p-3.5">
                        <div className="flex flex-wrap items-center gap-1.5 text-[11px] font-bold">
                          <span className={`rounded border px-2 py-0.5 ${sev.className}`}>{sev.label}</span>
                          <span className={`rounded border px-2 py-0.5 ${resp.className}`}>{resp.label}</span>
                          <span className="rounded bg-slate-100 px-2 py-0.5 text-slate-700">{row.trade}</span>
                        </div>
                        <h3 className="text-sm font-bold text-slate-950">{row.description}</h3>
                        <p className="text-xs text-slate-600">
                          {row.property_name || "Site"} · {row.area_tag} · {row.customer_name}
                        </p>
                        <p className="text-xs font-bold tabular-nums text-slate-900">
                          {formatINR(row.estimated_amount)} · {row.photo_count} photo{row.photo_count === 1 ? "" : "s"}
                        </p>
                        <div className="flex flex-wrap gap-2 border-t border-slate-100 pt-2">
                          <Link to={`/site-visits/${row.site_visit_id}/inspect`} className="inline-flex min-h-[40px] items-center rounded-xl border px-3 text-xs font-bold">
                            Inspect
                          </Link>
                          <Link to={`/site-visits/${row.site_visit_id}/report`} className="inline-flex min-h-[40px] items-center rounded-xl bg-[#0F172A] px-3 text-xs font-bold text-white">
                            Report
                          </Link>
                          {row.linked_quotation_id && (
                            <Link to={`/quotations/${row.linked_quotation_id}`} className="inline-flex min-h-[40px] items-center rounded-xl border border-orange-200 bg-orange-50 px-3 text-xs font-bold text-[#C2410C]">
                              Quote
                            </Link>
                          )}
                        </div>
                      </article>
                    );
                  })}
                </div>

                {/* Desktop Table */}
                <div className="hidden overflow-x-auto md:block">
                  <table className="w-full min-w-[820px] text-left text-sm">
                    <thead className="border-b bg-slate-50 text-xs uppercase text-slate-500">
                      <tr>
                        <th className="px-3 py-2.5">Property / Area</th>
                        <th className="px-3 py-2.5">Finding</th>
                        <th className="px-3 py-2.5">Trade</th>
                        <th className="px-3 py-2.5">Priority</th>
                        <th className="px-3 py-2.5">Paid By</th>
                        <th className="px-3 py-2.5 text-right">Estimate</th>
                        <th className="px-3 py-2.5">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y">
                      {findings.map((row) => {
                        const sev = severityMeta(row.severity);
                        const resp = responsibilityMeta(row.paid_by);
                        return (
                          <tr key={row.id} className="hover:bg-slate-50">
                            <td className="px-3 py-3">
                              {row.property_id ? (
                                <Link to={`/properties/${row.property_id}`} className="font-bold text-slate-900 hover:text-[#EA580C]">
                                  {row.property_name}
                                </Link>
                              ) : (
                                <span className="font-bold text-slate-900">Site</span>
                              )}
                              <p className="text-xs text-slate-500">{row.area_tag} · {row.customer_name}</p>
                            </td>
                            <td className="px-3 py-3">
                              <p className="font-semibold text-slate-900">{row.description}</p>
                              <p className="text-xs text-slate-500">{row.visit_reference} · {row.photo_count} photo{row.photo_count === 1 ? "" : "s"}</p>
                            </td>
                            <td className="px-3 py-3 text-xs font-semibold text-slate-700">{row.trade}</td>
                            <td className="px-3 py-3">
                              <span className={`inline-flex rounded border px-2 py-0.5 text-[11px] font-bold ${sev.className}`}>{sev.label}</span>
                            </td>
                            <td className="px-3 py-3">
                              <span className={`inline-flex rounded border px-2 py-0.5 text-[11px] font-bold ${resp.className}`}>{resp.label}</span>
                            </td>
                            <td className="px-3 py-3 text-right font-bold tabular-nums text-slate-900">{formatINR(row.estimated_amount)}</td>
                            <td className="px-3 py-3">
                              <div className="flex items-center gap-2 text-xs font-bold">
                                <Link to={`/site-visits/${row.site_visit_id}/inspect`} className="text-slate-800 hover:underline">
                                  Inspect
                                </Link>
                                <Link to={`/site-visits/${row.site_visit_id}/report`} className="text-[#EA580C] hover:underline">
                                  Report
                                </Link>
                                {row.linked_quotation_id && (
                                  <Link to={`/quotations/${row.linked_quotation_id}`} className="text-emerald-700 hover:underline">
                                    Quote
                                  </Link>
                                )}
                              </div>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </>
            )}
          </SectionCard>
        </>
      )}
    </div>
  );
}
