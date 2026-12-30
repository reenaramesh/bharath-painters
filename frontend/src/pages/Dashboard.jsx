import { useCallback, useEffect, useState } from "react";
import { Link, useOutletContext } from "react-router-dom";
import {
  ArrowRight,
  CheckCircle2,
  ClipboardList,
  Paintbrush,
  PlayCircle,
  RefreshCw,
} from "lucide-react";
import api from "../api/client";
import { dashboardWithInvoiceCount } from "../utils/dashboardInvoiceCount.js";
import useAuth from "../context/useAuth";
import ContractorDashboard from "./ContractorDashboard";
import { DashboardSkeleton } from "../components/dashboard/PilotMotion";
import AdminDashboard from "./AdminDashboard";
import SupportWorkspace from "./SupportWorkspace";
import MobileDashboardShortcuts from "../components/MobileDashboardShortcuts";
import { PageHeader, StatCard, LoadingState } from '../components/ui';
import { useLanguage } from '../i18n/LanguageContext';
import { menuRouteEnabled } from '../utils/menuVisibility';
import "./painter-portal.css";

const PENDING_STATUSES = new Set(["DRAFT", "SENT", "VIEWED", "REVISION_REQUESTED"]);
const APPROVED_STATUSES = new Set(["ACCEPTED", "SCHEDULED", "IN_PROGRESS", "COMPLETED", "CONVERTED"]);

function deriveQuotationCounts(payload) {
  const rows = Array.isArray(payload) ? payload : payload?.results;
  if (!Array.isArray(rows)) return null;
  let pending = 0;
  let approved = 0;
  rows.forEach((row) => {
    const status = String(row?.status || "").toUpperCase();
    if (PENDING_STATUSES.has(status)) pending += 1;
    else if (APPROVED_STATUSES.has(status)) approved += 1;
  });
  return { total: rows.length, pending, approved };
}

export default function Dashboard() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [billing, setBilling] = useState(null);
  const [revenue, setRevenue] = useState(null);
  const [quotationSummary, setQuotationSummary] = useState(null);
  const [revenueLoading, setRevenueLoading] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    if (!user || !["CONTRACTOR", "PAINTER"].includes(user.role)) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setRevenueLoading(user.role === "CONTRACTOR");
    try {
      const [dashboardResponse, billingResponse, invoiceResponse, revenueResponse, quotationsResponse] = await Promise.all([
        api.get(
          user.role === "PAINTER"
            ? "/jobs/applicator-dashboard/"
            : "/quotations/contractor-crm/dashboard/",
        ),
        api.get("/billing/me/").catch(() => null),
        user.role === "CONTRACTOR"
          ? api.get("/quotations/invoices/").catch(() => null)
          : Promise.resolve(null),
        user.role === "CONTRACTOR"
          ? api.get("/billing/contractor-revenue/", { params: { year: new Date().getFullYear() } }).catch(() => null)
          : Promise.resolve(null),
        user.role === "CONTRACTOR"
          ? api.get("/quotations/").catch(() => null)
          : Promise.resolve(null),
      ]);
      setData(user.role === "CONTRACTOR"
        ? dashboardWithInvoiceCount(dashboardResponse.data, invoiceResponse?.data)
        : dashboardResponse.data);
      setBilling(billingResponse?.data ?? null);
      setRevenue(revenueResponse?.data ?? null);
      setQuotationSummary(user.role === "CONTRACTOR" ? deriveQuotationCounts(quotationsResponse?.data) : null);
      setError("");
      return true;
    } catch {
      setError(
        user.role === "PAINTER"
          ? `${user.branding?.employee_singular_label || "Employee"} dashboard could not be loaded.`
          : "Dashboard could not be loaded.",
      );
      return false;
    } finally {
      setLoading(false);
      setRevenueLoading(false);
    }
  }, [user]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (user?.role !== 'CONTRACTOR') return;
    const refresh = () => { if (document.visibilityState === 'visible') load(); };
    window.addEventListener('focus', refresh);
    return () => window.removeEventListener('focus', refresh);
  }, [load, user?.role]);

  if (user?.role === "ADMIN") return <AdminDashboard />;
  if (user?.role === "SUPPORT") return <SupportWorkspace />;
  if (user?.role === "PAINTER") {
    return loading ? (
      <LoadingState label="Loading dashboard…" />
    ) : data ? (
      <div className="space-y-4">
        <ApplicatorDashboard data={data} onRefresh={load} />
        <SubscriptionCard billing={billing} />
      </div>
    ) : (
      <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700" role="alert">
        {error}
        <button onClick={load} className="ml-3 font-semibold underline bp-ui-action">Retry</button>
      </div>
    );
  }
  if (user?.role !== "CONTRACTOR") {
    return (
      <div className="rounded-lg border bg-white p-6">
        <h1 className="bp-ui-page-title">Dashboard</h1>
      </div>
    );
  }
  if (loading && !data) return <DashboardSkeleton />;
  if (!data) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700" role="alert">
        {error}
        <button onClick={load} className="ml-3 font-semibold underline bp-ui-action">Retry</button>
      </div>
    );
  }
  return (
    <ContractorDashboard
      data={data}
      quotationSummary={quotationSummary}
      revenue={revenue}
      revenueLoading={revenueLoading}
      refreshing={loading}
      onRefresh={load}
      error={error}
    >
      <SubscriptionCard billing={billing} />
    </ContractorDashboard>
  );
}

