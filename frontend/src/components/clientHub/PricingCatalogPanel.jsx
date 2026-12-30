import { useMemo, useState } from "react";
import { RefreshCw } from "lucide-react";
import { formatHubINR, resolveClientMediaUrl } from "../../utils/clientHubHelpers.js";
import { Button, EmptyState, SectionCard } from "../ui";

export function PricingCatalogPanel({
  pricingText,
  pricingRev,
  pricingConflict,
  pricingBusy,
  onPricingTextChange,
  onSave,
  onReload,
}) {
  const [mode, setMode] = useState("visual");
  const [surfaceFilter, setSurfaceFilter] = useState("all");

  const parsed = useMemo(() => {
    try {
      const obj = JSON.parse(pricingText || "{}");
      return obj && typeof obj === "object" && !Array.isArray(obj) ? obj : null;
    } catch {
      return null;
    }
  }, [pricingText]);

  const products = useMemo(() => {
    const rows = Array.isArray(parsed?.products) ? parsed.products : [];
    return surfaceFilter === "all" ? rows : rows.filter((p) => p.surface === surfaceFilter);
  }, [parsed, surfaceFilter]);

  const surfaces = useMemo(() => {
    const rows = Array.isArray(parsed?.products) ? parsed.products : [];
    return [...new Set(rows.map((p) => p.surface).filter(Boolean))];
  }, [parsed]);

  return (
    <SectionCard
      title="Rate Card & Pricing Catalog"
      action={
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 text-xs font-semibold tabular-nums text-slate-800">
            v{pricingRev}
          </span>
          <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5" role="tablist" aria-label="Pricing view">
            <button
              type="button"
              role="tab"
              aria-selected={mode === "visual"}
              onClick={() => setMode("visual")}
              className={`min-h-[28px] rounded-md px-2.5 text-xs font-semibold ${
                mode === "visual" ? "bg-[#0F2942] text-white" : "text-slate-700"
              }`}
            >
              Overview
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === "json"}
              onClick={() => setMode("json")}
              className={`min-h-[28px] rounded-md px-2.5 text-xs font-semibold ${
                mode === "json" ? "bg-[#0F2942] text-white" : "text-slate-700"
              }`}
            >
              Edit JSON
            </button>
          </div>
          <Button type="button" variant="secondary" onClick={onReload}>
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            Reload
          </Button>
        </div>
      }
    >
      {pricingConflict && (
        <div role="alert" className="mb-3 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900">
          <span>Another user saved a newer revision. Reload before saving.</span>
          <Button type="button" variant="secondary" onClick={onReload}>
            Reload latest
          </Button>
        </div>
      )}

      {mode === "json" ? (
        <form onSubmit={onSave} className="space-y-3">
          <textarea
            aria-label="Pricing catalog JSON"
            value={pricingText}
            onChange={(e) => onPricingTextChange(e.target.value)}
            rows={18}
            spellCheck={false}
            className="w-full rounded-lg border border-slate-300 bg-slate-950 p-3.5 font-mono text-xs text-slate-100 outline-none focus:border-[#0F2942]"
          />
          <div className="flex justify-end">
            <Button type="submit" loading={pricingBusy} disabled={pricingBusy}>
              Save Catalog (v{pricingRev})
            </Button>
          </div>
        </form>
      ) : !parsed || (!parsed.packages?.length && !parsed.products?.length) ? (
        <EmptyState title="No pricing catalog yet" description="Switch to Edit JSON to configure packages and product rates." />
      ) : (
        <div className="space-y-5">
          {/* Settings & Active Offer */}
          <div className="grid gap-3 md:grid-cols-2">
            {parsed.settings && (
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                <p className="font-bold text-[#0F2942]">Calculator Settings</p>
                <dl className="mt-2 grid grid-cols-2 gap-y-1.5 gap-x-3">
                  <dt className="text-slate-500">Base rate</dt>
                  <dd className="font-semibold tabular-nums text-slate-900">₹{parsed.settings.baseRatePerSqft}/sq.ft</dd>
                  <dt className="text-slate-500">Walls multiplier</dt>
                  <dd className="font-semibold tabular-nums text-slate-900">{parsed.settings.wallsMultiplier}×</dd>
                  <dt className="text-slate-500">Ceiling multiplier</dt>
                  <dd className="font-semibold tabular-nums text-slate-900">{parsed.settings.ceilingMultiplier}×</dd>
                  <dt className="text-slate-500">Min order</dt>
                  <dd className="font-semibold tabular-nums text-slate-900">{formatHubINR(parsed.settings.minOrderAmount || 0)}</dd>
                  <dt className="text-slate-500">Site visit fee</dt>
                  <dd className="font-semibold tabular-nums text-slate-900">{formatHubINR(parsed.settings.visitFeeAmount || 0)}</dd>
                </dl>
              </div>
            )}
            {parsed.activeOffer && (
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                <div className="flex items-center justify-between">
                  <p className="font-bold text-[#0F2942]">Active Offer</p>
                  <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${parsed.activeOffer.enabled ? "bg-emerald-100 text-emerald-800" : "bg-slate-200 text-slate-700"}`}>
                    {parsed.activeOffer.enabled ? "Enabled" : "Off"}
                  </span>
                </div>
                <p className="mt-1.5 font-semibold text-slate-900">{parsed.activeOffer.headline}</p>
                <p className="mt-1 text-slate-600">
                  Code: <code className="font-mono font-bold text-[#0F2942]">{parsed.activeOffer.promoCode || "—"}</code>
                  {parsed.activeOffer.flatPercent ? ` · ${parsed.activeOffer.flatPercent}% off` : ""}
                </p>
              </div>
            )}
          </div>

          {/* Packages */}
          {Array.isArray(parsed.packages) && parsed.packages.length > 0 && (
            <div className="space-y-2">
              <h3 className="text-xs font-bold uppercase tracking-wide text-slate-500">Packages ({parsed.packages.length})</h3>
              <div className="grid gap-3 md:grid-cols-2">
                {parsed.packages.map((pkg) => (
                  <article key={pkg.id} className="rounded-lg border border-slate-200 bg-white p-3 text-xs">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="font-bold text-slate-900">{pkg.name}</p>
                        <p className="text-slate-500">{pkg.paintMaterial} · {pkg.warranty}</p>
                      </div>
                      {pkg.popular && (
                        <span className="rounded-full bg-[#0F766E]/10 px-2 py-0.5 text-[10px] font-bold text-[#0F766E]">Popular</span>
                      )}
                    </div>
                    <div className="mt-2 grid grid-cols-2 gap-1.5">
                      {(pkg.rateTiers || []).map((t) => (
                        <div key={t.label} className="flex items-center justify-between rounded bg-slate-50 px-2 py-1">
                          <span className="truncate text-slate-600">{t.label}</span>
                          <strong className="ml-1 shrink-0 tabular-nums text-[#0F2942]">₹{t.rate}</strong>
                        </div>
                      ))}
                    </div>
                  </article>
                ))}
              </div>
            </div>
          )}

          {/* Products Table */}
          {Array.isArray(parsed.products) && parsed.products.length > 0 && (
            <div className="space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-xs font-bold uppercase tracking-wide text-slate-500">Products ({products.length})</h3>
                <select
                  aria-label="Filter products by surface"
                  value={surfaceFilter}
                  onChange={(e) => setSurfaceFilter(e.target.value)}
                  className="min-h-[32px] rounded-lg border border-slate-300 bg-white px-2.5 text-xs text-slate-900"
                >
                  <option value="all">All surfaces</option>
                  {surfaces.map((s) => (
                    <option key={s} value={s}>
                      {s.replaceAll("_", " ")}
                    </option>
                  ))}
                </select>
              </div>
              <div className="overflow-x-auto rounded-lg border border-slate-200">
                <table className="w-full min-w-[640px] text-left text-xs">
                  <thead className="border-b border-slate-200 bg-slate-50 uppercase text-slate-500">
                    <tr>
                      <th className="px-3 py-2">Product</th>
                      <th className="px-3 py-2">Surface</th>
                      <th className="px-3 py-2">Brand</th>
                      <th className="px-3 py-2">Rates (₹/sq.ft)</th>
                      <th className="px-3 py-2">Warranty</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 bg-white">
                    {products.map((p) => {
                      const imgUrl = resolveClientMediaUrl(p.image);
                      return (
                        <tr key={p.id}>
                          <td className="px-3 py-2">
                            <div className="flex items-center gap-2">
                              {imgUrl && (
                                <img src={imgUrl} alt="" loading="lazy" className="h-8 w-8 rounded border border-slate-200 object-cover" />
                              )}
                              <div>
                                <p className="font-semibold text-slate-900">{p.name}</p>
                                <p className="text-[11px] text-slate-500">{p.finish}</p>
                              </div>
                            </div>
                          </td>
                          <td className="px-3 py-2 capitalize text-slate-600">{String(p.surface || "").replaceAll("_", " ")}</td>
                          <td className="px-3 py-2 uppercase text-slate-600">{p.brand}</td>
                          <td className="px-3 py-2 font-semibold tabular-nums text-[#0F2942]">
                            {(p.rates || []).map((r) => `₹${r}`).join(" / ")}
                          </td>
                          <td className="px-3 py-2 text-slate-600">{p.warranty || "—"}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </SectionCard>
  );
}
