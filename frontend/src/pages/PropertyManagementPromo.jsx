import { useEffect } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Building2,
  Camera,
  CheckCircle2,
  ClipboardCheck,
  Download,
  ExternalLink,
  FileText,
  Layers,
  ShieldCheck,
  Split,
  Wrench,
} from "lucide-react";

const FEATURES = [
  {
    icon: ClipboardCheck,
    title: "Structured Site Inspections",
    description:
      "Walk room by room with ready-to-use checklists covering Painting, Deep Cleaning, Plumbing, Electrical, Carpentry, Waterproofing, and Basic Repairs.",
  },
  {
    icon: Camera,
    title: "Photo Evidence on Every Item",
    description:
      "Attach clear site photos and inspector notes straight to each logged issue so owners, tenants, and contractors review the same visual record.",
  },
  {
    icon: Split,
    title: "Owner, Tenant & 50/50 Cost Splits",
    description:
      "Assign responsibility on every finding—Routine, Urgent, or Safety Risk—and see accurate estimated totals separated clearly by who pays.",
  },
  {
    icon: Download,
    title: "Handover Reports & Data Exports",
    description:
      "Print clean A4 inspection reports with sign-off lines, download filtered CSV spreadsheets anytime, and convert logged items straight into quotations.",
  },
];

const TRADES = [
  "Interior & Exterior Painting",
  "Deep Cleaning",
  "Plumbing Repairs",
  "Electrical Fixtures",
  "Carpentry & Hardware",
  "Waterproofing & Civil",
  "General Handyman Fixes",
];

const WORKFLOW_STEPS = [
  {
    num: "1",
    title: "Schedule & Capture",
    detail: "Book a property visit and log issues room by room with priority tags and photos from any phone.",
  },
  {
    num: "2",
    title: "Assign & Measure",
    detail: "Mark Owner, Tenant, or 50/50 Split responsibility and record paintable room sizes when needed.",
  },
  {
    num: "3",
    title: "Quote & Track",
    detail: "Convert inspection findings into an itemized quotation with photos attached—no re-typing.",
  },
  {
    num: "4",
    title: "Report & Hand Over",
    detail: "Share a printable A4 inspection summary or export your property data to CSV in one click.",
  },
];

const FAQS = [
  {
    q: "Who is this dashboard built for?",
    a: "Property managers, landlords, gated-community coordinators, painting and maintenance teams, and homeowners who need structured site inspections and clear repair records.",
  },
  {
    q: "Does it work on mobile phones during site visits?",
    a: "Yes. Field inspectors can select rooms, tag trades, set priority levels, capture defect photos, and review findings comfortably from a phone screen.",
  },
  {
    q: "Can we separate owner and tenant maintenance costs?",
    a: "Yes. Every inspection finding supports Owner, Tenant, or 50/50 Split tagging, and the dashboard totals each share automatically.",
  },
  {
    q: "How do we share results with property owners?",
    a: "Open any visit's printable inspection report to save a formatted A4 PDF with embedded photos and sign-off lines, or export filtered findings to CSV.",
  },
  {
    q: "Can one team manage multiple properties?",
    a: "Yes. Each property stores its own visit timeline, room measurements, inspection photos, linked quotations, and cost breakdown inside your private workspace.",
  },
];

