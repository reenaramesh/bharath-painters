import { useState } from "react";
import { CheckCircle2, MessageSquare, PauseCircle, Plus, Search, Trash2, XCircle } from "lucide-react";
import { formatHubINR, resolveClientMediaUrl } from "../../utils/clientHubHelpers.js";
import { Button, EmptyState, SectionCard, StatusBadge } from "../ui";

const fieldCls =
  "min-h-[38px] w-full rounded-lg border border-slate-300 bg-white px-2.5 text-sm text-slate-900 outline-none focus:border-[#0F2942]";

const HIGHLIGHT_OPTIONS = [
  "Freshly Painted",
  "Deep Cleaned",
  "24×7 Water",
  "Power Backup",
  "Lift & Security",
  "Ready to Move",
];

const EMPTY_LISTING = {
  id: null,
  listing_type: "PROPERTY_LISTING",
  external_id: "",
  slug: "",
  title: "",
  status: "pending_review",
  locality: "",
  category: "",
  mediaText: "",
  attributesText: "{}",
  internal_evidence: "",
  spid: "",
  listingMode: "rent",
  propertyKind: "apartment",
  bhk: "2BHK",
  price: "",
  deposit: "",
  maintenance: "",
  areaSqft: "",
  furnishing: "Semi-Furnished",
  availableFrom: "Immediate",
  bathrooms: "",
  floorInfo: "",
  facing: "",
  parking: "",
  preferredTenants: "",
  petsAllowed: "",
  highlights: [],
  contactName: "HomeRefix Property Desk",
  contactPhone: "+91 9742839992",
  description: "",
  apartmentName: "",
  landCategory: "Residential Plot",
  plotDimensions: "",
  khataApproval: "",
  roadWidth: "",
  boundaryStatus: "",
  cornerPlot: false,
};

function rowToForm(row) {
  const attrs = row?.attributes && typeof row.attributes === "object" ? row.attributes : {};
  return {
    id: row.id,
    listing_type: row.listing_type || "PROPERTY_LISTING",
    external_id: row.external_id || "",
    slug: row.slug || "",
    title: row.title || "",
    status: row.status || "draft",
    locality: row.locality || "",
    category: row.category || "",
    mediaText: (row.media_urls || []).join("\n"),
    attributesText: JSON.stringify(attrs, null, 2),
    internal_evidence: row.internal_evidence || "",
    spid: attrs.spid || "",
    listingMode: attrs.listingType || "rent",
    propertyKind: attrs.propertyType || "apartment",
    bhk: attrs.bhk || "",
    price: attrs.price || "",
    deposit: attrs.deposit || "",
    maintenance: attrs.maintenance || "",
    areaSqft: attrs.areaSqft || "",
    furnishing: attrs.furnishing || "Semi-Furnished",
    availableFrom: attrs.availableFrom || "",
    bathrooms: attrs.bathrooms || "",
    floorInfo: attrs.floorInfo || "",
    facing: attrs.facing || "",
    parking: attrs.parking || "",
    preferredTenants: attrs.preferredTenants || "",
    petsAllowed: attrs.petsAllowed || "",
    highlights: Array.isArray(attrs.highlights) ? attrs.highlights : [],
    contactName: attrs.contactName || "",
    contactPhone: attrs.contactPhone || "",
    description: attrs.description || attrs.questionDetails || "",
    apartmentName: attrs.apartmentName || "",
    landCategory: attrs.landCategory || "Residential Plot",
    plotDimensions: attrs.plotDimensions || "",
    khataApproval: attrs.khataApproval || "",
    roadWidth: attrs.roadWidth || "",
    boundaryStatus: attrs.boundaryStatus || "",
    cornerPlot: Boolean(attrs.cornerPlot),
  };
}

