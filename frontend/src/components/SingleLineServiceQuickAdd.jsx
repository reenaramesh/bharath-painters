import { useMemo, useState } from "react";
import { Layers, ListPlus, PackageCheck, Plus, Sparkles } from "lucide-react";
import {
  CORE_HEADINGS,
  buildSingleLineSuggestions,
  findCategoryByHeadingName,
  resolveSingleLineHeading,
} from "../utils/serviceHeadingResolver.js";
import {
  PROPERTY_TURNKEY_PACKS,
  expandTurnkeyPack,
  parseBatchServiceLines,
} from "../utils/batchServiceParser.js";
import { findSqftUnit } from "../utils/quotationUnits.js";
import LineItemImageStrip from "./LineItemImageStrip.jsx";
import { deleteQuotationLineItemImage, uploadStagedLineItemImage } from "../utils/lineItemImages.js";
import "./single-line-quick-add.css";

const money = (value) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(Number(value || 0));

function sanitizeLine({ _headingName, _unitLabel, ...line }) {
  return line;
}

function defaultUnitForSelection(units = [], headingName = "", suggestion = null) {
  if (suggestion?.defaultUnitId) {
    const byId = units.find((u) => String(u.id) === String(suggestion.defaultUnitId));
    if (byId) return byId;
  }
  if (suggestion?.defaultUnitName) {
    const byName = units.find((u) => String(u.name || "").trim().toLowerCase() === String(suggestion.defaultUnitName).trim().toLowerCase());
    if (byName) return byName;
  }
  const lowerHeading = String(headingName || "").toLowerCase();
  if (lowerHeading.includes("paint") || lowerHeading.includes("waterproof")) {
    return findSqftUnit(units) || units[0] || null;
  }
  if (lowerHeading.includes("electr")) {
    return units.find((u) => /^(nos|point|job)$/i.test(String(u.name || "").trim())) || units[0] || null;
  }
  return units.find((u) => /^(job|nos|no\.?|unit)$/i.test(String(u.name || "").trim())) || findSqftUnit(units) || units[0] || null;
}

