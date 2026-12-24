import {
  Activity,
  BarChart3,
  BriefcaseBusiness,
  Building2,
  CalendarCheck,
  CalendarClock,
  Camera,
  CircleHelp,
  ClipboardList,
  CreditCard,
  FileText,
  Globe,
  Handshake,
  ListTodo,
  MessageCircle,
  Network,
  Palette,
  Phone,
  ReceiptText,
  Ruler,
  Settings,
  Star,
  Target,
  Users,
  Wrench,
} from "lucide-react";
import { Link, useLocation } from "react-router-dom";
import useAuth from "../context/useAuth";
import { useLanguage } from "../i18n/LanguageContext";
import { menuRouteEnabled } from "../utils/menuVisibility";
import useWorkspaceTabs from "./useWorkspaceTabs";

const HUBS = {
  clients: {
    label: "Clients & Visits sections",
    links: [
      { label: "Customers", to: "/customers", icon: Users, roles: ["CONTRACTOR"] },
      { label: "Leads", to: "/opportunities", icon: Target, roles: ["CONTRACTOR"], match: ["/opportunities", "/leads"] },
      { label: "Follow-ups", to: "/tasks", icon: ListTodo, roles: ["CONTRACTOR"] },
      { label: "Site Visits", to: "/site-visits", icon: CalendarCheck, roles: ["CONTRACTOR"] },
      { label: "Call Inbox", to: "/call-inbox", icon: Phone, roles: ["CONTRACTOR"] },
      { label: "Connected Sites", to: "/connected-sites", icon: Globe, roles: ["CONTRACTOR"] },
    ],
  },
  properties: {
    label: "Properties sections",
    links: [
      { label: "Properties & Rooms", to: "/properties", icon: Building2, roles: ["CONTRACTOR"] },
      { label: "Inspection Dashboard", to: "/property-management", icon: ClipboardList, roles: ["CONTRACTOR"] },
      { label: "My Properties", to: "/customer-properties", icon: Building2, roles: ["CUSTOMER"] },
      { label: "Shared Measurements", to: "/measurement-access", icon: Ruler, roles: ["CUSTOMER"] },
    ],
  },
  work: {
    label: "Work & Dates sections",
    links: [
      { label: "Work Schedules", to: "/work-schedules", icon: CalendarClock, roles: ["CONTRACTOR", "CUSTOMER"] },
      { label: "Change Dates", to: "/work-reschedules", icon: CalendarCheck, roles: ["CONTRACTOR"] },
      { label: "Work Changes", to: "/work-changes", icon: ClipboardList, roles: ["CONTRACTOR", "CUSTOMER"] },
      { label: "Work Photos", to: "/work-photos", icon: Camera, roles: ["CONTRACTOR", "CUSTOMER", "PAINTER", "ADMIN"] },
      { label: "Completed", to: "/completed-work", icon: CalendarCheck, roles: ["CONTRACTOR", "CUSTOMER"] },
      { label: "Reviews", to: "/work-reviews", icon: Star, roles: ["CONTRACTOR", "PAINTER"] },
    ],
  },
  team: {
    label: "Team & Jobs sections",
    links: [
      { label: "Staff & Attendance", to: "/in-house-applicators", icon: Users, roles: ["CONTRACTOR"] },
      { label: "Jobs & Hiring", to: "/jobs", icon: BriefcaseBusiness, roles: ["CONTRACTOR"], match: ["/jobs", "/job-activity", "/applicator-bookings", "/painter-contacts", "/applicator-team"] },
      { label: "Labour Feed", to: "/labour-feed", icon: Users, roles: ["CONTRACTOR", "PAINTER"] },
      { label: "Work Orders", to: "/subcontract-work-orders", icon: Handshake, roles: ["CONTRACTOR"] },
      { label: "Partner Contractors", to: "/contractor-network", icon: Network, roles: ["CONTRACTOR"] },
    ],
  },
  money: {
    label: "Payments sections",
    links: [
      { label: "Invoices", to: "/invoices", icon: FileText, roles: ["CONTRACTOR"] },
      { label: "Payments & Revenue", to: "/contractor-revenue", icon: ReceiptText, roles: ["CONTRACTOR"] },
    ],
  },
  messages: {
    label: "Messages & Help sections",
    links: [
      { label: "Messages", to: "/messages", icon: MessageCircle, roles: ["CONTRACTOR", "PAINTER", "CUSTOMER"] },
      { label: "Service Requests", to: "/service-requests", icon: ClipboardList, roles: ["CONTRACTOR", "CUSTOMER"] },
      { label: "My Contractors", to: "/customer/connections", icon: Network, roles: ["CUSTOMER"] },
      { label: "Review Contractors", to: "/customer-reviews", icon: Star, roles: ["CUSTOMER"] },
      { label: "Support Tickets", to: "/support-tickets", icon: CircleHelp, roles: ["CONTRACTOR", "PAINTER", "CUSTOMER"] },
    ],
  },
  settings: {
    label: "Settings & Setup sections",
    links: [
      { label: "General Settings", to: "/settings", icon: Settings, roles: ["CONTRACTOR", "PAINTER"] },
      { label: "Services & Rates", to: "/master-services", icon: Wrench, roles: ["CONTRACTOR"] },
      { label: "Reports", to: "/reports", icon: BarChart3, roles: ["CONTRACTOR"] },
      { label: "Subscription", to: "/my-packages", icon: CreditCard, roles: ["CONTRACTOR", "PAINTER"] },
      { label: "Colors & Shades", to: "/colors-shades", icon: Palette, roles: ["CONTRACTOR", "PAINTER", "CUSTOMER"] },
      { label: "Activity Log", to: "/activity-log", icon: Activity, roles: ["CONTRACTOR", "PAINTER", "CUSTOMER"] },
      { label: "Appearance", to: "/appearance", icon: Palette, roles: ["CUSTOMER"] },
    ],
  },
};