export function ListingsGalleryPanel({
  mode = "all",
  listings,
  filters,
  onFiltersChange,
  onSave,
  onDelete,
  busy,
}) {
  const [editing, setEditing] = useState(null);
  const [formError, setFormError] = useState("");

  const isPropertyMode = mode === "properties";
  const isGalleryMode = mode === "gallery";
  const rows = listings?.results || [];

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!editing) return;
    setFormError("");
    let baseAttrs = {};
    try {
      const parsed = JSON.parse(editing.attributesText || "{}");
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error();
      baseAttrs = parsed;
    } catch {
      setFormError("Attributes must be a valid JSON object.");
      return;
    }
    const isLand = editing.propertyKind === "land";
    const mergedAttrs =
      editing.listing_type === "PROPERTY_LISTING"
        ? {
            ...baseAttrs,
            ...(editing.spid.trim() ? { spid: editing.spid.trim().toUpperCase() } : {}),
            listingType: editing.listingMode,
            propertyType: editing.propertyKind,
            bhk: isLand ? editing.landCategory : editing.bhk.trim(),
            price: editing.price.trim(),
            deposit: editing.deposit.trim(),
            maintenance: editing.maintenance.trim(),
            areaSqft: editing.areaSqft.trim(),
            furnishing: isLand ? "Not Applicable" : editing.furnishing,
            availableFrom: editing.availableFrom.trim(),
            bathrooms: editing.bathrooms.trim(),
            floorInfo: editing.floorInfo.trim(),
            facing: editing.facing.trim(),
            parking: editing.parking.trim(),
            preferredTenants: editing.preferredTenants.trim(),
            petsAllowed: editing.petsAllowed.trim(),
            highlights: editing.highlights,
            contactName: editing.contactName.trim(),
            contactPhone: editing.contactPhone.trim(),
            description: editing.description.trim(),
            apartmentName: editing.apartmentName.trim(),
            ...(isLand
              ? {
                  landCategory: editing.landCategory,
                  plotDimensions: editing.plotDimensions.trim(),
                  khataApproval: editing.khataApproval.trim(),
                  roadWidth: editing.roadWidth.trim(),
                  boundaryStatus: editing.boundaryStatus.trim(),
                  cornerPlot: Boolean(editing.cornerPlot),
                }
              : {}),
          }
        : editing.listing_type === "COMMUNITY_POST"
          ? {
              ...baseAttrs,
              topic: editing.category.trim() || baseAttrs.topic || "General Home Tips",
              questionDetails: editing.description.trim() || baseAttrs.questionDetails || "",
            }
          : baseAttrs;

    const payload = {
      listing_type: editing.listing_type,
      external_id: editing.external_id.trim() || `item-${Date.now()}`,
      slug: editing.slug.trim(),
      title: editing.title.trim(),
      status: editing.status,
      locality: editing.locality.trim(),
      category: editing.category.trim() || (editing.listing_type === "PROPERTY_LISTING" ? editing.propertyKind : ""),
      media_urls: editing.mediaText.split(/\r?\n/).map((ln) => ln.trim()).filter(Boolean),
      attributes: mergedAttrs,
      internal_evidence: editing.internal_evidence,
    };
    const ok = await onSave(editing.id, payload);
    if (ok) setEditing(null);
  };

  const quickStatus = (row, nextStatus) => {
    onSave(row.id, { status: nextStatus });
  };

  const toggleHighlight = (label) => {
    setEditing((s) => ({
      ...s,
      highlights: s.highlights.includes(label)
        ? s.highlights.filter((h) => h !== label)
        : [...s.highlights, label],
    }));
  };

  const quickTypes = isGalleryMode
    ? [
        { id: "GALLERY_ITEM", label: "Project Gallery" },
        { id: "COMMUNITY_POST", label: "Community Q&A" },
      ]
    : [
        { id: "", label: "All" },
        { id: "PROPERTY_LISTING", label: "To-Let & Properties" },
        { id: "GALLERY_ITEM", label: "Project Gallery" },
        { id: "COMMUNITY_POST", label: "Community Q&A" },
      ];

  const sectionTitle = isPropertyMode
    ? `To-Let & Property Listings (${listings?.count || 0})`
    : isGalleryMode
      ? `Project Gallery & Community Q&A (${listings?.count || 0})`
      : `Listings, Gallery & Q&A (${listings?.count || 0})`;

  return (
    <SectionCard
      title={sectionTitle}
      action={
        <div className="flex flex-wrap gap-1.5">
          {!isPropertyMode && (
            <Button
              type="button"
              variant="secondary"
              onClick={() => setEditing({ ...EMPTY_LISTING, listing_type: "GALLERY_ITEM", status: "published" })}
            >
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              Gallery Photo
            </Button>
          )}
          {!isGalleryMode && (
            <Button type="button" onClick={() => setEditing({ ...EMPTY_LISTING, listing_type: "PROPERTY_LISTING" })}>
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              Add Property / To-Let
            </Button>
          )}
        </div>
      }
    >
      <div className="mb-3 space-y-2.5">
        {!isPropertyMode && (
          <div className="flex flex-wrap items-center gap-1.5" role="tablist" aria-label="Listing types">
            {quickTypes.map((t) => {
              const active = filters.listing_type === t.id;
              return (
                <button
                  key={t.id || "all"}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  onClick={() => onFiltersChange((f) => ({ ...f, listing_type: t.id }))}
                  className={`inline-flex min-h-[32px] items-center rounded-lg border px-2.5 text-xs font-semibold transition-colors ${
                    active
                      ? "border-[#0F2942] bg-[#0F2942] text-white"
                      : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                  }`}
                >
                  {t.label}
                </button>
              );
            })}
          </div>
        )}

        <div className="flex flex-wrap gap-2">
          <label className="relative min-w-[200px] flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" aria-hidden="true" />
            <input
              type="search"
              aria-label="Search listings"
              placeholder={
                isPropertyMode
                  ? "Search property title, locality, SPID..."
                  : "Search title, locality, category, ID..."
              }
              value={filters.q}
              onChange={(e) => onFiltersChange((f) => ({ ...f, q: e.target.value }))}
              className={`${fieldCls} pl-9`}
            />
          </label>
          <select
            aria-label="Filter by listing status"
            value={filters.status}
            onChange={(e) => onFiltersChange((f) => ({ ...f, status: e.target.value }))}
            className={`${fieldCls} sm:w-44`}
          >
            <option value="">All statuses</option>
            <option value="published">Published (Live)</option>
            <option value="pending_review">Pending Review</option>
            <option value="draft">Draft / Hidden</option>
            <option value="closed">Closed / Booked</option>
          </select>
        </div>
      </div>

      {editing && (
        <form onSubmit={handleSubmit} className="mb-4 grid gap-3 rounded-xl border border-slate-300 bg-slate-50 p-4 sm:grid-cols-2 lg:grid-cols-3">
          <div className="flex items-center justify-between sm:col-span-2 lg:col-span-3">
            <h3 className="text-sm font-bold text-[#0F2942]">
              {editing.id
                ? `Edit ${editing.listing_type === "PROPERTY_LISTING" ? "Property / To-Let Listing" : editing.listing_type === "COMMUNITY_POST" ? "Community Q&A" : "Gallery Item"}`
                : editing.listing_type === "PROPERTY_LISTING"
                  ? "Add Property / To-Let Listing"
                  : editing.listing_type === "COMMUNITY_POST"
                    ? "Add Community Q&A"
                    : "Add Gallery Photo"}
            </h3>
            <button type="button" onClick={() => setEditing(null)} className="text-xs font-semibold text-slate-600 hover:underline">
              Close
            </button>
          </div>

          {formError && (
            <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-700 sm:col-span-2 lg:col-span-3">
              {formError}
            </p>
          )}

          {!isPropertyMode && (
            <label className="text-xs font-semibold text-slate-700">
              Type
              <select
                value={editing.listing_type}
                onChange={(e) => setEditing((s) => ({ ...s, listing_type: e.target.value }))}
                className={`${fieldCls} mt-1`}
              >
                <option value="PROPERTY_LISTING">Property / To-Let</option>
                <option value="GALLERY_ITEM">Gallery Item</option>
                <option value="COMMUNITY_POST">Community Q&A</option>
              </select>
            </label>
          )}
          <label className="text-xs font-semibold text-slate-700">
            Status
            <select
              value={editing.status}
              onChange={(e) => setEditing((s) => ({ ...s, status: e.target.value }))}
              className={`${fieldCls} mt-1`}
            >
              <option value="pending_review">Pending Review</option>
              <option value="published">Published (Live)</option>
              <option value="draft">Draft / Hidden</option>
              <option value="closed">Closed / Booked</option>
            </select>
          </label>
          <label className="text-xs font-semibold text-slate-700 sm:col-span-2">
            Title *
            <input
              required
              value={editing.title}
              onChange={(e) => setEditing((s) => ({ ...s, title: e.target.value }))}
              className={`${fieldCls} mt-1`}
            />
          </label>
          <label className="text-xs font-semibold text-slate-700">
            Locality *
            <input
              required={editing.listing_type === "PROPERTY_LISTING"}
              value={editing.locality}
              onChange={(e) => setEditing((s) => ({ ...s, locality: e.target.value }))}
              placeholder="Whitefield, Bellandur..."
              className={`${fieldCls} mt-1`}
            />
          </label>
          {editing.listing_type !== "PROPERTY_LISTING" && (
            <label className="text-xs font-semibold text-slate-700">
              Category / Topic
              <input
                value={editing.category}
                onChange={(e) => setEditing((s) => ({ ...s, category: e.target.value }))}
                placeholder={editing.listing_type === "COMMUNITY_POST" ? "Dampness & Leaks" : "Wall Textures"}
                className={`${fieldCls} mt-1`}
              />
            </label>
          )}

          {editing.listing_type === "PROPERTY_LISTING" && (
            <>
              <label className="text-xs font-semibold text-slate-700">
                Purpose
                <select
                  value={editing.listingMode}
                  onChange={(e) => setEditing((s) => ({ ...s, listingMode: e.target.value }))}
                  className={`${fieldCls} mt-1`}
                >
                  <option value="rent">For Rent / To-Let</option>
                  <option value="sale">For Sale</option>
                </select>
              </label>
              <label className="text-xs font-semibold text-slate-700">
                Property Type
                <select
                  value={editing.propertyKind}
                  onChange={(e) => setEditing((s) => ({ ...s, propertyKind: e.target.value }))}
                  className={`${fieldCls} mt-1`}
                >
                  <option value="apartment">Apartment</option>
                  <option value="house">Independent House</option>
                  <option value="villa">Villa</option>
                  <option value="land">Land / Plot</option>
                </select>
              </label>
              <label className="text-xs font-semibold text-slate-700">
                Apartment / Society
                <input
                  value={editing.apartmentName}
                  onChange={(e) => setEditing((s) => ({ ...s, apartmentName: e.target.value }))}
                  className={`${fieldCls} mt-1`}
                />
              </label>
              {editing.propertyKind === "land" ? (
                <>
                  <label className="text-xs font-semibold text-slate-700">
                    Plot Category
                    <input
                      value={editing.landCategory}
                      onChange={(e) => setEditing((s) => ({ ...s, landCategory: e.target.value }))}
                      className={`${fieldCls} mt-1`}
                    />
                  </label>
                  <label className="text-xs font-semibold text-slate-700">
                    Plot Dimensions
                    <input
                      value={editing.plotDimensions}
                      onChange={(e) => setEditing((s) => ({ ...s, plotDimensions: e.target.value }))}
                      placeholder="30×40 ft"
                      className={`${fieldCls} mt-1`}
                    />
                  </label>
                  <label className="text-xs font-semibold text-slate-700">
                    Khata / Approval
                    <input
                      value={editing.khataApproval}
                      onChange={(e) => setEditing((s) => ({ ...s, khataApproval: e.target.value }))}
                      placeholder="BDA / A-Khata"
                      className={`${fieldCls} mt-1`}
                    />
                  </label>
                </>
              ) : (
                <>
                  <label className="text-xs font-semibold text-slate-700">
                    BHK / Configuration
                    <input
                      value={editing.bhk}
                      onChange={(e) => setEditing((s) => ({ ...s, bhk: e.target.value }))}
                      placeholder="2BHK, 3BHK..."
                      className={`${fieldCls} mt-1`}
                    />
                  </label>
                  <label className="text-xs font-semibold text-slate-700">
                    Furnishing
                    <select
                      value={editing.furnishing}
                      onChange={(e) => setEditing((s) => ({ ...s, furnishing: e.target.value }))}
                      className={`${fieldCls} mt-1`}
                    >
                      <option value="Unfurnished">Unfurnished</option>
                      <option value="Semi-Furnished">Semi-Furnished</option>
                      <option value="Fully Furnished">Fully Furnished</option>
                      <option value="Not Applicable">Not Applicable</option>
                    </select>
                  </label>
                </>
              )}
              <label className="text-xs font-semibold text-slate-700">
                {editing.listingMode === "sale" ? "Price (₹)" : "Monthly Rent (₹)"}
                <input
                  value={editing.price}
                  onChange={(e) => setEditing((s) => ({ ...s, price: e.target.value }))}
                  className={`${fieldCls} mt-1`}
                />
              </label>
              <label className="text-xs font-semibold text-slate-700">
                Area (sq.ft)
                <input
                  value={editing.areaSqft}
                  onChange={(e) => setEditing((s) => ({ ...s, areaSqft: e.target.value }))}
                  className={`${fieldCls} mt-1`}
                />
              </label>
              <label className="text-xs font-semibold text-slate-700">
                Deposit (₹)
                <input
                  value={editing.deposit}
                  onChange={(e) => setEditing((s) => ({ ...s, deposit: e.target.value }))}
                  className={`${fieldCls} mt-1`}
                />
              </label>
              <label className="text-xs font-semibold text-slate-700">
                Maintenance (₹)
                <input
                  value={editing.maintenance}
                  onChange={(e) => setEditing((s) => ({ ...s, maintenance: e.target.value }))}
                  className={`${fieldCls} mt-1`}
                />
              </label>
              <label className="text-xs font-semibold text-slate-700">
                Available From
                <input
                  value={editing.availableFrom}
                  onChange={(e) => setEditing((s) => ({ ...s, availableFrom: e.target.value }))}
                  placeholder="Immediate"
                  className={`${fieldCls} mt-1`}
                />
              </label>
              <label className="text-xs font-semibold text-slate-700">
                Bathrooms
                <input
                  value={editing.bathrooms}
                  onChange={(e) => setEditing((s) => ({ ...s, bathrooms: e.target.value }))}
                  className={`${fieldCls} mt-1`}
                />
              </label>
              <label className="text-xs font-semibold text-slate-700">
                Floor / Facing
                <input
                  value={editing.floorInfo}
                  onChange={(e) => setEditing((s) => ({ ...s, floorInfo: e.target.value }))}
                  placeholder="4th floor"
                  className={`${fieldCls} mt-1`}
                />
              </label>
              <label className="text-xs font-semibold text-slate-700">
                Parking
                <input
                  value={editing.parking}
                  onChange={(e) => setEditing((s) => ({ ...s, parking: e.target.value }))}
                  className={`${fieldCls} mt-1`}
                />
              </label>
              <label className="text-xs font-semibold text-slate-700">
                Preferred Tenants
                <input
                  value={editing.preferredTenants}
                  onChange={(e) => setEditing((s) => ({ ...s, preferredTenants: e.target.value }))}
                  placeholder="Family / Bachelors"
                  className={`${fieldCls} mt-1`}
                />
              </label>
              <label className="text-xs font-semibold text-slate-700">
                Contact Name
                <input
                  value={editing.contactName}
                  onChange={(e) => setEditing((s) => ({ ...s, contactName: e.target.value }))}
                  className={`${fieldCls} mt-1`}
                />
              </label>
              <label className="text-xs font-semibold text-slate-700">
                Contact Phone
                <input
                  value={editing.contactPhone}
                  onChange={(e) => setEditing((s) => ({ ...s, contactPhone: e.target.value }))}
                  className={`${fieldCls} mt-1`}
                />
              </label>
              <div className="space-y-1.5 sm:col-span-2 lg:col-span-3">
                <span className="text-xs font-semibold text-slate-700">Highlights</span>
                <div className="flex flex-wrap gap-1.5">
                  {HIGHLIGHT_OPTIONS.map((hl) => {
                    const checked = editing.highlights.includes(hl);
                    return (
                      <button
                        key={hl}
                        type="button"
                        onClick={() => toggleHighlight(hl)}
                        className={`min-h-[28px] rounded-full border px-2.5 text-[11px] font-semibold ${
                          checked
                            ? "border-[#0F766E] bg-[#0F766E] text-white"
                            : "border-slate-200 bg-white text-slate-700"
                        }`}
                      >
                        {hl}
                      </button>
                    );
                  })}
                </div>
              </div>
            </>
          )}

          {(editing.listing_type === "PROPERTY_LISTING" || editing.listing_type === "COMMUNITY_POST") && (
            <label className="text-xs font-semibold text-slate-700 sm:col-span-2 lg:col-span-3">
              {editing.listing_type === "COMMUNITY_POST" ? "Question Details" : "Description"}
              <textarea
                rows={2}
                value={editing.description}
                onChange={(e) => setEditing((s) => ({ ...s, description: e.target.value }))}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white p-2.5 text-sm outline-none focus:border-[#0F2942]"
              />
            </label>
          )}

          <label className="text-xs font-semibold text-slate-700 sm:col-span-2 lg:col-span-3">
            Image URLs (one per line)
            <textarea
              rows={2}
              value={editing.mediaText}
              onChange={(e) => setEditing((s) => ({ ...s, mediaText: e.target.value }))}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white p-2.5 font-mono text-xs outline-none focus:border-[#0F2942]"
            />
          </label>

          <details className="sm:col-span-2 lg:col-span-3 text-xs">
            <summary className="cursor-pointer font-semibold text-slate-600">Advanced fields & JSON</summary>
            <div className="mt-2 grid gap-2 sm:grid-cols-2">
              <input
                value={editing.external_id}
                onChange={(e) => setEditing((s) => ({ ...s, external_id: e.target.value }))}
                placeholder="External ID (auto-generated if blank)"
                className={`${fieldCls} font-mono text-xs`}
              />
              <input
                value={editing.internal_evidence}
                onChange={(e) => setEditing((s) => ({ ...s, internal_evidence: e.target.value }))}
                placeholder="Private admin notes"
                className={fieldCls}
              />
              <textarea
                rows={3}
                value={editing.attributesText}
                onChange={(e) => setEditing((s) => ({ ...s, attributesText: e.target.value }))}
                className="sm:col-span-2 w-full rounded-lg border border-slate-300 bg-white p-2.5 font-mono text-xs"
              />
            </div>
          </details>

          <div className="flex flex-wrap gap-2 sm:col-span-2 lg:col-span-3">
            <Button type="submit" loading={busy} disabled={busy}>
              {editing.id ? "Save Changes" : "Create Item"}
            </Button>
            <Button type="button" variant="secondary" onClick={() => setEditing(null)}>
              Cancel
            </Button>
          </div>
        </form>
      )}

      {!rows.length ? (
        <EmptyState
          title={isPropertyMode ? "No property listings yet" : "No items found"}
          description={
            isPropertyMode
              ? "Add a To-Let or Sale listing here, or create one in HomeRefix — it syncs automatically."
              : "Adjust filters or add a gallery item or Q&A post."
          }
        />
      ) : (
        <div className={`grid gap-3 ${isPropertyMode ? "sm:grid-cols-2" : "sm:grid-cols-2 lg:grid-cols-3"}`}>
          {rows.map((row) => {
            const attrs = row.attributes || {};
            const firstImg = resolveClientMediaUrl((row.media_urls || [])[0]);
            const isProperty = row.listing_type === "PROPERTY_LISTING";
            const isCommunity = row.listing_type === "COMMUNITY_POST";
            const replies = Array.isArray(attrs.comments) ? attrs.comments : [];
            return (
              <article
                key={row.id}
                className="flex flex-col overflow-hidden rounded-lg border border-slate-200 bg-white"
              >
                {firstImg ? (
                  <div className="relative aspect-[16/10] w-full overflow-hidden bg-slate-100">
                    <img src={firstImg} alt={row.title} loading="lazy" className="h-full w-full object-cover" />
                    {row.media_urls?.length > 1 && (
                      <span className="absolute bottom-2 right-2 rounded bg-slate-900/75 px-1.5 py-0.5 text-[10px] font-semibold text-white">
                        +{row.media_urls.length - 1} more
                      </span>
                    )}
                  </div>
                ) : isCommunity ? (
                  <div className="flex items-center gap-2 border-b border-slate-100 bg-slate-50 px-3 py-2 text-xs font-semibold text-[#0F2942]">
                    <MessageSquare className="h-3.5 w-3.5 text-[#0F766E]" aria-hidden="true" />
                    <span>{row.category || attrs.topic || "Community Q&A"}</span>
                    {replies.length > 0 && (
                      <span className="ml-auto rounded-full bg-white px-2 py-0.5 text-[10px] font-semibold text-slate-600">
                        {replies.length} {replies.length === 1 ? "reply" : "replies"}
                      </span>
                    )}
                  </div>
                ) : null}

                <div className="flex flex-1 flex-col justify-between gap-2.5 p-3">
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <StatusBadge
                        status={row.status}
                        tone={row.status === "published" ? "success" : row.status === "pending_review" ? "warning" : "neutral"}
                      />
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-slate-600">
                        {isCommunity ? "Q&A" : isProperty ? (attrs.listingType === "sale" ? "For Sale" : "To-Let") : "Gallery"}
                      </span>
                      {attrs.spid && (
                        <span className="font-mono text-[10px] font-semibold text-slate-500">{attrs.spid}</span>
                      )}
                      {isProperty && attrs.posterRole && (
                        <span className="rounded bg-slate-50 px-1.5 py-0.5 text-[10px] capitalize text-slate-500 border border-slate-200">
                          {attrs.posterRole}
                        </span>
                      )}
                    </div>
                    <h3 className="line-clamp-2 text-sm font-bold text-slate-900">{row.title}</h3>
                    {isProperty ? (
                      <div className="space-y-1 text-xs text-slate-600">
                        <p>
                          {[
                            attrs.apartmentName,
                            attrs.bhk,
                            attrs.propertyType,
                            attrs.furnishing !== "Not Applicable" ? attrs.furnishing : "",
                            attrs.areaSqft ? `${attrs.areaSqft} sq.ft` : "",
                            row.locality,
                          ]
                            .filter(Boolean)
                            .join(" · ")}
                        </p>
                        <div className="flex flex-wrap items-center gap-x-3 gap-y-0.5">
                          {attrs.price && (
                            <span className="text-sm font-bold tabular-nums text-[#0F2942]">
                              {formatHubINR(attrs.price)}
                              {attrs.listingType !== "sale" ? <span className="text-xs font-normal text-slate-500"> / mo</span> : null}
                            </span>
                          )}
                          {attrs.deposit && <span>Deposit: {formatHubINR(attrs.deposit)}</span>}
                          {attrs.maintenance && <span>Maint: {formatHubINR(attrs.maintenance)}</span>}
                          {attrs.availableFrom && <span>Avail: {attrs.availableFrom}</span>}
                        </div>
                        {(attrs.contactName || attrs.contactPhone) && (
                          <p className="text-[11px] text-slate-500">
                            {[attrs.contactName, attrs.contactPhone].filter(Boolean).join(" · ")}
                          </p>
                        )}
                        {Array.isArray(attrs.highlights) && attrs.highlights.length > 0 && (
                          <div className="flex flex-wrap gap-1 pt-0.5">
                            {attrs.highlights.slice(0, 4).map((hl) => (
                              <span key={hl} className="rounded-full bg-[#0F766E]/10 px-2 py-0.5 text-[10px] font-medium text-[#0F766E]">
                                {hl}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    ) : (
                      <p className="text-xs text-slate-600">
                        {[row.category, row.locality, attrs.service].filter(Boolean).join(" · ") || row.external_id}
                      </p>
                    )}
                    {isCommunity && attrs.questionDetails && (
                      <p className="line-clamp-2 text-xs text-slate-500">{attrs.questionDetails}</p>
                    )}
                  </div>

                  <div className="flex flex-wrap items-center gap-1.5 border-t border-slate-100 pt-2">
                    {isProperty && row.status !== "published" && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => quickStatus(row, "published")}
                        className="inline-flex min-h-[30px] items-center gap-1 rounded-md border border-emerald-200 bg-emerald-50 px-2 text-[11px] font-semibold text-emerald-800 hover:bg-emerald-100"
                      >
                        <CheckCircle2 className="h-3 w-3" aria-hidden="true" /> Publish
                      </button>
                    )}
                    {isProperty && row.status === "published" && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => quickStatus(row, "draft")}
                        className="inline-flex min-h-[30px] items-center gap-1 rounded-md border border-slate-200 px-2 text-[11px] font-semibold text-slate-700 hover:bg-slate-50"
                      >
                        <PauseCircle className="h-3 w-3" aria-hidden="true" /> Hide
                      </button>
                    )}
                    {isProperty && row.status !== "closed" && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => quickStatus(row, "closed")}
                        className="inline-flex min-h-[30px] items-center gap-1 rounded-md border border-slate-200 px-2 text-[11px] font-semibold text-slate-700 hover:bg-slate-50"
                      >
                        <XCircle className="h-3 w-3" aria-hidden="true" /> Close
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => setEditing(rowToForm(row))}
                      className="inline-flex min-h-[30px] flex-1 items-center justify-center rounded-md border border-slate-200 px-2 text-xs font-semibold text-slate-800 hover:bg-slate-50"
                    >
                      Edit
                    </button>
                    <button
                      type="button"
                      aria-label={`Delete ${row.title}`}
                      onClick={() => onDelete(row)}
                      className="grid h-[30px] w-[30px] place-items-center rounded-md border border-red-200 text-red-600 hover:bg-red-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </SectionCard>
  );
}