function SubscriptionCard({ billing }) {
  const plan = billing?.plan;
  const subscription = billing?.subscription;
  const end = subscription?.end_date;
  const days = end
    ? Math.max(0, Math.ceil((new Date(`${end}T23:59:59`) - new Date()) / 86400000))
    : null;
  return (
    <Link
      to="/my-packages"
      className="flex items-center gap-3 rounded-lg border border-[var(--bp-line)] bg-[var(--bp-card)] px-4 py-3 transition hover:border-[var(--ui-line-strong)]"
    >
      <span className="grid h-8 w-8 shrink-0 place-items-center rounded-md bg-emerald-50 text-emerald-700">
        <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
      </span>
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-semibold text-[var(--bp-ink)]">
          {plan?.name || "No active package"}
        </p>
        <p className="text-xs text-[var(--bp-muted)]">
          {subscription
            ? `Valid until ${end ? formatDate(end) : "No expiry"}${days !== null ? ` · ${days} days left` : ""}`
            : "Default plan"}
        </p>
      </div>
      <ArrowRight className="h-4 w-4 shrink-0 text-[var(--bp-muted)]" aria-hidden="true" />
    </Link>
  );
}

function formatDate(value) {
  return value
    ? new Date(`${value}T00:00:00`).toLocaleDateString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
      })
    : "—";
}

function ApplicatorDashboard({ data, onRefresh }) {
  const { t } = useLanguage();
  const { employmentStatus = "loading" } = useOutletContext() || {};
  const { user, menuVisibility } = useAuth();
  const c = data.counts || {};
  const employeeWorkspace = employmentStatus === 'in-house';
  return (
    <div className="painter-portal-page painter-dashboard-page space-y-4">
      <PageHeader
        title={`${t('Dashboard')}`}
        actions={
          <>
            {employeeWorkspace && menuRouteEnabled(user?.role, menuVisibility, '/in-house-applicators') && (
              <Link to="/in-house-applicators" className="bp-button bp-button-primary bp-button-sm">
                <ClipboardList size={15} aria-hidden="true" />
                Attendance
              </Link>
            )}
            {menuRouteEnabled(user?.role, menuVisibility, '/painter-assignments') && (
              <Link to="/painter-assignments" className="bp-button bp-button-secondary bp-button-sm">
                <ClipboardList size={15} aria-hidden="true" />
                My assignments
              </Link>
            )}
            <button onClick={onRefresh} className="bp-button bp-button-secondary bp-button-sm" aria-label="Refresh dashboard">
              <RefreshCw size={15} aria-hidden="true" />
              Refresh
            </button>
          </>
        }
      />
      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        <StatCard icon={ClipboardList} label="Assigned" value={c.assigned} tone="brand" />
        <StatCard icon={PlayCircle} label="In progress" value={c.in_progress} tone="info" />
        <StatCard icon={CheckCircle2} label="Completed" value={c.completed} tone="success" />
        <StatCard icon={Paintbrush} label="Active contractors" value={c.active_contractors} tone="warning" />
      </div>
      <MobileDashboardShortcuts mobileOnly />
      <section className="bp-section-card overflow-hidden">
        <header className="flex items-center justify-between">
          <h2 className="bp-ui-section-heading">Recent completed work</h2>
          <Link to="/painter-assignments" className="text-xs font-medium text-[var(--ui-secondary)] hover:underline">
            View assignments
          </Link>
        </header>
        {data.recent_completed?.length ? (
          <div className="overflow-x-auto">
            <table className="bp-ui-table">
              <thead>
                <tr>
                  <th>Ref</th>
                  <th>Property</th>
                  <th>Contractor</th>
                  <th className="bp-ui-numeric">Date</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_completed.map((item) => (
                  <tr key={item.id}>
                    <td className="font-medium whitespace-nowrap">{item.quotation_number || "—"}</td>
                    <td>{item.property || "—"}</td>
                    <td className="text-[var(--bp-muted)]">{item.contractor || "—"}</td>
                    <td className="bp-ui-numeric text-[var(--bp-muted)]">
                      {item.completed_at ? new Date(item.completed_at).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }) : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="p-6 text-center text-sm text-[var(--bp-muted)]">No completed projects yet.</p>
        )}
      </section>
    </div>
  );
}
