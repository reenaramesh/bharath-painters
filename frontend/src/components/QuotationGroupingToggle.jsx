import { Layers, MapPin } from "lucide-react";

export default function QuotationGroupingToggle({ mode = "trade", onChange, compact = false }) {
  const active = String(mode || "trade").toLowerCase() === "area" ? "area" : "trade";
  return (
    <div
      className={`inline-flex items-center rounded-xl border border-slate-200 bg-slate-50 p-1 ${compact ? "text-xs" : "text-xs sm:text-sm"}`}
      role="group"
      aria-label="Group quotation items"
    >
      <button
        type="button"
        onClick={() => onChange?.("trade")}
        aria-pressed={active === "trade"}
        className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 font-semibold transition bp-ui-action ${
          active === "trade"
            ? "bg-[var(--bp-color-brand,#5740ec)] text-white shadow-sm"
            : "text-slate-600 hover:text-slate-900"
        }`}
      >
        <Layers className="h-3.5 w-3.5" aria-hidden="true" />
        By Trade
      </button>
      <button
        type="button"
        onClick={() => onChange?.("area")}
        aria-pressed={active === "area"}
        className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 font-semibold transition bp-ui-action ${
          active === "area"
            ? "bg-[var(--bp-color-brand,#5740ec)] text-white shadow-sm"
            : "text-slate-600 hover:text-slate-900"
        }`}
      >
        <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
        By Room / Area
      </button>
    </div>
  );
}
