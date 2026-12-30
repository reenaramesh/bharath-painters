import { useCallback, useEffect, useMemo, useState } from "react";
import { Copy, ExternalLink, FileText, Palette, Search, X } from "lucide-react";
import { loadClientAssetManifest } from "../../utils/clientHubApi.js";
import { formatFileSize } from "../../utils/clientHubHelpers.js";
import { Button, EmptyState, ErrorState, LoadingState, SectionCard } from "../ui";

const PAGE_STEP = 48;

export function AssetLibraryPanel({ workspaceSlug, onCopy }) {
  const [manifest, setManifest] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [category, setCategory] = useState("all");
  const [search, setSearch] = useState("");
  const [visibleCount, setVisibleCount] = useState(PAGE_STEP);
  const [previewAsset, setPreviewAsset] = useState(null);
  const [shadeViewer, setShadeViewer] = useState({ open: false, brand: "", shades: [], loading: false, error: "" });

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await loadClientAssetManifest(workspaceSlug);
      setManifest(data);
    } catch (err) {
      setError(err?.message || "Assets could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, [workspaceSlug]);

  useEffect(() => {
    load();
  }, [load]);

  const filtered = useMemo(() => {
    const items = manifest?.assets || [];
    const q = search.trim().toLowerCase();
    return items.filter((item) => {
      if (category !== "all" && item.category !== category) return false;
      if (!q) return true;
      return (
        item.title.toLowerCase().includes(q) ||
        item.filename.toLowerCase().includes(q) ||
        item.categoryLabel.toLowerCase().includes(q) ||
        (item.group || "").toLowerCase().includes(q)
      );
    });
  }, [manifest, category, search]);

  const visibleItems = filtered.slice(0, visibleCount);

  const openShadeCatalog = async (meta) => {
    setShadeViewer({ open: true, brand: meta.brand, shades: [], loading: true, error: "" });
    try {
      const resp = await fetch(meta.url);
      if (!resp.ok) throw new Error("Shade catalog failed to load.");
      const data = await resp.json();
      const rows = Array.isArray(data) ? data : data?.shades || [];
      setShadeViewer({ open: true, brand: meta.brand, shades: rows.slice(0, 120), total: rows.length, loading: false, error: "" });
    } catch (err) {
      setShadeViewer({ open: true, brand: meta.brand, shades: [], loading: false, error: err?.message || "Unable to load shades." });
    }
  };

  if (loading) return <LoadingState label="Loading media assets..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!manifest?.assets?.length) {
    return (
      <SectionCard title="Asset Library">
        <EmptyState title="No assets synced" description="Static assets for this website are not bundled yet." />
      </SectionCard>
    );
  }

  return (
    <div className="space-y-4">
      <SectionCard
        title={`Brand & Media Assets (${filtered.length})`}
        action={
          <span className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 text-xs font-semibold tabular-nums text-slate-700">
            {manifest.totalAssets} total files
          </span>
        }
      >
        <div className="space-y-3">
          {/* Search + Category Pills */}
          <div className="flex flex-wrap items-center gap-2">
            <label className="relative min-w-[220px] flex-1">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" aria-hidden="true" />
              <input
                type="search"
                aria-label="Search assets"
                placeholder="Search logos, project photos, textures, products..."
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setVisibleCount(PAGE_STEP);
                }}
                className="min-h-[36px] w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 text-sm text-slate-900 outline-none focus:border-[#0F2942]"
              />
            </label>
          </div>

          <div className="flex gap-1.5 overflow-x-auto pb-1" role="tablist" aria-label="Asset categories">
            <button
              type="button"
              role="tab"
              aria-selected={category === "all"}
              onClick={() => { setCategory("all"); setVisibleCount(PAGE_STEP); }}
              className={`inline-flex min-h-[32px] shrink-0 items-center rounded-lg border px-2.5 text-xs font-semibold transition-colors ${
                category === "all"
                  ? "border-[#0F2942] bg-[#0F2942] text-white"
                  : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              All ({manifest.totalAssets})
            </button>
            {(manifest.categories || []).map((cat) => (
              <button
                key={cat.id}
                type="button"
                role="tab"
                aria-selected={category === cat.id}
                onClick={() => { setCategory(cat.id); setVisibleCount(PAGE_STEP); }}
                className={`inline-flex min-h-[32px] shrink-0 items-center rounded-lg border px-2.5 text-xs font-semibold transition-colors ${
                  category === cat.id
                    ? "border-[#0F2942] bg-[#0F2942] text-white"
                    : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                {cat.label} ({cat.count})
              </button>
            ))}
          </div>

          {/* Paint Shade Catalog Quick Row */}
          {(category === "all" || category === "shades") && manifest.shades?.length > 0 && (
            <div className="flex flex-wrap items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-700">
                <Palette className="h-3.5 w-3.5 text-[#0F766E]" aria-hidden="true" />
                Shade catalogs:
              </span>
              {manifest.shades.map((s) => (
                <button
                  key={s.url}
                  type="button"
                  onClick={() => openShadeCatalog(s)}
                  className="inline-flex min-h-[28px] items-center rounded-md border border-slate-200 bg-white px-2.5 text-xs font-medium text-slate-800 hover:border-[#0F2942]"
                >
                  {s.brand} ({s.count})
                </button>
              ))}
            </div>
          )}

          {/* Asset Grid */}
          {!visibleItems.length ? (
            <EmptyState title="No matching assets" description="Try a different search or category." />
          ) : (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
              {visibleItems.map((asset) => (
                <article
                  key={asset.id}
                  className="group flex flex-col overflow-hidden rounded-lg border border-slate-200 bg-white"
                >
                  {asset.type === "image" ? (
                    <button
                      type="button"
                      onClick={() => setPreviewAsset(asset)}
                      className="relative aspect-[4/3] w-full overflow-hidden bg-slate-100 focus:outline-none focus:ring-2 focus:ring-[#0F2942]"
                      aria-label={`Preview ${asset.title}`}
                    >
                      <img
                        src={asset.url}
                        alt={asset.title}
                        loading="lazy"
                        className="h-full w-full object-cover transition-transform duration-150 group-hover:scale-[1.03]"
                      />
                    </button>
                  ) : (
                    <a
                      href={asset.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex aspect-[4/3] w-full flex-col items-center justify-center gap-1 bg-slate-50 text-slate-600 hover:bg-slate-100"
                    >
                      {asset.type === "pdf" ? (
                        <FileText className="h-6 w-6 text-[#0F2942]" aria-hidden="true" />
                      ) : (
                        <Palette className="h-6 w-6 text-[#0F766E]" aria-hidden="true" />
                      )}
                      <span className="text-[11px] font-semibold uppercase">{asset.ext}</span>
                    </a>
                  )}
                  <div className="flex flex-1 flex-col justify-between gap-1.5 p-2">
                    <div className="min-w-0">
                      <p className="truncate text-xs font-semibold text-slate-900" title={asset.title}>
                        {asset.title}
                      </p>
                      <p className="truncate text-[11px] text-slate-500">
                        {asset.categoryLabel} · {formatFileSize(asset.sizeBytes)}
                      </p>
                    </div>
                    <div className="flex items-center gap-1 pt-0.5">
                      <button
                        type="button"
                        onClick={() => onCopy(asset.url, "Asset path")}
                        className="inline-flex min-h-[28px] flex-1 items-center justify-center gap-1 rounded-md border border-slate-200 px-1.5 text-[11px] font-medium text-slate-700 hover:bg-slate-50"
                      >
                        <Copy className="h-3 w-3" aria-hidden="true" />
                        Path
                      </button>
                      <a
                        href={asset.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        aria-label={`Open ${asset.title}`}
                        className="inline-flex min-h-[28px] w-7 items-center justify-center rounded-md border border-slate-200 text-slate-600 hover:bg-slate-50"
                      >
                        <ExternalLink className="h-3 w-3" aria-hidden="true" />
                      </a>
                    </div>
                  </div>
                </article>
              ))}
            </div>
          )}

          {filtered.length > visibleCount && (
            <div className="flex justify-center pt-2">
              <Button
                type="button"
                variant="secondary"
                onClick={() => setVisibleCount((c) => c + PAGE_STEP)}
              >
                Show more ({filtered.length - visibleCount} remaining)
              </Button>
            </div>
          )}
        </div>
      </SectionCard>

      {/* Lightbox Preview */}
      {previewAsset && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={previewAsset.title}
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4"
          onClick={() => setPreviewAsset(null)}
        >
          <div
            className="w-full max-w-3xl overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
              <div className="min-w-0">
                <h3 className="truncate text-sm font-bold text-slate-900">{previewAsset.title}</h3>
                <p className="truncate text-xs text-slate-500">
                  {previewAsset.categoryLabel} · {previewAsset.filename} · {formatFileSize(previewAsset.sizeBytes)}
                </p>
              </div>
              <button
                type="button"
                aria-label="Close preview"
                onClick={() => setPreviewAsset(null)}
                className="grid h-8 w-8 place-items-center rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
            <div className="flex max-h-[65vh] items-center justify-center bg-slate-100 p-4">
              <img src={previewAsset.url} alt={previewAsset.title} className="max-h-[60vh] max-w-full rounded-lg object-contain" />
            </div>
            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 px-4 py-2.5 text-xs">
              <code className="truncate rounded bg-slate-100 px-2 py-1 font-mono text-slate-800">{previewAsset.url}</code>
              <div className="flex gap-2">
                <Button type="button" variant="secondary" onClick={() => onCopy(previewAsset.url, "Asset URL")}>
                  <Copy className="h-3.5 w-3.5" aria-hidden="true" /> Copy path
                </Button>
                <a
                  href={previewAsset.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex min-h-[34px] items-center gap-1 rounded-lg bg-[#0F2942] px-3 font-semibold text-white"
                >
                  Open <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                </a>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Shade Catalog Drawer */}
      {shadeViewer.open && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={`${shadeViewer.brand} shades`}
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4"
          onClick={() => setShadeViewer((s) => ({ ...s, open: false }))}
        >
          <div
            className="flex max-h-[85vh] w-full max-w-4xl flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
              <div>
                <h3 className="text-sm font-bold text-slate-900">{shadeViewer.brand} Shade Catalog</h3>
                {!shadeViewer.loading && shadeViewer.total > 0 && (
                  <p className="text-xs text-slate-500">
                    Showing first {shadeViewer.shades.length} of {shadeViewer.total} shades
                  </p>
                )}
              </div>
              <button
                type="button"
                aria-label="Close shade catalog"
                onClick={() => setShadeViewer((s) => ({ ...s, open: false }))}
                className="grid h-8 w-8 place-items-center rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
            <div className="overflow-y-auto p-4">
              {shadeViewer.loading && <LoadingState label="Loading shades..." />}
              {shadeViewer.error && <p className="text-sm text-red-700">{shadeViewer.error}</p>}
              {!shadeViewer.loading && !shadeViewer.error && (
                <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4 md:grid-cols-6">
                  {shadeViewer.shades.map((sh, idx) => {
                    const hex = sh.hex || sh.color || sh.rgb || "#E2E8F0";
                    const name = sh.name || sh.shadeName || sh.title || `Shade ${idx + 1}`;
                    const code = sh.code || sh.shadeCode || sh.id || "";
                    return (
                      <button
                        key={`${code}-${idx}`}
                        type="button"
                        onClick={() => onCopy(`${name}${code ? ` (${code})` : ""} ${hex}`, "Shade")}
                        className="overflow-hidden rounded-lg border border-slate-200 bg-white text-left hover:border-[#0F2942]"
                      >
                        <div className="h-12 w-full border-b border-slate-100" style={{ backgroundColor: hex }} />
                        <div className="p-1.5">
                          <p className="truncate text-[11px] font-semibold text-slate-900">{name}</p>
                          <p className="truncate font-mono text-[10px] text-slate-500">{code || hex}</p>
                        </div>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
