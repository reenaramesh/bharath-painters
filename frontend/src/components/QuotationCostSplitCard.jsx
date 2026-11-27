import { costSplitBreakdown } from "../utils/quotationPricing.js";

const money = (value) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number(value || 0));

function normalizeSplit(raw) {
  if (!raw) return null;
  return {
    ownerTotal: raw.ownerTotal ?? raw.owner_total ?? 0,
    tenantTotal: raw.tenantTotal ?? raw.tenant_total ?? 0,
    coreTotal: raw.coreTotal ?? raw.core_total ?? 0,
    optionalSelectedTotal: raw.optionalSelectedTotal ?? raw.optional_selected_total ?? 0,
    optionalAvailableTotal: raw.optionalAvailableTotal ?? raw.optional_available_total ?? 0,
    inspectionCreditApplied: raw.inspectionCreditApplied ?? raw.inspection_credit_applied ?? 0,
    hasCostSplit: Boolean(raw.hasCostSplit ?? raw.has_cost_split),
    hasOptionalItems: Boolean(raw.hasOptionalItems ?? raw.has_optional_items),
  };
}

export default function QuotationCostSplitCard({ items = [], quotation = {}, splitOverride = null }) {
  const split = normalizeSplit(splitOverride) || costSplitBreakdown(items, quotation);
  if (!split.hasCostSplit && !split.hasOptionalItems && !(Number(split.inspectionCreditApplied) > 0)) {
    return null;
  }

  return (
    <div className="mt-4 rounded-2xl border border-slate-200 bg-slate-50/80 p-4 text-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-bold uppercase tracking-wide text-slate-600">
          Property Management Breakdown
        </span>
      </div>
      <div className="mt-3 grid gap-2 sm:grid-cols-2">
        {split.hasOptionalItems && (
          <>
            <div className="flex items-center justify-between rounded-xl border border-slate-100 bg-white px-3 py-2">
              <span className="text-slate-600">Must-Do Core Scope</span>
              <strong className="tabular-nums">{money(split.coreTotal)}</strong>
            </div>
            <div className="flex items-center justify-between rounded-xl border border-slate-100 bg-white px-3 py-2">
              <span className="text-slate-600">Optional Add-ons Selected</span>
              <strong className="tabular-nums text-indigo-700">
                {money(split.optionalSelectedTotal)} / {money(split.optionalAvailableTotal)}
              </strong>
            </div>
          </>
        )}
        {Number(split.inspectionCreditApplied) > 0 && (
          <div className="flex items-center justify-between rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 sm:col-span-2">
            <span className="font-medium text-emerald-900">Inspection Visit Fee Credited</span>
            <strong className="tabular-nums text-emerald-800">- {money(split.inspectionCreditApplied)}</strong>
          </div>
        )}
        {split.hasCostSplit && (
          <>
            <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-white px-3 py-2">
              <span className="font-semibold text-slate-700">Owner Payable Share</span>
              <strong className="tabular-nums text-slate-950">{money(split.ownerTotal)}</strong>
            </div>
            <div className="flex items-center justify-between rounded-xl border border-amber-200 bg-amber-50 px-3 py-2">
              <span className="font-semibold text-amber-900">Tenant Deduction Share</span>
              <strong className="tabular-nums text-amber-900">{money(split.tenantTotal)}</strong>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