export default function PropertyManagementPromo() {
  useEffect(() => {
    const prevTitle = document.title;
    document.title = "Property Inspection & Data Dashboard | Bharath Apps";
    let meta = document.querySelector('meta[name="description"]');
    const createdMeta = !meta;
    if (!meta) {
      meta = document.createElement("meta");
      meta.setAttribute("name", "description");
      document.head.appendChild(meta);
    }
    const prevDesc = meta.getAttribute("content") || "";
    meta.setAttribute(
      "content",
      "Run multi-trade property inspections, capture photo evidence, split Owner and Tenant repair costs, build quotes, and export A4 PDF or CSV reports with Bharath Apps.",
    );
    return () => {
      document.title = prevTitle;
      if (createdMeta) meta.remove();
      else meta.setAttribute("content", prevDesc);
    };
  }, []);

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#0F172A]">
      {/* Header */}
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <Link to="/property-management-platform" className="flex items-center gap-2.5 text-slate-950">
            <span className="grid h-9 w-9 place-items-center rounded-xl bg-[#0F172A] text-white">
              <Building2 className="h-5 w-5 text-[#EA580C]" aria-hidden="true" />
            </span>
            <span className="leading-tight">
              <span className="block text-sm font-extrabold tracking-tight">Bharath Apps</span>
              <span className="block text-[11px] font-medium text-slate-500">Property Inspection Hub</span>
            </span>
          </Link>
          <div className="flex items-center gap-2">
            <Link
              to="/login"
              className="inline-flex min-h-[44px] items-center rounded-xl border border-slate-200 bg-white px-3.5 text-sm font-semibold text-slate-800 hover:bg-slate-50"
            >
              Sign In
            </Link>
            <Link
              to="/register?source=property_management"
              className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-[#EA580C] px-4 text-sm font-bold text-white hover:bg-[#C2410C]"
            >
              <span>Get Started</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-16 px-4 py-12 sm:px-6 sm:py-16">
        {/* Hero */}
        <section className="grid items-center gap-10 lg:grid-cols-12">
          <div className="space-y-6 lg:col-span-7">
            <span className="inline-flex items-center gap-2 rounded-full border border-orange-200 bg-orange-50 px-3.5 py-1 text-xs font-bold text-[#C2410C]">
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Multi-Trade Inspection &amp; Data Handling Platform</span>
            </span>
            <h1 className="text-3xl font-extrabold tracking-tight text-[#0F172A] sm:text-5xl sm:leading-[1.1]">
              One calm dashboard for every property inspection, photo, and cost split.
            </h1>
            <p className="max-w-2xl text-base leading-relaxed text-slate-600 sm:text-lg">
              Capture room-by-room maintenance findings on site, attach visual evidence, separate
              Owner and Tenant charges automatically, generate itemized quotes, and hand over
              print-ready A4 reports or CSV data sheets.
            </p>
            <div className="flex flex-wrap items-center gap-3">
              <Link
                to="/register?source=property_management"
                className="inline-flex min-h-[48px] items-center gap-2 rounded-xl bg-[#EA580C] px-6 text-sm font-bold text-white shadow-sm hover:bg-[#C2410C]"
              >
                <span>Start Free Workspace</span>
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link
                to="/login"
                className="inline-flex min-h-[48px] items-center gap-2 rounded-xl border border-slate-300 bg-white px-6 text-sm font-bold text-slate-900 hover:bg-slate-50"
              >
                Sign In to Dashboard
              </Link>
            </div>
          </div>

          {/* Structured Capability Preview */}
          <div className="lg:col-span-5">
            <div className="rounded-3xl border border-slate-200 bg-[#0F172A] p-6 text-white shadow-xl space-y-5">
              <div className="flex items-center justify-between border-b border-white/10 pb-4">
                <div>
                  <p className="text-[11px] font-bold uppercase tracking-[0.14em] text-orange-400">
                    Dashboard Overview
                  </p>
                  <p className="mt-0.5 text-lg font-extrabold">Property Data Snapshot</p>
                </div>
                <Layers className="h-6 w-6 text-orange-400" aria-hidden="true" />
              </div>

              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-2xl bg-white/5 p-3.5 ring-1 ring-white/10">
                  <ClipboardCheck className="h-4 w-4 text-orange-400" aria-hidden="true" />
                  <p className="mt-2 font-bold text-white">Room Checklists</p>
                  <p className="mt-0.5 text-slate-300">Routine, Urgent &amp; Safety tags</p>
                </div>
                <div className="rounded-2xl bg-white/5 p-3.5 ring-1 ring-white/10">
                  <Camera className="h-4 w-4 text-sky-400" aria-hidden="true" />
                  <p className="mt-2 font-bold text-white">Photo Records</p>
                  <p className="mt-0.5 text-slate-300">Linked per issue &amp; quote line</p>
                </div>
                <div className="rounded-2xl bg-white/5 p-3.5 ring-1 ring-white/10">
                  <Split className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                  <p className="mt-2 font-bold text-white">Cost Attribution</p>
                  <p className="mt-0.5 text-slate-300">Owner · Tenant · 50/50 Split</p>
                </div>
                <div className="rounded-2xl bg-white/5 p-3.5 ring-1 ring-white/10">
                  <FileText className="h-4 w-4 text-amber-400" aria-hidden="true" />
                  <p className="mt-2 font-bold text-white">PDF &amp; CSV Export</p>
                  <p className="mt-0.5 text-slate-300">A4 sign-off &amp; filtered sheets</p>
                </div>
              </div>

              <div className="flex items-center gap-2 rounded-2xl bg-white/5 px-4 py-3 text-xs text-slate-200 ring-1 ring-white/10">
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" aria-hidden="true" />
                <span>Every finding stays searchable, linked to its property history, and ready for quotation.</span>
              </div>
            </div>
          </div>
        </section>

        {/* Core Capabilities */}
        <section className="space-y-6">
          <div className="max-w-2xl space-y-2">
            <h2 className="text-2xl font-extrabold tracking-tight text-[#0F172A] sm:text-3xl">
              Built for clean inspections and organized property data
            </h2>
            <p className="text-sm text-slate-600 sm:text-base">
              Replace scattered chat photos and handwritten notes with one reliable record per property.
            </p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            {FEATURES.map(({ icon: Icon, title, description }) => (
              <article key={title} className="rounded-2xl border border-slate-200 bg-white p-6 space-y-3">
                <span className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-orange-50 text-[#EA580C]">
                  <Icon className="h-5 w-5" aria-hidden="true" />
                </span>
                <h3 className="text-lg font-bold text-[#0F172A]">{title}</h3>
                <p className="text-sm leading-relaxed text-slate-600">{description}</p>
              </article>
            ))}
          </div>
        </section>

        {/* Workflow Steps */}
        <section className="rounded-3xl border border-slate-200 bg-white p-6 sm:p-10 space-y-8">
          <div className="max-w-2xl space-y-2">
            <h2 className="text-2xl font-extrabold tracking-tight text-[#0F172A]">
              From site walk to signed handover in four clear steps
            </h2>
          </div>
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {WORKFLOW_STEPS.map((step) => (
              <div key={step.num} className="space-y-2">
                <span className="inline-flex h-9 w-9 items-center justify-center rounded-full bg-[#0F172A] text-sm font-extrabold text-white">
                  {step.num}
                </span>
                <h3 className="text-base font-bold text-[#0F172A]">{step.title}</h3>
                <p className="text-sm leading-relaxed text-slate-600">{step.detail}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Supported Trades */}
        <section className="space-y-4">
          <div className="flex items-center gap-2">
            <Wrench className="h-5 w-5 text-[#EA580C]" aria-hidden="true" />
            <h2 className="text-xl font-extrabold text-[#0F172A]">Multi-trade coverage out of the box</h2>
          </div>
          <div className="flex flex-wrap gap-2.5">
            {TRADES.map((trade) => (
              <span
                key={trade}
                className="rounded-full border border-slate-200 bg-white px-4 py-2 text-sm font-semibold text-slate-800"
              >
                {trade}
              </span>
            ))}
          </div>
        </section>

        {/* HomeRefix Partner Spotlight */}
        <section className="rounded-3xl border border-orange-200 bg-gradient-to-br from-[#0F172A] via-slate-900 to-[#1E293B] p-6 text-white sm:p-10">
          <div className="grid items-center gap-6 lg:grid-cols-12">
            <div className="space-y-3 lg:col-span-8">
              <span className="inline-flex rounded-full bg-orange-500/20 px-3 py-1 text-xs font-bold text-orange-300 ring-1 ring-orange-400/30">
                Featured Service Partner
              </span>
              <h2 className="text-2xl font-extrabold tracking-tight sm:text-3xl">
                HomeRefix — Home Painting, Repairs &amp; Rental Readiness
              </h2>
              <p className="max-w-2xl text-sm leading-relaxed text-slate-300 sm:text-base">
                Need a trusted team in Bangalore to handle painting, waterproofing, deep cleaning,
                or move-out apartment turnarounds? HomeRefix runs its enquiries, inspections, and
                project handovers directly on the Bharath Apps platform.
              </p>
            </div>
            <div className="flex flex-wrap gap-3 lg:col-span-4 lg:justify-end">
              <a
                href="https://homerefix.in/?utm_source=bharathapps&utm_medium=referral&utm_campaign=property_management"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex min-h-[48px] items-center gap-2 rounded-xl bg-[#EA580C] px-5 text-sm font-bold text-white hover:bg-[#C2410C]"
              >
                <span>Visit HomeRefix</span>
                <ExternalLink className="h-4 w-4" aria-hidden="true" />
              </a>
              <Link
                to="/register?source=homerefix_partner"
                className="inline-flex min-h-[48px] items-center gap-2 rounded-xl border border-white/25 bg-white/10 px-5 text-sm font-bold text-white hover:bg-white/20"
              >
                <span>Manage Your Properties</span>
              </Link>
            </div>
          </div>
        </section>

        {/* FAQs */}
        <section className="space-y-5">
          <h2 className="text-2xl font-extrabold tracking-tight text-[#0F172A]">Frequently asked questions</h2>
          <div className="grid gap-3 md:grid-cols-2">
            {FAQS.map((item) => (
              <article key={item.q} className="rounded-2xl border border-slate-200 bg-white p-5 space-y-1.5">
                <h3 className="text-sm font-bold text-[#0F172A]">{item.q}</h3>
                <p className="text-sm leading-relaxed text-slate-600">{item.a}</p>
              </article>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-6 text-sm text-slate-600 sm:px-6">
          <p className="font-semibold text-slate-800">Bharath Apps · Property Inspection &amp; Data Platform</p>
          <div className="flex flex-wrap items-center gap-4">
            <Link to="/contractor-profile" className="hover:text-[#EA580C]">
              Contractor Profiles
            </Link>
            <Link to="/login" className="hover:text-[#EA580C]">
              Sign In
            </Link>
            <Link to="/register?source=property_management" className="font-bold text-[#EA580C] hover:underline">
              Create Account
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
