import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  CalendarClock,
  CalendarDays,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock3,
  FileText,
  ListTodo,
  MessageCircle,
  Plus,
  RefreshCw,
  Ruler,
  Users,
  Wrench,
} from "lucide-react";
import api from "../api/client";
import useAuth from "../context/useAuth";
import { menuRouteEnabled } from "../utils/menuVisibility";
import { Button, ErrorState, PageHeader, StatCard, StatusBadge } from "../components/ui";
import ContractorWorkspaceFeed from "../components/dashboard/ContractorWorkspaceFeed";
import "../components/dashboard/premium-dashboard.css";

const money = (value) => `₹${Number(value || 0).toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;

function ScheduleLabel({ date, time }) {
  if (!date) return "TBD";
  const parsed = new Date(`${date}T${time || "00:00:00"}`);
  if (Number.isNaN(parsed.getTime())) return date;
  return parsed.toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

function getRevenueByMonth(revenue) {
  const year = Number(revenue?.year) || new Date().getFullYear();
  const monthly = Array.from({ length: 12 }, (_, month) => ({
    month,
    label: new Date(year, month, 1).toLocaleString("en-IN", { month: "short" }),
    amount: 0,
  }));
  (revenue?.receipts || []).forEach((receipt) => {
    const month = Number(String(receipt.date || "").slice(5, 7)) - 1;
    if (month < 0 || month > 11) return;
    monthly[month].amount += Number(receipt.amount) || 0;
  });
  return monthly;
}

export default function ContractorDashboard({
  data = {},
  quotationSummary = null,
  revenue,
  revenueLoading = false,
  refreshing = false,
  onRefresh,
  error,
  children,
}) {
  const navigate = useNavigate();
  const [pendingAttendance, setPendingAttendance] = useState([]);
  const [showInsights, setShowInsights] = useState(false);

  useEffect(() => {
    api.get("/jobs/in-house-applicators/pending-attendance/")
      .then(({ data: rows }) => setPendingAttendance(Array.isArray(rows) ? rows : []))
      .catch(() => setPendingAttendance([]));
  }, [data]);

  const { user, menuVisibility } = useAuth();
  const visible = (to) => menuRouteEnabled(user?.role, menuVisibility, to);
  const counts = data.counts || {};
  const tasks = Array.isArray(data.tasks) ? data.tasks : [];
  const visits = Array.isArray(data.site_visits) ? data.site_visits : [];
  const quotations = Array.isArray(data.recent_quotations) ? data.recent_quotations : [];
  const pipeline = Array.isArray(data.pipeline) ? data.pipeline : [];
  const revenueByMonth = getRevenueByMonth(revenue);
  const maxMonthlyRevenue = Math.max(0, ...revenueByMonth.map((month) => month.amount));
  const dueTasks = Number(counts.due_tasks || 0);
  const showCreateQuotation = visible("/quotations");

  const pendingQuotations = quotationSummary?.pending
    ?? quotations.filter((q) => ["DRAFT", "SENT", "VIEWED", "REVISION_REQUESTED"].includes(String(q.status || "").toUpperCase())).length;
  const approvedQuotations = quotationSummary?.approved
    ?? quotations.filter((q) => ["ACCEPTED", "SCHEDULED", "IN_PROGRESS", "COMPLETED", "CONVERTED"].includes(String(q.status || "").toUpperCase())).length;
  const totalQuotations = quotationSummary?.total ?? counts.quotations ?? quotations.length;

  const attentionItems = [
    dueTasks > 0 && {
      key: "overdue-followups",
      to: "/tasks",
      icon: CalendarClock,
      label: `${dueTasks} overdue follow-up${dueTasks === 1 ? "" : "s"}`,
      tone: "danger",
    },
    pendingAttendance.length > 0 && visible("/in-house-applicators") && {
      key: "pending-attendance",
      to: "/in-house-applicators?section=attendance",
      icon: CheckCircle2,
      label: `${pendingAttendance.length} attendance check-in${pendingAttendance.length === 1 ? "" : "s"} pending`,
      tone: "warning",
    },
    visits.length > 0 && visible("/site-visits") && {
      key: "today-visits",
      to: "/site-visits",
      icon: CalendarDays,
      label: `${visits.length} upcoming site visit${visits.length === 1 ? "" : "s"}`,
      tone: "info",
    },
    Number(counts.new_requests || 0) > 0 && visible("/service-requests") && {
      key: "service-requests",
      to: "/service-requests",
      icon: ListTodo,
      label: `${counts.new_requests} new service request${counts.new_requests === 1 ? "" : "s"}`,
      tone: "info",
    },
    Number(counts.unread_messages || 0) > 0 && visible("/messages") && {
      key: "unread-messages",
      to: "/messages",
      icon: MessageCircle,
      label: `${counts.unread_messages} unread message${counts.unread_messages === 1 ? "" : "s"}`,
      tone: "info",
    },
  ].filter(Boolean);

  const quickLinks = [
    visible("/customers") && { to: "/customers?action=add", label: "Add customer", icon: Users },
    visible("/properties") && { to: "/properties?calculator=1", label: "Measure room", icon: Ruler },
    visible("/site-visits") && { to: "/site-visits", label: "Site visits", icon: CalendarDays },
    visible("/work-schedules") && { to: "/work-schedules", label: "Schedules", icon: CalendarClock },
    visible("/messages") && { to: "/messages", label: "Messages", icon: MessageCircle },
  ].filter(Boolean);

  return (
    <div className="space-y-4">
      <PageHeader
        title="Dashboard"
        actions={
          <>
            <Button
              variant="secondary"
              size="sm"
              onClick={onRefresh}
              disabled={refreshing}
              aria-busy={refreshing}
              aria-label="Refresh dashboard"
            >
              <RefreshCw size={14} aria-hidden="true" />
              <span>{refreshing ? "Updating…" : "Refresh"}</span>
            </Button>
            {showCreateQuotation && (
              <Link className="bp-button bp-button-primary bp-button-sm" to="/quotations/new">
                <Plus size={14} aria-hidden="true" />
                <span>New quotation</span>
              </Link>
            )}
          </>
        }
      />

      {error && <ErrorState message={error} onRetry={onRefresh} />}

      <section className="grid grid-cols-2 gap-3 lg:grid-cols-4" aria-label="Key metrics">
        <StatCard
          icon={FileText}
          label="Total quotations"
          value={totalQuotations}
          tone="brand"
          onClick={visible("/quotations") ? () => navigate("/quotations") : undefined}
        />
        <StatCard
          icon={Clock3}
          label="Pending quotations"
          value={pendingQuotations}
          tone="warning"
          onClick={visible("/quotations") ? () => navigate("/quotations?status=SENT") : undefined}
        />
        <StatCard
          icon={CheckCircle2}
          label="Approved quotations"
          value={approvedQuotations}
          tone="success"
          onClick={visible("/quotations") ? () => navigate("/quotations?status=ACCEPTED") : undefined}
        />
        <StatCard
          icon={Users}
          label="Total customers"
          value={counts.customers ?? 0}
          tone="info"
          onClick={visible("/customers") ? () => navigate("/customers") : undefined}
        />
      </section>

      {attentionItems.length > 0 && (
        <div className="flex flex-wrap items-center gap-2" role="region" aria-label="Pending actions">
          {attentionItems.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.key}
                to={item.to}
                className="inline-flex min-h-8 items-center gap-1.5 rounded-lg border border-[var(--bp-line)] bg-[var(--bp-card)] px-3 py-1.5 text-xs font-medium text-[var(--bp-ink)] transition hover:border-[var(--ui-line-strong)]"
              >
                <Icon size={13} className="text-[var(--ui-secondary)]" aria-hidden="true" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </div>
      )}

      {quickLinks.length > 0 && (
        <nav className="flex flex-wrap items-center gap-1.5" aria-label="Quick actions">
          {quickLinks.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.to}
                to={item.to}
                className="inline-flex min-h-8 items-center gap-1.5 rounded-md border border-transparent px-2.5 py-1 text-xs font-medium text-[var(--bp-muted)] transition hover:border-[var(--bp-line)] hover:bg-[var(--bp-card)] hover:text-[var(--bp-ink)]"
              >
                <Icon size={13} aria-hidden="true" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>
      )}

      <div className="grid gap-4 xl:grid-cols-3">
        <section className="bp-section-card overflow-hidden xl:col-span-2">
          <header className="flex items-center justify-between gap-2">
            <h2 className="bp-ui-section-heading">Recent quotations</h2>
            {visible("/quotations") && (
              <Link to="/quotations" className="inline-flex items-center gap-1 text-xs font-medium text-[var(--ui-secondary)] hover:underline">
                View all <ArrowRight size={13} aria-hidden="true" />
              </Link>
            )}
          </header>
          {quotations.length ? (
            <>
              <div className="hidden overflow-x-auto md:block">
                <table className="bp-ui-table">
                  <thead>
                    <tr>
                      <th>Quotation</th>
                      <th>Customer</th>
                      <th>Property</th>
                      <th>Status</th>
                      <th className="bp-ui-numeric">Amount</th>
                    </tr>
                  </thead>
                  <tbody>
                    {quotations.slice(0, 6).map((item) => (
                      <tr
                        key={item.id}
                        className="cursor-pointer"
                        onClick={() => navigate(`/quotations/${item.id}`)}
                      >
                        <td className="whitespace-nowrap font-medium">
                          <Link to={`/quotations/${item.id}`} onClick={(e) => e.stopPropagation()} className="hover:underline">
                            {item.number || `#${item.id}`}
                          </Link>
                        </td>
                        <td>{item.customer || "—"}</td>
                        <td className="text-[var(--bp-muted)]">{item.property || "—"}</td>
                        <td><StatusBadge status={item.status} /></td>
                        <td className="bp-ui-numeric font-medium">{money(item.amount)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="divide-y divide-[var(--bp-line)] md:hidden">
                {quotations.slice(0, 6).map((item) => (
                  <Link
                    key={item.id}
                    to={`/quotations/${item.id}`}
                    className="flex items-center justify-between gap-3 px-4 py-3 hover:bg-[var(--bp-canvas)]"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-[var(--bp-ink)]">{item.property || item.number}</p>
                      <p className="truncate text-xs text-[var(--bp-muted)]">{item.customer} · {item.number}</p>
                    </div>
                    <div className="flex shrink-0 flex-col items-end gap-1">
                      <span className="text-sm font-semibold tabular-nums text-[var(--bp-ink)]">{money(item.amount)}</span>
                      <StatusBadge status={item.status} />
                    </div>
                  </Link>
                ))}
              </div>
            </>
          ) : (
            <div className="p-8 text-center">
              <p className="text-sm text-[var(--bp-muted)]">No quotations yet.</p>
              {showCreateQuotation && (
                <Link to="/quotations/new" className="bp-button bp-button-primary bp-button-sm mt-3">
                  <Plus size={14} aria-hidden="true" />
                  New quotation
                </Link>
              )}
            </div>
          )}
        </section>

        <div className="space-y-4">
          <ContractorWorkspaceFeed refreshKey={data} />
        </div>
      </div>

      <section className="bp-section-card overflow-hidden">
        <button
          type="button"
          className="flex w-full items-center justify-between px-4 py-3 text-left text-sm font-medium text-[var(--bp-ink)] hover:bg-[var(--bp-canvas)]"
          aria-expanded={showInsights}
          aria-controls="contractor-more-insights"
          onClick={() => setShowInsights((current) => !current)}
        >
          <span>Revenue, visits & follow-ups</span>
          {showInsights ? <ChevronUp size={16} aria-hidden="true" /> : <ChevronDown size={16} aria-hidden="true" />}
        </button>

        {showInsights && (
          <div id="contractor-more-insights" className="grid gap-4 border-t border-[var(--bp-line)] p-4 lg:grid-cols-2">
            <div className="rounded-lg border border-[var(--bp-line)] p-4">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="text-sm font-semibold text-[var(--bp-ink)]">Revenue ({revenue?.year || new Date().getFullYear()})</h3>
                {visible("/contractor-revenue") && (
                  <Link to="/contractor-revenue" className="text-xs font-medium text-[var(--ui-secondary)] hover:underline">Register</Link>
                )}
              </div>
              {revenueLoading && !revenue ? (
                <p className="text-xs text-[var(--bp-muted)]">Loading…</p>
              ) : revenue ? (
                <>
                  <p className="mb-3 text-xl font-semibold tabular-nums text-[var(--bp-ink)]">
                    {money(revenue.total_collected)}
                    <span className="ml-2 text-xs font-normal text-[var(--bp-muted)]">
                      {money(revenue.outstanding)} outstanding
                    </span>
                  </p>
                  <div className="premium-dashboard-revenue-chart" role="list" aria-label={`Monthly receipts for ${revenue.year}`}>
                    {revenueByMonth.map((month) => (
                      <div className="premium-dashboard-revenue-month" key={month.month}>
                        <span
                          className="premium-dashboard-revenue-bar-track"
                          role="listitem"
                          tabIndex={0}
                          aria-label={`${month.label}: ${money(month.amount)}`}
                          data-value={money(month.amount)}
                        >
                          <span
                            className="premium-dashboard-revenue-bar"
                            style={{ height: `${maxMonthlyRevenue ? Math.max(0, (month.amount / maxMonthlyRevenue) * 100) : 0}%` }}
                          />
                        </span>
                        <span>{month.label}</span>
                      </div>
                    ))}
                  </div>
                </>
              ) : (
                <p className="text-xs text-[var(--bp-muted)]">No payment data.</p>
              )}
            </div>

            <div className="space-y-4">
              <div className="rounded-lg border border-[var(--bp-line)] p-4">
                <div className="mb-2 flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-[var(--bp-ink)]">Upcoming site visits</h3>
                  <Link to="/site-visits" className="text-xs font-medium text-[var(--ui-secondary)] hover:underline">View all</Link>
                </div>
                {visits.length ? (
                  <ul className="divide-y divide-[var(--bp-line)]">
                    {visits.slice(0, 4).map((visit) => (
                      <li key={visit.id} className="flex items-center justify-between gap-2 py-2 text-xs">
                        <span className="min-w-0 truncate font-medium text-[var(--bp-ink)]">
                          {visit.customer_name}{visit.property_name ? ` · ${visit.property_name}` : ""}
                        </span>
                        <span className="shrink-0 text-[var(--bp-muted)]">{ScheduleLabel({ date: visit.scheduled_date, time: visit.scheduled_time })}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-xs text-[var(--bp-muted)]">No upcoming visits.</p>
                )}
              </div>

              <div className="rounded-lg border border-[var(--bp-line)] p-4">
                <div className="mb-2 flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-[var(--bp-ink)]">Follow-ups</h3>
                  <Link to="/tasks" className="text-xs font-medium text-[var(--ui-secondary)] hover:underline">View all</Link>
                </div>
                {tasks.length ? (
                  <ul className="divide-y divide-[var(--bp-line)]">
                    {tasks.slice(0, 4).map((task) => (
                      <li key={task.id} className="flex items-center justify-between gap-2 py-2 text-xs">
                        <Link to={`/customers/${task.customer}`} className="min-w-0 truncate font-medium text-[var(--bp-ink)] hover:underline">
                          {task.customer_name}
                        </Link>
                        {task.overdue ? <StatusBadge status="OVERDUE" label="Overdue" /> : <span className="shrink-0 text-[var(--bp-muted)]">{task.type?.replaceAll("_", " ")}</span>}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-xs text-[var(--bp-muted)]">No pending follow-ups.</p>
                )}
              </div>

              {pipeline.length > 0 && (
                <div className="rounded-lg border border-[var(--bp-line)] p-4">
                  <div className="mb-2 flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-[var(--bp-ink)]">Customer pipeline</h3>
                    <Link to="/customers" className="text-xs font-medium text-[var(--ui-secondary)] hover:underline">Customers</Link>
                  </div>
                  <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-xs sm:grid-cols-3">
                    {pipeline.map((stage) => (
                      <div key={stage.status} className="flex items-center justify-between gap-2 py-0.5">
                        <span className="truncate text-[var(--bp-muted)]">{stage.label}</span>
                        <span className="font-semibold tabular-nums text-[var(--bp-ink)]">{stage.count}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {(visible("/contractor-network") || visible("/subcontract-work-orders")) && (
                <div className="flex flex-wrap gap-2">
                  {visible("/contractor-network") && (
                    <Link to="/contractor-network" className="bp-button bp-button-secondary bp-button-sm">
                      <Users size={14} aria-hidden="true" />
                      Partner contractors ({counts.active_applicators ?? 0})
                    </Link>
                  )}
                  {visible("/subcontract-work-orders") && (
                    <Link to="/subcontract-work-orders" className="bp-button bp-button-secondary bp-button-sm">
                      <Wrench size={14} aria-hidden="true" />
                      Work orders
                    </Link>
                  )}
                </div>
              )}
            </div>
          </div>
        )}
      </section>

      {children && <div>{children}</div>}
    </div>
  );
}