export default function SingleLineServiceQuickAdd({
  masters = {},
  rooms = [],
  onAdd,
  onAddMany,
  disabled = false,
  compact = false,
}) {
  const suggestions = useMemo(() => buildSingleLineSuggestions(masters), [masters]);
  const categories = useMemo(() => masters.categories || [], [masters.categories]);
  const brands = useMemo(() => masters.brands || [], [masters.brands]);
  const units = useMemo(() => masters.units || [], [masters.units]);

  const sqftUnit = useMemo(() => findSqftUnit(units), [units]);

  const [mode, setMode] = useState("single");
  const [query, setQuery] = useState("");
  const [selectedSuggestion, setSelectedSuggestion] = useState(null);
  const [headingOverride, setHeadingOverride] = useState("");
  const [roomKey, setRoomKey] = useState("");
  const [brandId, setBrandId] = useState("");
  const [unitId, setUnitId] = useState("");
  const [quantity, setQuantity] = useState("1");
  const [rate, setRate] = useState("");
  const [saveToMaster, setSaveToMaster] = useState(false);
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [formError, setFormError] = useState("");
  const [stagedImages, setStagedImages] = useState([]);
  const [uploadingPhoto, setUploadingPhoto] = useState(false);
  const [batchText, setBatchText] = useState("");
  const [batchHeadingOverrides, setBatchHeadingOverrides] = useState({});
  const [packFeedback, setPackFeedback] = useState("");

  const resolved = useMemo(() => resolveSingleLineHeading(query, masters), [query, masters]);

  const effectiveHeadingName = headingOverride || resolved.headingName || "Basic Repair";
  const effectiveCategory = useMemo(
    () => findCategoryByHeadingName(categories, effectiveHeadingName),
    [categories, effectiveHeadingName],
  );

  const headingChoices = useMemo(() => {
    const names = [...CORE_HEADINGS];
    categories.forEach((cat) => {
      if (cat.name && !names.some((n) => n.toLowerCase() === cat.name.toLowerCase())) {
        names.push(cat.name);
      }
    });
    return names;
  }, [categories]);

  const filteredSuggestions = useMemo(() => {
    const term = query.trim().toLowerCase();
    if (!term) return suggestions.slice(0, 12);
    return suggestions
      .filter(
        (entry) =>
          entry.label.toLowerCase().includes(term) ||
          entry.headingName.toLowerCase().includes(term),
      )
      .slice(0, 12);
  }, [suggestions, query]);

  const chosenRoom = useMemo(
    () => rooms.find((r) => String(r.key || r.id) === String(roomKey)) || null,
    [rooms, roomKey],
  );

  const parsedBatchLines = useMemo(() => {
    const lines = parseBatchServiceLines(batchText, masters, chosenRoom);
    return lines.map((line, index) => {
      const override = batchHeadingOverrides[index];
      if (!override) return line;
      const cat = findCategoryByHeadingName(categories, override);
      return {
        ...line,
        service_category: cat?.id || "",
        custom_service_category: cat ? "" : override,
        is_additional_service: !override.toLowerCase().includes("paint"),
        specification_details: { ...line.specification_details, single_line_heading: override },
        _headingName: override,
      };
    });
  }, [batchText, masters, chosenRoom, batchHeadingOverrides, categories]);

  function emitLines(lines) {
    const clean = lines.map(sanitizeLine);
    if (onAddMany) {
      onAddMany(clean);
    } else {
      clean.forEach((line) => onAdd?.(line));
    }
  }

  function applySuggestion(entry) {
    setQuery(entry.label);
    setSelectedSuggestion(entry);
    setHeadingOverride("");
    const pickedUnit = defaultUnitForSelection(units, entry.headingName, entry);
    setUnitId(pickedUnit ? String(pickedUnit.id) : "");
    if (entry.defaultRate !== "" && entry.defaultRate !== null && entry.defaultRate !== undefined) {
      setRate(String(entry.defaultRate));
    }
    setSaveToMaster(false);
    setDropdownOpen(false);
    setFormError("");
  }

  function handleQueryChange(value) {
    setQuery(value);
    setSelectedSuggestion(null);
    setHeadingOverride("");
    setDropdownOpen(true);
    setFormError("");
  }

  async function handleUploadSinglePhotos(files) {
    setUploadingPhoto(true);
    try {
      const uploaded = [];
      for (const file of files) {
        const res = await uploadStagedLineItemImage(file);
        uploaded.push(res);
      }
      setStagedImages((current) => [...current, ...uploaded].slice(0, 3));
    } finally {
      setUploadingPhoto(false);
    }
  }

  async function handleDeleteSinglePhoto(img) {
    if (img?.id) {
      try { await deleteQuotationLineItemImage(img.id); } catch { /* remove locally even if already detached */ }
    }
    setStagedImages((current) => current.filter((entry) => entry.id !== img.id));
  }

  function handleSubmit(event) {
    event?.preventDefault?.();
    const label = query.trim();
    if (!label) {
      setFormError("Enter a service or product name.");
      return;
    }
    const qtyNum = Number(quantity);
    if (!Number.isFinite(qtyNum) || qtyNum <= 0) {
      setFormError("Enter a quantity greater than 0.");
      return;
    }
    const rateNum = rate === "" ? 0 : Number(rate);
    if (!Number.isFinite(rateNum) || rateNum < 0) {
      setFormError("Enter a valid rate (0 or more).");
      return;
    }

    const matched =
      selectedSuggestion ||
      suggestions.find((entry) => entry.label.toLowerCase() === label.toLowerCase()) ||
      null;

    const resolvedUnitObj =
      (unitId && units.find((u) => String(u.id) === String(unitId))) ||
      defaultUnitForSelection(units, effectiveHeadingName, matched) ||
      sqftUnit ||
      null;
    const resolvedUnitId = resolvedUnitObj ? String(resolvedUnitObj.id) : "";
    const customUnit = resolvedUnitObj ? "" : "Job";

    emitLines([
      {
        service_category: effectiveCategory?.id || "",
        custom_service_category: effectiveCategory ? "" : effectiveHeadingName,
        save_service_category_to_master: false,
        service_type: matched?.serviceTypeId || "",
        custom_service_type: "",
        paint_type: matched?.paintTypeId || "",
        custom_product_type: matched?.paintTypeId ? "" : label,
        save_product_type_to_master: Boolean(!matched?.paintTypeId && saveToMaster),
        paint_brand: brandId || "",
        custom_brand: "",
        save_brand_to_master: false,
        color: "",
        description: label,
        promote_to_master: false,
        calculation_method: "MANUAL",
        is_additional_service: !effectiveHeadingName.toLowerCase().includes("paint"),
        coats: 1,
        quantity: qtyNum,
        unit: resolvedUnitId,
        custom_unit: customUnit,
        rate: String(rateNum),
        property_room_id: chosenRoom?.propertyRoomId || "",
        room_id: chosenRoom?.propertyRoomId || "",
        room_name: chosenRoom?.name || "General",
        included_areas: [chosenRoom?.name || "General"],
        lumpsum_item_pending: false,
        images: stagedImages,
        staged_image_ids: stagedImages.map((img) => img.id),
        specification_details: {
          surface: null,
          single_line_heading: effectiveHeadingName,
        },
      },
    ]);

    setQuery("");
    setSelectedSuggestion(null);
    setHeadingOverride("");
    setBrandId("");
    setUnitId("");
    setQuantity("1");
    setRate("");
    setStagedImages([]);
    setSaveToMaster(false);
    setDropdownOpen(false);
    setFormError("");
  }

  function handleBatchSubmit() {
    if (!parsedBatchLines.length) {
      setFormError("Paste or type at least one service line.");
      return;
    }
    emitLines(parsedBatchLines);
    setBatchText("");
    setBatchHeadingOverrides({});
    setFormError("");
    setMode("single");
  }

  function handleInsertPack(pack) {
    const expanded = expandTurnkeyPack(pack.id, masters, chosenRoom);
    if (!expanded.length) return;
    emitLines(expanded);
    setPackFeedback(`Added "${pack.title}" (${expanded.length} lines settled under their headings).`);
    setFormError("");
  }

  return (
    <section
      className={`slq-quick-add ${compact ? "is-compact" : ""}`}
      aria-label="Quick single-line service or product entry"
    >
      <div className="slq-header">
        <div>
          <h3 className="slq-title">
            <Sparkles size={16} aria-hidden="true" className="text-[#EA580C]" />
            Add Work or Room Price
          </h3>
          <p className="slq-subtitle">
            Tap a common work below or type your own work, qty, and fixed ₹ rate.
          </p>
        </div>
        <div className="grid w-full grid-cols-3 gap-1.5 sm:w-auto sm:inline-flex" role="tablist" aria-label="Entry mode">
          <button
            type="button"
            role="tab"
            aria-selected={mode === "single"}
            className={`slq-mode-tab justify-center whitespace-nowrap ${mode === "single" ? "is-active" : ""}`}
            onClick={() => { setMode("single"); setFormError(""); }}
          >
            <Plus size={14} aria-hidden="true" />
            Type Work
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={mode === "batch"}
            className={`slq-mode-tab justify-center whitespace-nowrap ${mode === "batch" ? "is-active" : ""}`}
            onClick={() => { setMode("batch"); setFormError(""); }}
          >
            <ListPlus size={14} aria-hidden="true" />
            Paste List
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={mode === "packs"}
            className={`slq-mode-tab justify-center whitespace-nowrap ${mode === "packs" ? "is-active" : ""}`}
            onClick={() => { setMode("packs"); setFormError(""); setPackFeedback(""); }}
          >
            <Layers size={14} aria-hidden="true" />
            Packs
          </button>
        </div>
      </div>

      {mode === "single" && (
        <>
          <div className="-mx-1 mb-3 flex gap-2 overflow-x-auto px-1 pb-1 sm:flex-wrap sm:overflow-visible" aria-label="Quick painting presets">
            {["Interior Painting", "Ceiling Painting", "Exterior Painting", "Putty & Wall Repair", "Waterproofing"].map((preset) => (
              <button
                key={preset}
                type="button"
                disabled={disabled}
                onClick={() => {
                  const matched = suggestions.find((entry) => entry.label.toLowerCase().includes(preset.toLowerCase()));
                  if (matched) applySuggestion(matched);
                  else handleQueryChange(preset);
                  setDropdownOpen(false);
                }}
                className="min-h-[40px] shrink-0 whitespace-nowrap rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-800 hover:border-[#EA580C] hover:bg-orange-50 hover:text-[#C2410C] bp-ui-action"
              >
                + {preset}
              </button>
            ))}
          </div>

          <div className="slq-grid">
            <div className="slq-input-wrap">
              <label className="slq-field-label" htmlFor="slq-service-input">
                What work?
              </label>
              <input
                id="slq-service-input"
                type="text"
                className="bp-ui-control slq-control"
                placeholder="e.g. Hall Repainting, Crack Repair, Putty"
                value={query}
                disabled={disabled}
                autoComplete="off"
                onFocus={() => setDropdownOpen(true)}
                onBlur={() => window.setTimeout(() => setDropdownOpen(false), 160)}
                onChange={(event) => handleQueryChange(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter") {
                    event.preventDefault();
                    handleSubmit(event);
                  } else if (event.key === "Escape") {
                    setDropdownOpen(false);
                  }
                }}
              />
              {dropdownOpen && filteredSuggestions.length > 0 && (
                <ul className="slq-suggestions" role="listbox" aria-label="Matching services and products">
                  {filteredSuggestions.map((entry) => (
                    <li key={`${entry.kind}-${entry.id}-${entry.headingName}`}>
                      <button
                        type="button"
                        className="slq-suggestion-btn"
                        onMouseDown={(event) => {
                          event.preventDefault();
                          applySuggestion(entry);
                        }}
                      >
                        <span className="slq-suggestion-label">{entry.label}</span>
                        <span className="slq-suggestion-meta">
                          <span className="slq-badge">{entry.headingName}</span>
                          {entry.defaultRate !== "" && entry.defaultRate != null && (
                            <small>
                              {money(entry.defaultRate)}
                              {entry.defaultUnitName ? ` / ${entry.defaultUnitName}` : ""}
                            </small>
                          )}
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <label className="slq-field">
              <span className="slq-field-label">Room (Optional)</span>
              <select
                aria-label="Quick-add Room or Area"
                className="bp-ui-control slq-control"
                value={roomKey}
                disabled={disabled}
                onChange={(event) => setRoomKey(event.target.value)}
              >
                <option value="">Whole House / General</option>
                {rooms.map((room) => (
                  <option key={room.key || room.id} value={room.key || room.id}>
                    {room.name}
                  </option>
                ))}
              </select>
            </label>

            <label className="slq-field">
              <span className="slq-field-label">Brand (Optional)</span>
              <select
                aria-label="Quick-add Brand"
                className="bp-ui-control slq-control"
                value={brandId}
                disabled={disabled}
                onChange={(event) => setBrandId(event.target.value)}
              >
                <option value="">Any Brand</option>
                {brands.map((brand) => (
                  <option key={brand.id} value={brand.id}>
                    {brand.name}
                  </option>
                ))}
              </select>
            </label>

            <label className="slq-field">
              <span className="slq-field-label">Qty</span>
              <input
                aria-label="Quick-add Quantity"
                type="number"
                min="0.01"
                step="0.01"
                inputMode="decimal"
                className="bp-ui-control slq-control"
                value={quantity}
                disabled={disabled}
                onChange={(event) => setQuantity(event.target.value)}
              />
            </label>

            <label className="slq-field">
              <span className="slq-field-label">Unit</span>
              <select
                aria-label="Quick-add Unit"
                className="bp-ui-control slq-control"
                value={unitId || (defaultUnitForSelection(units, effectiveHeadingName, selectedSuggestion)?.id ? String(defaultUnitForSelection(units, effectiveHeadingName, selectedSuggestion).id) : "")}
                disabled={disabled}
                onChange={(event) => setUnitId(event.target.value)}
              >
                {units.length === 0 && <option value="">Job</option>}
                {units.map((u) => (
                  <option key={u.id} value={String(u.id)}>
                    {u.name}
                  </option>
                ))}
              </select>
            </label>

            <label className="slq-field">
              <span className="slq-field-label">Price / Rate (₹)</span>
              <input
                aria-label="Quick-add Rate"
                type="number"
                min="0"
                step="0.01"
                inputMode="decimal"
                placeholder="e.g. 5000"
                className="bp-ui-control slq-control"
                value={rate}
                disabled={disabled}
                onChange={(event) => setRate(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter") {
                    event.preventDefault();
                    handleSubmit(event);
                  }
                }}
              />
            </label>

            <div className="slq-submit-wrap">
              <button
                type="button"
                className="slq-add-btn bp-ui-action"
                disabled={disabled || uploadingPhoto || !query.trim()}
                onClick={handleSubmit}
              >
                <Plus size={16} aria-hidden="true" />
                Add Work
              </button>
            </div>
          </div>

          <div className="mt-3 rounded-xl border border-slate-200 bg-slate-50/70 px-3 py-2.5">
            <p className="mb-1.5 text-xs font-semibold text-slate-700">
              Line-item inspection photos (optional, up to 3)
            </p>
            <LineItemImageStrip
              images={stagedImages}
              editable={!disabled}
              busy={uploadingPhoto}
              compact
              itemLabel={query.trim() || "New work item"}
              onUploadFiles={handleUploadSinglePhotos}
              onDeleteImage={handleDeleteSinglePhoto}
            />
          </div>

          <details className="mt-3 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
            <summary className="cursor-pointer text-xs font-semibold text-slate-600">
              Work category ({effectiveHeadingName}) &amp; save options
            </summary>
            <div className="slq-heading-bar border-0 pt-2 mt-1" role="group" aria-label="Select or override trade heading">
              <span className="slq-heading-bar-label">Group under:</span>
              <div className="slq-heading-pills">
                {headingChoices.map((heading) => {
                  const active = heading.toLowerCase() === effectiveHeadingName.toLowerCase();
                  return (
                    <button
                      key={heading}
                      type="button"
                      aria-pressed={active}
                      className={`slq-pill ${active ? "is-active" : ""}`}
                      disabled={disabled}
                      onClick={() => setHeadingOverride(heading)}
                    >
                      {heading}
                    </button>
                  );
                })}
              </div>
              {query.trim() && !selectedSuggestion?.paintTypeId && (
                <label className="slq-save-master">
                  <input
                    type="checkbox"
                    checked={saveToMaster}
                    disabled={disabled}
                    onChange={(event) => setSaveToMaster(event.target.checked)}
                  />
                  Save &quot;{query.trim()}&quot; for future quotes
                </label>
              )}
            </div>
          </details>
        </>
      )}

      {mode === "batch" && (
        <div className="slq-batch-panel">
          <div className="slq-batch-controls">
            <label className="slq-field slq-batch-textarea-label">
              <span className="slq-field-label">
                Paste WhatsApp list or type one item per line (supports qty, unit &amp; @ rate)
              </span>
              <textarea
                rows={4}
                className="bp-ui-control slq-batch-textarea"
                placeholder={"2 bathroom tap leaks @ 450\n3x door hinge adjustment @ 400\n2 BHK deep cleaning @ 3500\nHall repainting 800 sqft @ 22\nWall crack patch & touch-up"}
                value={batchText}
                disabled={disabled}
                onChange={(event) => {
                  setBatchText(event.target.value);
                  setBatchHeadingOverrides({});
                  setFormError("");
                }}
              />
            </label>
            <div className="slq-batch-side">
              <label className="slq-field">
                <span className="slq-field-label">Default Room / Area</span>
                <select
                  aria-label="Batch Room or Area"
                  className="bp-ui-control slq-control"
                  value={roomKey}
                  disabled={disabled}
                  onChange={(event) => setRoomKey(event.target.value)}
                >
                  <option value="">General</option>
                  {rooms.map((room) => (
                    <option key={room.key || room.id} value={room.key || room.id}>
                      {room.name}
                    </option>
                  ))}
                </select>
              </label>
              <button
                type="button"
                className="slq-add-btn bp-ui-action"
                disabled={disabled || !parsedBatchLines.length}
                onClick={handleBatchSubmit}
              >
                <ListPlus size={16} aria-hidden="true" />
                Add All ({parsedBatchLines.length})
              </button>
            </div>
          </div>

          {parsedBatchLines.length > 0 && (
            <ul className="slq-batch-preview" aria-label="Parsed batch service preview">
              {parsedBatchLines.map((line, index) => (
                <li key={`${line.description}-${index}`} className="slq-batch-preview-row">
                  <div className="slq-batch-preview-main">
                    <strong>{line.description}</strong>
                    <small>
                      {line.quantity} {line._unitLabel} · {money(line.rate)}
                    </small>
                  </div>
                  <select
                    aria-label={`Heading for ${line.description}`}
                    className="slq-batch-heading-select"
                    value={line._headingName}
                    disabled={disabled}
                    onChange={(event) =>
                      setBatchHeadingOverrides((current) => ({
                        ...current,
                        [index]: event.target.value,
                      }))
                    }
                  >
                    {headingChoices.map((heading) => (
                      <option key={heading} value={heading}>
                        {heading}
                      </option>
                    ))}
                  </select>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {mode === "packs" && (
        <div className="slq-packs-panel">
          {packFeedback && (
            <p className="slq-pack-feedback" role="status">
              <PackageCheck size={16} aria-hidden="true" />
              {packFeedback}
            </p>
          )}
          <div className="slq-packs-grid">
            {PROPERTY_TURNKEY_PACKS.map((pack) => (
              <article key={pack.id} className="slq-pack-card">
                <div className="slq-pack-info">
                  <h4>{pack.title}</h4>
                  <p>{pack.subtitle}</p>
                  <div className="slq-pack-tags">
                    {[...new Set(pack.items.map((item) => item.heading))].map((heading) => (
                      <span key={heading} className="slq-badge">
                        {heading}
                      </span>
                    ))}
                  </div>
                </div>
                <button
                  type="button"
                  className="slq-pack-btn bp-ui-action"
                  disabled={disabled}
                  onClick={() => handleInsertPack(pack)}
                >
                  <Plus size={15} aria-hidden="true" />
                  Insert ({pack.items.length})
                </button>
              </article>
            ))}
          </div>
        </div>
      )}

      {formError && (
        <p className="slq-error" role="alert">
          {formError}
        </p>
      )}
    </section>
  );
}
