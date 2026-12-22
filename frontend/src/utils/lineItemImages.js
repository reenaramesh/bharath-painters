import api from "../api/client";

export const MAX_LINE_ITEM_PHOTOS = 3;

export async function compressImageForUpload(file, maxEdge = 1600, quality = 0.85) {
  if (!file || typeof window === "undefined") return file;
  try {
    const bitmap = await createImageBitmap(file);
    const scale = Math.min(1, maxEdge / Math.max(bitmap.width, bitmap.height));
    const targetW = Math.max(1, Math.round(bitmap.width * scale));
    const targetH = Math.max(1, Math.round(bitmap.height * scale));
    const canvas = document.createElement("canvas");
    canvas.width = targetW;
    canvas.height = targetH;
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      bitmap.close?.();
      return file;
    }
    ctx.drawImage(bitmap, 0, 0, targetW, targetH);
    bitmap.close?.();
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", quality));
    if (!blob) return file;
    const baseName = String(file.name || "photo").replace(/\.[^.]+$/, "");
    return new File([blob], `${baseName}.jpg`, { type: "image/jpeg" });
  } catch {
    return file;
  }
}

async function postImage(url, file, caption = "") {
  const prepared = await compressImageForUpload(file);
  const formData = new FormData();
  formData.append("image", prepared);
  if (caption) formData.append("caption", caption);
  const { data } = await api.post(url, formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export function uploadInspectionItemImage(itemId, file, caption = "") {
  return postImage(`/quotations/inspection-items/${itemId}/images/`, file, caption);
}

export function deleteInspectionItemImage(imageId) {
  return api.delete(`/quotations/inspection-images/${imageId}/`);
}

export function uploadStagedLineItemImage(file, caption = "") {
  return postImage("/quotations/item-images/upload/", file, caption);
}

export function uploadQuotationLineItemImage(itemId, file, caption = "") {
  return postImage(`/quotations/quotation-items/${itemId}/images/`, file, caption);
}

export function deleteQuotationLineItemImage(imageId) {
  return api.delete(`/quotations/quotation-item-images/${imageId}/`);
}
