import { useId, useState } from "react";
import { Camera, ChevronLeft, ChevronRight, ImagePlus, Trash2, X, ZoomIn } from "lucide-react";
import { MAX_LINE_ITEM_PHOTOS } from "../utils/lineItemImages.js";

export default function LineItemImageStrip({
  images = [],
  editable = false,
  busy = false,
  onUploadFiles,
  onDeleteImage,
  itemLabel = "Work item",
  compact = false,
}) {
  const cameraId = useId();
  const galleryId = useId();
  const [viewerIndex, setViewerIndex] = useState(null);
  const [localError, setLocalError] = useState("");

  const safeImages = Array.isArray(images) ? images.filter((img) => img && img.image_url) : [];
  const remaining = Math.max(0, MAX_LINE_ITEM_PHOTOS - safeImages.length);

  if (!editable && safeImages.length === 0) return null;

  async function handleFileSelect(event) {
    const selected = [...(event.target.files || [])].slice(0, remaining);
    event.target.value = "";
    if (!selected.length || !onUploadFiles) return;
    setLocalError("");
    try {
      await onUploadFiles(selected);
    } catch (err) {
      setLocalError(
        err?.response?.data?.image ||
          err?.response?.data?.detail ||
          "Photo could not be uploaded. Try a JPG/PNG under 8 MB.",
      );
    }
  }

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        {safeImages.map((img, idx) => (
          <div
            key={img.id || img.image_url || idx}
            className={`group relative overflow-hidden rounded-xl border border-slate-200 bg-slate-50 ${
              compact ? "h-12 w-12" : "h-16 w-16"
            }`}
          >
            <button
              type="button"
              onClick={() => setViewerIndex(idx)}
              aria-label={`View photo ${idx + 1} for ${itemLabel}`}
              className="block h-full w-full focus-visible:outline focus-visible:outline-2 focus-visible:outline-indigo-600"
            >
              <img
                src={img.image_url}
                alt={img.caption || `${itemLabel} photo ${idx + 1}`}
                className="h-full w-full object-cover"
              />
              <span className="pointer-events-none absolute inset-0 flex items-center justify-center bg-slate-950/0 text-white opacity-0 transition group-hover:bg-slate-950/35 group-hover:opacity-100">
                <ZoomIn className="h-4 w-4" aria-hidden="true" />
              </span>
            </button>
            {editable && onDeleteImage && (
              <button
                type="button"
                disabled={busy}
                onClick={() => onDeleteImage(img)}
                aria-label={`Remove photo ${idx + 1}`}
                className="absolute right-0.5 top-0.5 grid h-6 w-6 place-items-center rounded-full bg-slate-950/80 text-white hover:bg-red-600 disabled:opacity-40"
              >
                <Trash2 className="h-3 w-3" aria-hidden="true" />
              </button>
            )}
          </div>
        ))}

        {editable && remaining > 0 && onUploadFiles && (
          <div className="flex flex-wrap items-center gap-1.5">
            <label
              htmlFor={cameraId}
              className={`inline-flex min-h-[44px] cursor-pointer items-center gap-1.5 rounded-xl border border-dashed border-indigo-300 bg-indigo-50/70 px-3 text-xs font-bold text-indigo-800 hover:bg-indigo-100 ${
                busy ? "pointer-events-none opacity-50" : ""
              }`}
            >
              <Camera className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{busy ? "Uploading..." : "Take Photo"}</span>
              <input
                id={cameraId}
                type="file"
                accept="image/*"
                capture="environment"
                disabled={busy}
                onChange={handleFileSelect}
                className="sr-only"
              />
            </label>
            <label
              htmlFor={galleryId}
              className={`inline-flex min-h-[44px] cursor-pointer items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 text-xs font-semibold text-slate-700 hover:bg-slate-50 ${
                busy ? "pointer-events-none opacity-50" : ""
              }`}
            >
              <ImagePlus className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{safeImages.length ? `Gallery (${safeImages.length}/${MAX_LINE_ITEM_PHOTOS})` : "Gallery"}</span>
              <input
                id={galleryId}
                type="file"
                accept="image/*"
                multiple={remaining > 1}
                disabled={busy}
                onChange={handleFileSelect}
                className="sr-only"
              />
            </label>
          </div>
        )}
      </div>

      {localError && (
        <p role="alert" className="text-xs font-semibold text-red-700">
          {localError}
        </p>
      )}

      {viewerIndex !== null && safeImages[viewerIndex] && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={`Photo preview for ${itemLabel}`}
          className="fixed inset-0 z-[120] flex items-center justify-center bg-slate-950/80 p-4"
          onClick={() => setViewerIndex(null)}
        >
          <div
            className="relative max-h-[90dvh] w-full max-w-2xl overflow-hidden rounded-2xl bg-white shadow-2xl"
            onClick={(event) => event.stopPropagation()}
          >
            <header className="flex items-center justify-between border-b px-4 py-3">
              <div className="min-w-0">
                <p className="truncate text-sm font-bold text-slate-900">{itemLabel}</p>
                <p className="text-xs text-slate-500">
                  Photo {viewerIndex + 1} of {safeImages.length}
                  {safeImages[viewerIndex].caption ? ` · ${safeImages[viewerIndex].caption}` : ""}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setViewerIndex(null)}
                aria-label="Close photo preview"
                className="grid h-11 w-11 place-items-center rounded-xl border border-slate-200 text-slate-700 hover:bg-slate-100"
              >
                <X className="h-5 w-5" aria-hidden="true" />
              </button>
            </header>
            <div className="relative flex max-h-[72dvh] items-center justify-center bg-slate-950 p-3">
              <img
                src={safeImages[viewerIndex].image_url}
                alt={safeImages[viewerIndex].caption || itemLabel}
                className="max-h-[66dvh] w-auto max-w-full rounded-lg object-contain"
              />
              {safeImages.length > 1 && (
                <>
                  <button
                    type="button"
                    aria-label="Previous photo"
                    onClick={() =>
                      setViewerIndex((viewerIndex - 1 + safeImages.length) % safeImages.length)
                    }
                    className="absolute left-3 grid h-11 w-11 place-items-center rounded-full bg-white/90 text-slate-900 shadow-lg hover:bg-white"
                  >
                    <ChevronLeft className="h-5 w-5" aria-hidden="true" />
                  </button>
                  <button
                    type="button"
                    aria-label="Next photo"
                    onClick={() => setViewerIndex((viewerIndex + 1) % safeImages.length)}
                    className="absolute right-3 grid h-11 w-11 place-items-center rounded-full bg-white/90 text-slate-900 shadow-lg hover:bg-white"
                  >
                    <ChevronRight className="h-5 w-5" aria-hidden="true" />
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
