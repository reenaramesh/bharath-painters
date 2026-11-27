import { Check } from "lucide-react";

const DEFAULT_STEPS = [
  { key: "connected", label: "Connected" },
  { key: "site_visit", label: "Site Visit" },
  { key: "measured", label: "Measured" },
  { key: "quoted", label: "Quoted" },
  { key: "work_live", label: "Work Live" },
  { key: "signoff", label: "Sign-Off" },
  { key: "paid", label: "Paid" },
];

export function resolveProjectJourneyStage({
  connected = true,
  hasSiteVisit = false,
  hasMeasurement = false,
  quotationStatus = "",
  scheduleStatus = "",
  completionStatus = "",
  hasPaidInvoice = false,
} = {}) {
  const quote = String(quotationStatus || "").toUpperCase();
  const sched = String(scheduleStatus || "").toUpperCase();
  const done = String(completionStatus || "").toUpperCase();

  if (hasPaidInvoice || (done === "CUSTOMER_APPROVED" && ["COMPLETED", "CLOSED"].includes(sched))) {
    return "paid";
  }
  if (sched === "COMPLETED" || done === "AWAITING_CUSTOMER" || done === "CUSTOMER_APPROVED" || quote === "COMPLETED") {
    return "signoff";
  }
  if (["CONFIRMED", "IN_PROGRESS", "SCHEDULED", "PENDING_RESCHEDULE"].includes(sched) || ["SCHEDULED", "IN_PROGRESS", "CONVERTED"].includes(quote)) {
    return "work_live";
  }
  if (["DRAFT", "SENT", "VIEWED", "ACCEPTED", "REVISION_REQUESTED", "APPROVED"].includes(quote)) {
    return "quoted";
  }
  if (hasMeasurement) {
    return "measured";
  }
  if (hasSiteVisit) {
    return "site_visit";
  }
  return connected ? "site_visit" : "connected";
}

export default function ProjectJourneyStepper({
  stage = "connected",
  title = "Project progress",
  className = "",
}) {
  const activeIndex = Math.max(
    0,
    DEFAULT_STEPS.findIndex((step) => step.key === stage),
  );

  return (
    <section
      aria-label={title}
      className={`rounded-2xl border border-slate-200 bg-white px-4 py-3.5 shadow-sm dark:border-slate-700/70 dark:bg-slate-900 ${className}`}
    >
      <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
          {title}
        </p>
        <span className="rounded-full bg-orange-50 px-2.5 py-0.5 text-xs font-bold text-orange-700 dark:bg-orange-500/15 dark:text-orange-300">
          Step {activeIndex + 1} of {DEFAULT_STEPS.length}: {DEFAULT_STEPS[activeIndex]?.label}
        </span>
      </div>
      <ol className="flex items-center gap-2 overflow-x-auto pb-1">
        {DEFAULT_STEPS.map((step, index) => {
          const completed = index < activeIndex;
          const current = index === activeIndex;
          return (
            <li
              key={step.key}
              aria-current={current ? "step" : undefined}
              className={`flex min-h-[40px] shrink-0 items-center gap-2 rounded-xl border px-3 py-1.5 text-xs font-semibold transition-colors ${
                completed
                  ? "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-700/60 dark:bg-emerald-950/50 dark:text-emerald-300"
                  : current
                    ? "border-orange-500 bg-orange-50 text-orange-800 dark:border-orange-400 dark:bg-orange-500/15 dark:text-orange-200"
                    : "border-slate-200 bg-slate-50 text-slate-500 dark:border-slate-700 dark:bg-slate-800/70 dark:text-slate-400"
              }`}
            >
              <span
                aria-hidden="true"
                className={`grid h-5 w-5 shrink-0 place-items-center rounded-full text-[11px] font-bold ${
                  completed
                    ? "bg-emerald-600 text-white"
                    : current
                      ? "bg-orange-600 text-white"
                      : "bg-slate-200 text-slate-600 dark:bg-slate-700 dark:text-slate-300"
                }`}
              >
                {completed ? <Check className="h-3 w-3" /> : index + 1}
              </span>
              <span className="whitespace-nowrap">{step.label}</span>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
