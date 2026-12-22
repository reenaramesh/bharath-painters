import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api/client";
import {
  ArrowRight,
  Banknote,
  BriefcaseBusiness,
  Building2,
  CalendarClock,
  CalendarDays,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  FileText,
  ListTodo,
  MessageCircle,
  Plus,
  RefreshCw,
  Ruler,
  Users,
  Wrench,
} from "lucide-react";
import useMobileView from "../hooks/useMobileView.js";
import { recentFirst } from "../utils/workspaceLists.js";
import useAuth from "../context/useAuth";
import { menuRouteEnabled } from "../utils/menuVisibility";
import { Button, ErrorState, StatusBadge } from "../components/ui";
import {
  PremiumDashboardEmpty,
  PremiumDashboardIcon,
  PremiumDashboardMetric,
  PremiumDashboardPanel,
  PremiumServiceDirectory,
} from "../components/dashboard/PremiumDashboardComponents";
import ContractorWorkspaceFeed from "../components/dashboard/ContractorWorkspaceFeed";
import PropertyStage3D from "../components/three/PropertyStage3D.jsx";
import "../components/dashboard/premium-dashboard.css";

const money = (value) => `₹${Number(value || 0).toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;

function PanelLink({ to, children }) {
  return <Link className="contractor-panel-link" to={to}>{children}<ArrowRight size={15} aria-hidden="true" /></Link>;
}

function DateLabel({ value }) {
  if (!value) return "Date not set";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Date not set";
  return date.toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

function ScheduleLabel({ date, time }) {
  if (!date) return "Time to be confirmed";
  const parsed = new Date(`${date}T${time || "00:00:00"}`);
  if (Number.isNaN(parsed.getTime())) return date;
  return parsed.toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

function getQuotationStages(quotations) {
  const stageCounts = new Map();
  quotations.forEach((quotation) => {
    if (!quotation.status) return;
    stageCounts.set(quotation.status, (stageCounts.get(quotation.status) || 0) + 1);
  });
  return [...stageCounts].map(([status, count]) => ({ status, count }));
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

export default function ContractorDashboard({ data = {}, revenue, revenueLoading = false, refreshing = false, onRefresh, error, children }) {
  const mobile = useMobileView();
  const [refreshFeedback, setRefreshFeedback] = useState("");
  const [pendingAttendance, setPendingAttendance] = useState([]);
  const [showInsights, setShowInsights] = useState(false);
  useEffect(() => {
    api.get("/jobs/in-house-applicators/pending-attendance/")
      .then(({ data: rows }) => setPendingAttendance(Array.isArray(rows) ? rows : []))
      .catch(() => setPendingAttendance([]));
  }, [data]);
  const refresh = async () => {
    setRefreshFeedback("");
    const updated = await onRefresh?.();
    if (updated === true) setRefreshFeedback("Workspace updated successfully.");
  };
  const { user, menuVisibility } = useAuth();
  const visible = (to) => menuRouteEnabled(user?.role, menuVisibility, to);
  const counts = data.counts || {};
  const tasks = Array.isArray(data.tasks) ? data.tasks : [];
  const visits = Array.isArray(data.site_visits) ? data.site_visits : [];
  const quotations = Array.isArray(data.recent_quotations) ? data.recent_quotations : [];
  const customers = Array.isArray(data.recent_customers) ? data.recent_customers : [];
  const requests = Array.isArray(data.new_requests) ? data.new_requests : [];
  const pipeline = Array.isArray(data.pipeline) ? data.pipeline : [];
  const quotationStages = getQuotationStages(quotations);
  const revenueByMonth = getRevenueByMonth(revenue);
  const maxMonthlyRevenue = Math.max(0, ...revenueByMonth.map((month) => month.amount));
  const dueTasks = Number(counts.due_tasks || 0);
  const showCreateQuotation = visible("/quotations");
  const metrics = [
    { icon: Users, label: "Customers", value: counts.customers, hint: `${counts.active_leads ?? 0} active leads`, to: "/customers", tone: "blue" },
    { icon: Building2, label: "Properties", value: counts.properties, hint: "Connected customer sites", to: "/properties", tone: "amber" },
    { icon: FileText, label: "Quotations", value: counts.quotations, hint: `${money(counts.quotation_value)} total value`, to: "/quotations", tone: "purple" },
    { icon: Banknote, label: "Payments", value: revenue ? Number(revenue.total_collected) : revenueLoading ? "…" : "—", format: money, hint: revenue ? `${money(revenue.outstanding)} outstanding` : "Open payment register", to: "/contractor-revenue", tone: "green" },
  ];
  const visibleMetrics = metrics.filter((metric) => visible(metric.to));
  const sortedTasks = mobile ? recentFirst(tasks, ["created_at", "next_follow_up"]) : tasks;
  const pipelineTotal = pipeline.reduce((sum, stage) => sum + Number(stage.count || 0), 0);
  const quickActions = [
    visible("/customers") && { to: "/customers?action=add", label: "Add customer", icon: Users },
    visible("/site-visits") && { to: "/site-visits", label: "Site visits", icon: CalendarDays },
    visible("/properties") && { to: "/properties?calculator=1", label: "Measure room", icon: Ruler },
    visible("/work-schedules") && { to: "/work-schedules", label: "Schedules", icon: CalendarClock },
    visible("/messages") && { to: "/messages", label: "Messages", icon: MessageCircle },
  ].filter(Boolean);

  const attentionItems = [
    dueTasks > 0 && {
      key: "overdue-followups",
      to: "/tasks",
      icon: CalendarClock,
      tone: "urgent",
      badge: `${dueTasks} overdue`,
      title: `${dueTasks} customer follow-up${dueTasks === 1 ? "" : "s"} due`,
      detail: "Call or update notes so no lead goes cold.",
      action: "Review follow-ups",
    },
    pendingAttendance.length > 0 && visible("/in-house-applicators") && {
      key: "pending-attendance",
      to: "/in-house-applicators?section=attendance",
      icon: CheckCircle2,
      tone: "warning",
      badge: `${pendingAttendance.length} waiting`,
      title: `${pendingAttendance.length} staff attendance check-in${pendingAttendance.length === 1 ? "" : "s"} to approve`,
      detail: "Confirm today’s worker attendance before payroll.",
      action: "Approve attendance",
    },
    visits.length > 0 && visible("/site-visits") && {
      key: "today-visits",
      to: "/site-visits",
      icon: CalendarDays,
      tone: "info",
      badge: `${visits.length} scheduled`,
      title: `${visits.length} site visit${visits.length === 1 ? "" : "s"} upcoming`,
      detail: `${visits[0]?.customer_name || "Customer"} · ${ScheduleLabel({ date: visits[0]?.scheduled_date, time: visits[0]?.scheduled_time })}`,
      action: "Open visits",
    },
    Number(counts.new_requests || 0) > 0 && visible("/service-requests") && {
      key: "service-requests",
      to: "/service-requests",
      icon: BriefcaseBusiness,
      tone: "info",
      badge: `${counts.new_requests} new`,
      title: `${counts.new_requests} customer service request${counts.new_requests === 1 ? "" : "s"}`,
      detail: requests[0]?.title ? `${requests[0].title} (${requests[0].customer || "Customer"})` : "Reply with an estimate or visit date.",
      action: "View requests",
    },
    Number(counts.unread_messages || 0) > 0 && visible("/messages") && {
      key: "unread-messages",
      to: "/messages",
      icon: MessageCircle,
      tone: "info",
      badge: `${counts.unread_messages} unread`,
      title: `${counts.unread_messages} unread message${counts.unread_messages === 1 ? "" : "s"}`,
      detail: "Open inbox to reply to clients and painters.",
      action: "Open inbox",
    },
    data.profile_completion?.percent < 100 && {
      key: "profile-setup",
      to: "/settings",
      icon: Users,
      tone: "neutral",
      badge: `${data.profile_completion.percent}% ready`,
      title: "Finish your business profile",
      detail: "Add business details and logo so quotations look complete.",
      action: "Complete setup",
    },
  ].filter(Boolean);

  return (
    <div className="contractor-dashboard pilot-dashboard">
      {/* Block 1: Compact greeting, single primary action, and calm quick links */}
      <header className="contractor-clean-hero bp-clean-hero-with-3d">
        <PropertyStage3D variant="hero" mediaQuery="(min-width: 768px)" className="contractor-hero-3d hidden md:block" service="painting" />
        <div className="contractor-clean-hero__top">
          <div>
            <p className="contractor-clean-hero__eyebrow"><span className="pilot-workspace-dot" aria-hidden="true" />Home</p>
            <h1>Namaste, {data.contractor_name || "there"}</h1>
            <p className="contractor-clean-hero__subtitle">See what needs your attention today, check recent quotes, or open any site in one click.</p>
          </div>
          <div className="contractor-clean-hero__actions">
            {showCreateQuotation && (
              <Link className="contractor-clean-hero__primary" to="/quotations/new">
                <Plus size={16} aria-hidden="true" />
                <span>New quotation</span>
              </Link>
            )}
            <Button className="contractor-clean-hero__refresh" variant="secondary" onClick={refresh} disabled={refreshing} aria-busy={refreshing} aria-label="Refresh contractor dashboard">
              <RefreshCw size={15} aria-hidden="true" />
              <span>{refreshing ? "Updating…" : "Refresh"}</span>
            </Button>
          </div>
        </div>
        {quickActions.length > 0 && (
          <nav className="contractor-quick-strip" aria-label="Common actions">
            {quickActions.map((item) => {
              const Icon = item.icon;
              return (
                <Link key={item.to} to={item.to} className="contractor-quick-chip">
                  <Icon size={16} aria-hidden="true" />
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </nav>
        )}
      </header>

      <div className={`pilot-refresh-status ${refreshFeedback && !error ? "is-success" : ""}`} role="status" aria-live="polite">
        {refreshing ? "Updating your workspace…" : !error && refreshFeedback ? <><CheckCircle2 size={16} aria-hidden="true" />{refreshFeedback}</> : null}
      </div>

      {error && <ErrorState message={error} onRetry={onRefresh} />}

      {/* Block 2: Unified Needs Your Attention Today */}
      <section className="contractor-attention-panel" aria-label="Needs your attention today">
        <header className="contractor-attention-panel__header">
          <div>
            <h2>Needs your attention today</h2>
            <p>{attentionItems.length ? `${attentionItems.length} item${attentionItems.length === 1 ? "" : "s"} ready for quick action` : "Nothing urgent pending right now."}</p>
          </div>
        </header>
        {attentionItems.length > 0 ? (
          <div className="contractor-attention-list">
            {attentionItems.map((item) => {
              const Icon = item.icon;
              return (
                <Link key={item.key} to={item.to} className={`contractor-attention-row is-${item.tone}`}>
                  <span className="contractor-attention-row__icon" aria-hidden="true"><Icon size={18} /></span>
                  <span className="contractor-attention-row__copy">
                    <span className="contractor-attention-row__title-line">
                      <strong>{item.title}</strong>
                      <span className="contractor-attention-row__badge">{item.badge}</span>
                    </span>
                    <span className="contractor-attention-row__detail">{item.detail}</span>
                  </span>
                  <span className="contractor-attention-row__cta">{item.action}<ArrowRight size={15} aria-hidden="true" /></span>
                </Link>
              );
            })}
          </div>
        ) : (
          <div className="contractor-attention-clear" role="status">
            <CheckCircle2 size={18} aria-hidden="true" />
            <span>You’re all caught up. No overdue follow-ups or pending attendance approvals.</span>
          </div>
        )}
      </section>

      {/* Block 3: 4 Key Summary Numbers + Recent Quotations & Recent Customers */}
      <section className="contractor-dashboard__metrics" aria-label="Workspace overview">
        {visibleMetrics.map((metric) => <PremiumDashboardMetric key={metric.label} {...metric} animate />)}
      </section>

      <div className="contractor-recent-grid">
        <PremiumDashboardPanel title="Recent quotations" action={<PanelLink to="/quotations">View all</PanelLink>}>
          {quotations.length ? quotations.slice(0, 4).map((item) => <Link className="premium-dashboard-quote" key={item.id} to={`/quotations/${item.id}`}>
            <PremiumDashboardIcon icon={FileText} tone="blue" />
            <span className="premium-dashboard-quote__main"><strong>{item.property}</strong><span>{item.customer} · {item.number}</span></span>
            <span className="premium-dashboard-quote__side"><StatusBadge status={item.status} /><strong>{money(item.amount)}</strong></span>
          </Link>) : <PremiumDashboardEmpty title="No quotations yet" description="Create your first quote to share pricing with a customer." />}
          {showCreateQuotation && <Link className="premium-dashboard-create" to="/quotations/new"><Plus size={16} aria-hidden="true" />Create quotation</Link>}
        </PremiumDashboardPanel>

        <PremiumDashboardPanel title="Recent customers" action={<PanelLink to="/customers">Customer directory</PanelLink>}>
          {customers.length ? <div className="premium-dashboard-customers">{customers.slice(0, 4).map((item) => <Link className="premium-dashboard-record" key={item.id} to={`/customers/${item.id}`}>
            <span className="premium-dashboard-customer-avatar" aria-hidden="true">{item.name?.charAt(0).toUpperCase() || "?"}</span>
            <span className="premium-dashboard-record__content"><strong>{item.name}</strong><span>{[item.mobile, item.city].filter(Boolean).join(" · ")}</span></span>
            <StatusBadge status={item.status} />
          </Link>)}</div> : <PremiumDashboardEmpty title="No customers yet" description="Add or connect a customer to start a site visit or quote." />}
        </PremiumDashboardPanel>
      </div>

      {/* Expandable secondary charts, schedules, activity feed, and service catalogue */}
      <div className="contractor-insights-drawer">
        <button
          type="button"
          className="contractor-insights-toggle"
          aria-expanded={showInsights}
          aria-controls="contractor-more-insights"
          onClick={() => setShowInsights((current) => !current)}
        >
          <span>
            <strong>More business insights & service directory</strong>
            <small>{showInsights ? "Hide charts, pipeline stages, activity feed, and service catalogue" : "Open monthly revenue chart, pipelines, follow-up list, team feed, and services"}</small>
          </span>
          {showInsights ? <ChevronUp size={18} aria-hidden="true" /> : <ChevronDown size={18} aria-hidden="true" />}
        </button>

        {showInsights && (
          <div id="contractor-more-insights" className="contractor-insights-content">
            <div className="contractor-dashboard__grid">
              <PremiumDashboardPanel className="pilot-revenue-panel" title="Revenue & payments" action={<PanelLink to="/contractor-revenue">Payment register</PanelLink>}>
                {revenueLoading && !revenue ? <p className="premium-dashboard-loading" role="status">Loading payment summary…</p> : revenue ? <>
                  <div className="premium-dashboard-revenue-total"><span>Collected this year</span><strong>{money(revenue.total_collected)}</strong><span>{money(revenue.advance_received)} in advances · {money(revenue.invoice_payments)} against invoices</span></div>
                  <p className="pilot-chart-caption">Monthly receipts · {revenue.year}</p>
                  <div className="premium-dashboard-revenue-chart" role="list" aria-label={`Monthly receipts for ${revenue.year}`}>
                    {revenueByMonth.map((month) => <div className="premium-dashboard-revenue-month" key={month.month}>
                      <span className="premium-dashboard-revenue-bar-track" role="listitem" tabIndex={0} aria-label={`${month.label}: ${money(month.amount)}`} data-value={money(month.amount)}><span className="premium-dashboard-revenue-bar" style={{ height: `${maxMonthlyRevenue ? Math.max(0, (month.amount / maxMonthlyRevenue) * 100) : 0}%` }} /></span>
                      <span>{month.label}</span>
                    </div>)}
                  </div>
                  {!maxMonthlyRevenue && <p className="pilot-chart-caption">No receipts recorded for this year yet.</p>}
                </> : <PremiumDashboardEmpty title="Payment summary unavailable" description="Open the payment register to review receipts and balances." />}
              </PremiumDashboardPanel>

              <PremiumDashboardPanel className="pilot-customer-pipeline" title="Customer pipeline" action={<PanelLink to="/customers">Manage customers</PanelLink>}>
                {pipeline.length ? <div className="contractor-dashboard__pipeline">
                  <div className="contractor-dashboard__pipeline-track" role="img" aria-label={`Customer pipeline with ${pipelineTotal} customers across ${pipeline.length} stages`}>
                    {pipeline.map((stage) => <span key={stage.status} className="contractor-dashboard__pipeline-segment" style={{ flexGrow: Math.max(0, Number(stage.count) || 0) }} title={`${stage.label}: ${stage.count}`} />)}
                  </div>
                  <ul className="contractor-dashboard__pipeline-list">{pipeline.map((stage) => <li key={stage.status}><span>{stage.label}</span><strong>{stage.count}</strong></li>)}</ul>
                  <span className="contractor-dashboard__pipeline-caption">{pipelineTotal} connected customer{pipelineTotal === 1 ? "" : "s"} by current status</span>
                </div> : <PremiumDashboardEmpty title="Pipeline is empty" description="Customer stages will appear as your CRM grows." />}
              </PremiumDashboardPanel>

              <div className="contractor-dashboard__column">
                <PremiumDashboardPanel title="Quotation pipeline" action={<PanelLink to="/quotations">View quotations</PanelLink>}>
                  <p className="premium-dashboard-panel__description">Recent quotation stages in your workspace.</p>
                  {quotationStages.length ? <div className="contractor-dashboard__quotation-pipeline">
                    <div className="contractor-dashboard__quotation-track" role="img" aria-label={`Recent quotation statuses: ${quotationStages.map((stage) => `${stage.status}, ${stage.count}`).join("; ")}`}>
                      {quotationStages.map((stage, index) => <span key={stage.status} className={`contractor-dashboard__quotation-segment contractor-dashboard__quotation-segment--${index % 6}`} style={{ flexGrow: stage.count }} title={`${stage.status}: ${stage.count}`} />)}
                    </div>
                    <ul className="contractor-dashboard__quotation-list">
                      {quotationStages.map((stage) => <li key={stage.status}><span><StatusBadge status={stage.status} /></span><strong>{stage.count}</strong></li>)}
                    </ul>
                  </div> : <PremiumDashboardEmpty title="No quotation stages yet" description="Quotations will appear here as they are created." />}
                </PremiumDashboardPanel>

                <PremiumDashboardPanel title="Today’s site visits" action={<PanelLink to="/site-visits">View calendar</PanelLink>}>
                  {visits.length ? <div className="premium-dashboard-schedule">{visits.slice(0, 5).map((visit) => <Link className="premium-dashboard-record" key={visit.id} to={visit.customer_id ? `/customers/${visit.customer_id}` : "/site-visits"}>
                    <PremiumDashboardIcon icon={CalendarDays} tone="amber" />
                    <span className="premium-dashboard-record__content"><strong>{visit.customer_name}</strong><span>{visit.property_name || visit.opportunity_title || "Site visit"}</span></span>
                    <span className="premium-dashboard-record__meta">{ScheduleLabel({ date: visit.scheduled_date, time: visit.scheduled_time })}</span>
                  </Link>)}</div> : <PremiumDashboardEmpty title="No scheduled site visits" description="Scheduled visits and measurements will appear here." />}
                </PremiumDashboardPanel>
              </div>

              <div className="contractor-dashboard__column">
                <PremiumDashboardPanel title="Follow-ups & reminders" action={<PanelLink to="/tasks">View all</PanelLink>}>
                  {sortedTasks.length ? <div className="premium-dashboard-followups">{sortedTasks.slice(0, 5).map((task) => <article className="premium-dashboard-record" key={task.id}>
                    <PremiumDashboardIcon icon={task.overdue ? CalendarClock : ListTodo} tone={task.overdue ? "rose" : "purple"} />
                    <span className="premium-dashboard-record__content"><Link to={`/customers/${task.customer}`}><strong>{task.customer_name}</strong></Link><span>{task.comment || task.type?.replaceAll("_", " ")}</span><span>{DateLabel({ value: task.next_follow_up })}</span>{task.customer_mobile && <a className="premium-dashboard-record__phone" href={`tel:${task.customer_mobile}`} aria-label={`Call ${task.customer_name} at ${task.customer_mobile}`}><MessageCircle size={13} aria-hidden="true" />{task.customer_mobile}</a>}</span>
                    {task.overdue && <StatusBadge status="OVERDUE" label="Overdue" />}
                  </article>)}</div> : <PremiumDashboardEmpty title="All caught up" description="New customer follow-ups will show up here." />}
                </PremiumDashboardPanel>

                <PremiumDashboardPanel title="Jobs & team" className="contractor-dashboard__jobs-team" action={<PanelLink to="/jobs">Open jobs</PanelLink>}>
                  <div className="premium-dashboard-team-links">
                    {visible("/in-house-applicators") && <Link className="premium-dashboard-record" to="/in-house-applicators?section=attendance"><PremiumDashboardIcon icon={CheckCircle2} tone={pendingAttendance.length ? "amber" : "green"} /><span className="premium-dashboard-record__content"><strong>Pending attendance approvals</strong><span>{pendingAttendance.length ? "Review employee check-ins" : "All check-ins reviewed"}</span></span><strong className="premium-dashboard-record__meta">{pendingAttendance.length}</strong></Link>}
                    {visible("/contractor-network") && <Link className="premium-dashboard-record" to="/contractor-network"><PremiumDashboardIcon icon={Users} tone="purple" /><span className="premium-dashboard-record__content"><strong>Partner contractors</strong><span>Available painters and partner teams</span></span><strong className="premium-dashboard-record__meta">{counts.active_applicators ?? 0}</strong></Link>}
                    {visible("/subcontract-work-orders") && <Link className="premium-dashboard-record" to="/subcontract-work-orders"><PremiumDashboardIcon icon={Wrench} tone="amber" /><span className="premium-dashboard-record__content"><strong>Partner work orders</strong><span>Assignments and subcontractor jobs</span></span><ArrowRight size={16} aria-hidden="true" /></Link>}
                  </div>
                </PremiumDashboardPanel>
              </div>
            </div>

            <div className="pilot-workspace-feeds"><ContractorWorkspaceFeed refreshKey={data} /></div>
            {visible("/master-services") && <PremiumServiceDirectory />}
          </div>
        )}
      </div>

      {children && <div className="contractor-dashboard__footer">{children}<span className="contractor-subscription-note"><CheckCircle2 size={15} aria-hidden="true" />Plan and account details</span></div>}
    </div>
  );
}