function hubForRoute(pathname, role) {
  if (!pathname || !["CONTRACTOR", "CUSTOMER", "PAINTER"].includes(role)) return null;
  for (const [hubKey, config] of Object.entries(HUBS)) {
    const matched = config.links.some((link) => {
      if (!link.roles.includes(role)) return false;
      const paths = link.match || [link.to];
      return paths.some((base) => pathname === base || pathname.startsWith(`${base}/`));
    });
    if (matched) return hubKey;
  }
  return null;
}

export default function WorkspaceHubTabs({ hub }) {
  const { pathname } = useLocation();
  const { user, menuVisibility } = useAuth();
  const { t } = useLanguage();
  const resolvedHub = hub || hubForRoute(pathname, user?.role);
  const config = HUBS[resolvedHub];
  const navRef = useWorkspaceTabs(pathname);

  if (!config || !user?.role) return null;

  const visible = config.links.filter(
    (item) => item.roles.includes(user.role) && menuRouteEnabled(user.role, menuVisibility, item.to),
  );
  if (visible.length <= 1) return null;

  return (
    <nav
      ref={navRef}
      aria-label={t(config.label)}
      className="bp-workspace-tabs mb-4 flex min-w-0 max-w-full shrink-0 gap-2 overflow-x-auto pb-1"
    >
      {visible.map((item) => {
        const Icon = item.icon;
        const paths = item.match || [item.to];
        const active = paths.some((base) => pathname === base || pathname.startsWith(`${base}/`));
        return (
          <Link
            key={item.to}
            to={item.to}
            aria-current={active ? "page" : undefined}
            className={`inline-flex min-h-11 shrink-0 items-center gap-2 rounded-xl border px-3.5 text-sm font-semibold transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--bp-brand,#EA580C)] ${
              active
                ? "border-[var(--bp-brand,#EA580C)] bg-orange-50 text-[var(--bp-brand-dark,#C2410C)] dark:bg-orange-500/15 dark:text-orange-300"
                : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
            }`}
          >
            <Icon size={16} aria-hidden="true" />
            <span>{t(item.label)}</span>
          </Link>
        );
      })}
    </nav>
  );
}
