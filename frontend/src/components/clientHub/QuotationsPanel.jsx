import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Copy, ExternalLink, FileText, Pencil, Plus, Search, Trash2 } from "lucide-react";
import { formatHubINR, quotationStatusMeta } from "../../utils/clientHubHelpers.js";
import { Button, EmptyState, SectionCard, StatusBadge } from "../ui";

const BLANK_ITEM = { id: "", description: "", specification: "", unit: "sq.ft", quantity: 100, rate: 12 };
const BLANK_QUOTE = {
  id: null,
  quote_number: "",
  quote_name: "",
  quote_date: "",
  valid_until: "",
  status: "draft",
  customer_name: "",
  customer_phone: "",
  customer_email: "",
  locality: "",
  service: "House Painting",
  property_type: "",
  include_gst: false,
  gst_rate: 18,
  promo_discount: 0,
  promo_label: "",
  additional_discount: 0,
  additional_discount_label: "",
  revision_note: "",
  inquiry: "",
  items: [{ ...BLANK_ITEM, id: "item-1" }],
};

const fieldCls =
  "min-h-[38px] w-full rounded-lg border border-slate-300 bg-white px-2.5 text-sm text-slate-900 outline-none focus:border-[#0F2942]";

export function QuotationsPanel({
  quotations,
  filters,
  onFiltersChange,
  onSave,
  onDelete,
  onCopy,
  busy,
}) {
  const [editing, setEditing] = useState(null);
  const [viewing, setViewing] = useState(null);

  const rows = useMemo(() => quotations?.results || [], [quotations]);
  const totalValue = useMemo(
    () => rows.reduce((sum, q) => sum + Number(q.total || 0), 0),
    [rows],
  );

  const openNew = () => setEditing({ ...BLANK_QUOTE, items: [{ ...BLANK_ITEM, id: `item-${Date.now()}` }] });
  const openEdit = (row) =>
    setEditing({
      id: row.id,
      quote_number: row.quote_number || "",
      quote_name: row.quote_name || "",
      quote_date: row.quote_date || "",
      valid_until: row.valid_until || "",
      status: row.status || "draft",
      customer_name: row.customer_name || "",
      customer_phone: row.customer_phone || "",
      customer_email: row.customer_email || "",
      locality: row.locality || "",
      service: row.service || "",
      property_type: row.property_type || "",
      include_gst: Boolean(row.include_gst),
      gst_rate: Number(row.gst_rate ?? 18),
      promo_discount: Number(row.promo_discount || 0),
      promo_label: row.promo_label || "",
      additional_discount: Number(row.additional_discount || 0),
      additional_discount_label: row.additional_discount_label || "",
      revision_note: row.revision_note || "",
      inquiry: row.inquiry || "",
      items:
        Array.isArray(row.items) && row.items.length
          ? row.items.map((it, idx) => ({
              id: it.id || `item-${idx + 1}`,
              description: it.description || "",
              specification: it.specification || "",
              unit: it.unit || "sq.ft",
              quantity: Number(it.quantity || 0),
              rate: Number(it.rate || 0),
            }))
          : [{ ...BLANK_ITEM, id: "item-1" }],
    });

  const previewTotals = useMemo(() => {
    if (!editing) return { subtotal: 0, discount: 0, gst: 0, total: 0 };
    const subtotal = editing.items.reduce(
      (sum, it) => sum + Math.max(0, Number(it.quantity || 0)) * Math.max(0, Number(it.rate || 0)),
      0,
    );
    const discount = Math.min(
      subtotal,
      Math.max(0, Number(editing.promo_discount || 0)) + Math.max(0, Number(editing.additional_discount || 0)),
    );
    const taxable = Math.max(0, subtotal - discount);
    const gst = editing.include_gst ? taxable * (Number(editing.gst_rate || 18) / 100) : 0;
    return { subtotal, discount, gst, total: taxable + gst };
  }, [editing]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!editing) return;
    const payload = {
      quote_number: editing.quote_number.trim(),
      quote_name: editing.quote_name.trim(),
      quote_date: editing.quote_date || null,
      valid_until: editing.valid_until || null,
      status: editing.status,
      customer_name: editing.customer_name.trim(),
      customer_phone: editing.customer_phone.trim(),
      customer_email: editing.customer_email.trim(),
      locality: editing.locality.trim(),
      service: editing.service.trim(),
      property_type: editing.property_type.trim(),
      include_gst: editing.include_gst,
      gst_rate: Number(editing.gst_rate || 18),
      promo_discount: Math.max(0, Number(editing.promo_discount || 0)),
      promo_label: editing.promo_label.trim(),
      additional_discount: Math.max(0, Number(editing.additional_discount || 0)),
      additional_discount_label: editing.additional_discount_label.trim(),
      revision_note: editing.revision_note.trim(),
      inquiry: editing.inquiry || null,
      items: editing.items.map((it, idx) => ({
        id: it.id || `item-${idx + 1}`,
        description: it.description.trim(),
        specification: it.specification.trim(),
        unit: it.unit.trim() || "sq.ft",
        quantity: Math.max(0, Number(it.quantity || 0)),
        rate: Math.max(0, Number(it.rate || 0)),
      })),
    };
    const saved = await onSave(editing.id, payload);
    if (saved) setEditing(null);
  };

  const buildWhatsAppSummary = (q) => {
    const lines = [
      `Quotation: ${q.quote_number || q.external_id}`,
      q.customer_name ? `Client: ${q.customer_name}` : "",
      q.locality ? `Locality: ${q.locality}` : "",
      ...(q.items || []).map(
        (it, idx) =>
          `${idx + 1}. ${it.description} (${it.quantity} ${it.unit} × ₹${it.rate}) = ${formatHubINR(
            Number(it.quantity || 0) * Number(it.rate || 0),
          )}`,
      ),
      `Subtotal: ${formatHubINR(q.subtotal)}`,
      Number(q.discount_amount) > 0 ? `Discount: -${formatHubINR(q.discount_amount)}` : "",
      q.include_gst ? `GST (${q.gst_rate || 18}%): ${formatHubINR(q.gst_amount)}` : "",
      `Total: ${formatHubINR(q.total)}`,
    ];
    return lines.filter(Boolean).join("\n");
  };

  return (
    <SectionCard
      title={`Quotations (${quotations?.count || 0})`}
      action={
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 text-xs font-semibold tabular-nums text-slate-800">
            {formatHubINR(totalValue)}
          </span>
          <Link
            to="/quotations/quick"
            className="inline-flex min-h-[34px] items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 text-xs font-semibold text-slate-800 hover:bg-slate-50"
          >
            Quick Quote <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
          <Button type="button" onClick={openNew}>
            <Plus className="h-4 w-4" aria-hidden="true" />
            New Quotation
          </Button>
        </div>
      }
    >
      <div className="mb-3 flex flex-wrap gap-2">
        <label className="relative min-w-[200px] flex-1">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" aria-hidden="true" />
          <input
            type="search"
            aria-label="Search quotations"
            placeholder="Search quote no., client, phone, locality..."
            value={filters.q}
            onChange={(e) => onFiltersChange((f) => ({ ...f, q: e.target.value }))}
            className={`${fieldCls} pl-9`}
          />
        </label>
        <select
          aria-label="Filter quotation status"
          value={filters.status}
          onChange={(e) => onFiltersChange((f) => ({ ...f, status: e.target.value }))}
          className={`${fieldCls} sm:w-44`}
        >
          <option value="">All statuses</option>
          <option value="draft">Draft</option>
          <option value="sent">Sent</option>
          <option value="accepted">Accepted</option>
          <option value="revised">Revised</option>
          <option value="archived">Archived</option>
        </select>
      </div>

      {editing && (
        <form onSubmit={handleSubmit} className="mb-4 space-y-3 rounded-xl border border-slate-300 bg-slate-50 p-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-[#0F2942]">
              {editing.id ? `Edit ${editing.quote_number || "Quotation"}` : "New Connected-Site Quotation"}
            </h3>
            <button
              type="button"
              onClick={() => setEditing(null)}
              className="text-xs font-semibold text-slate-600 hover:underline"
            >
              Close
            </button>
          </div>
          <div className="grid gap-2.5 sm:grid-cols-3">
            <label className="text-xs font-semibold text-slate-700">
              Quote Number
              <input
                value={editing.quote_number}
                onChange={(e) => setEditing((s) => ({ ...s, quote_number: e.target.value }))}
                placeholder="HR-EST-..."
                className={`${fieldCls} mt-1`}
              />
            </label>
            <label className="text-xs font-semibold text-slate-700">
              Status
              <select
                value={editing.status}
                onChange={(e) => setEditing((s) => ({ ...s, status: e.target.value }))}
                className={`${fieldCls} mt-1`}
              >
                <option value="draft">Draft</option>
                <option value="sent">Sent</option>
                <option value="accepted">Accepted</option>
                <option value="revised">Revised</option>
                <option value="archived">Archived</option>
              </select>
            </label>
            <label className="text-xs font-semibold text-slate-700">
              Quote Date
              <input
                type="date"
                value={editing.quote_date}
                onChange={(e) => setEditing((s) => ({ ...s, quote_date: e.target.value }))}
                className={`${fieldCls} mt-1`}
              />
            </label>
            <label className="text-xs font-semibold text-slate-700">
              Customer Name
              <input
                value={editing.customer_name}
                onChange={(e) => setEditing((s) => ({ ...s, customer_name: e.target.value }))}
                className={`${fieldCls} mt-1`}
              />
            </label>
            <label className="text-xs font-semibold text-slate-700">
              Phone
              <input
                value={editing.customer_phone}
                onChange={(e) => setEditing((s) => ({ ...s, customer_phone: e.target.value }))}
                className={`${fieldCls} mt-1`}
              />
            </label>
            <label className="text-xs font-semibold text-slate-700">
              Locality
              <input
                value={editing.locality}
                onChange={(e) => setEditing((s) => ({ ...s, locality: e.target.value }))}
                className={`${fieldCls} mt-1`}
              />
            </label>
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-slate-800">Line Items</span>
              <button
                type="button"
                onClick={() =>
                  setEditing((s) => ({
                    ...s,
                    items: [...s.items, { ...BLANK_ITEM, id: `item-${Date.now()}` }],
                  }))
                }
                className="text-xs font-semibold text-[#0F766E] hover:underline"
              >
                + Add line item
              </button>
            </div>
            {editing.items.map((item, idx) => (
              <div key={item.id || idx} className="grid gap-2 rounded-lg border border-slate-200 bg-white p-2.5 sm:grid-cols-12">
                <input
                  required
                  placeholder="Description"
                  value={item.description}
                  onChange={(e) =>
                    setEditing((s) => ({
                      ...s,
                      items: s.items.map((row, i) => (i === idx ? { ...row, description: e.target.value } : row)),
                    }))
                  }
                  className={`${fieldCls} sm:col-span-5`}
                />
                <input
                  placeholder="Unit"
                  value={item.unit}
                  onChange={(e) =>
                    setEditing((s) => ({
                      ...s,
                      items: s.items.map((row, i) => (i === idx ? { ...row, unit: e.target.value } : row)),
                    }))
                  }
                  className={`${fieldCls} sm:col-span-2`}
                />
                <input
                  type="number"
                  inputMode="decimal"
                  min="0"
                  step="any"
                  placeholder="Qty"
                  value={item.quantity}
                  onChange={(e) =>
                    setEditing((s) => ({
                      ...s,
                      items: s.items.map((row, i) => (i === idx ? { ...row, quantity: e.target.value } : row)),
                    }))
                  }
                  className={`${fieldCls} sm:col-span-2`}
                />
                <input
                  type="number"
                  inputMode="decimal"
                  min="0"
                  step="any"
                  placeholder="Rate"
                  value={item.rate}
                  onChange={(e) =>
                    setEditing((s) => ({
                      ...s,
                      items: s.items.map((row, i) => (i === idx ? { ...row, rate: e.target.value } : row)),
                    }))
                  }
                  className={`${fieldCls} sm:col-span-2`}
                />
                <button
                  type="button"
                  disabled={editing.items.length <= 1}
                  aria-label={`Remove line ${idx + 1}`}
                  onClick={() =>
                    setEditing((s) => ({
                      ...s,
                      items: s.items.filter((_, i) => i !== idx),
                    }))
                  }
                  className="grid min-h-[38px] place-items-center rounded-lg border border-slate-200 text-red-600 disabled:opacity-40 sm:col-span-1"
                >
                  <Trash2 className="h-4 w-4" aria-hidden="true" />
                </button>
              </div>
            ))}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-3">
            <div className="flex flex-wrap items-center gap-3 text-xs">
              <label className="inline-flex items-center gap-1.5 font-semibold text-slate-700">
                <input
                  type="checkbox"
                  checked={editing.include_gst}
                  onChange={(e) => setEditing((s) => ({ ...s, include_gst: e.target.checked }))}
                />
                GST ({editing.gst_rate}%)
              </label>
              <label className="inline-flex items-center gap-1.5 font-semibold text-slate-700">
                Discount
                <input
                  type="number"
                  min="0"
                  step="any"
                  value={editing.promo_discount}
                  onChange={(e) => setEditing((s) => ({ ...s, promo_discount: e.target.value }))}
                  className="min-h-[34px] w-24 rounded-md border border-slate-300 bg-white px-2 text-xs"
                />
              </label>
            </div>
            <div className="flex flex-wrap items-center gap-3 text-xs tabular-nums">
              <span className="text-slate-600">Subtotal: {formatHubINR(previewTotals.subtotal)}</span>
              {previewTotals.gst > 0 && <span className="text-slate-600">GST: {formatHubINR(previewTotals.gst)}</span>}
              <strong className="text-sm text-[#0F2942]">Total: {formatHubINR(previewTotals.total)}</strong>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <Button type="submit" loading={busy} disabled={busy}>
              {editing.id ? "Save Quotation" : "Create Quotation"}
            </Button>
            <Button type="button" variant="secondary" onClick={() => setEditing(null)}>
              Cancel
            </Button>
          </div>
        </form>
      )}

      {!rows.length ? (
        <EmptyState title="No quotations yet" description="Create a quotation here or sync quotes from the connected website." />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[680px] text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-3 py-2">Quote</th>
                <th className="px-3 py-2">Client / Scope</th>
                <th className="px-3 py-2">Items</th>
                <th className="px-3 py-2">Total</th>
                <th className="px-3 py-2">Status</th>
                <th className="px-3 py-2 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((q) => {
                const meta = quotationStatusMeta(q.status);
                return (
                  <tr key={q.id} className="hover:bg-slate-50/60">
                    <td className="px-3 py-2.5">
                      <p className="font-mono text-xs font-bold text-[#0F2942]">
                        {q.quote_number || q.external_id.slice(0, 12)}
                      </p>
                      <p className="text-[11px] text-slate-500">
                        {q.quote_date || new Date(q.created_at).toLocaleDateString("en-IN")}
                      </p>
                    </td>
                    <td className="px-3 py-2.5">
                      <p className="font-semibold text-slate-900">
                        {q.customer_name || q.inquiry_name || "Website Client"}
                      </p>
                      <p className="text-xs text-slate-500">
                        {[q.service, q.locality, q.customer_phone].filter(Boolean).join(" · ") || "—"}
                      </p>
                    </td>
                    <td className="px-3 py-2.5 text-xs tabular-nums text-slate-700">
                      {(q.items || []).length} lines
                    </td>
                    <td className="px-3 py-2.5">
                      <p className="font-bold tabular-nums text-slate-900">{formatHubINR(q.total)}</p>
                      <p className="text-[11px] text-slate-500">{q.include_gst ? "Incl. GST" : "Non-GST"}</p>
                    </td>
                    <td className="px-3 py-2.5">
                      <StatusBadge status={q.status} label={meta.label} tone={meta.tone} />
                    </td>
                    <td className="px-3 py-2.5">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          type="button"
                          onClick={() => setViewing(q)}
                          className="inline-flex min-h-[30px] items-center gap-1 rounded-md border border-slate-200 px-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                        >
                          <FileText className="h-3.5 w-3.5" aria-hidden="true" /> View
                        </button>
                        <button
                          type="button"
                          onClick={() => openEdit(q)}
                          aria-label={`Edit ${q.quote_number}`}
                          className="grid h-8 w-8 place-items-center rounded-md border border-slate-200 text-slate-700 hover:bg-slate-50"
                        >
                          <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
                        </button>
                        <button
                          type="button"
                          onClick={() => onDelete(q)}
                          aria-label={`Delete ${q.quote_number}`}
                          className="grid h-8 w-8 place-items-center rounded-md border border-red-200 text-red-600 hover:bg-red-50"
                        >
                          <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {viewing && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={`Quotation ${viewing.quote_number}`}
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4"
          onClick={() => setViewing(null)}
        >
          <div
            className="flex max-h-[85vh] w-full max-w-2xl flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
              <div>
                <h3 className="text-sm font-bold text-[#0F2942]">{viewing.quote_number || viewing.external_id}</h3>
                <p className="text-xs text-slate-500">
                  {[viewing.customer_name || viewing.inquiry_name, viewing.locality, viewing.service].filter(Boolean).join(" · ")}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setViewing(null)}
                className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-semibold text-slate-700"
              >
                Close
              </button>
            </div>
            <div className="overflow-y-auto p-4">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 text-slate-500">
                  <tr>
                    <th className="py-2 pr-2">Description</th>
                    <th className="py-2 px-2">Qty</th>
                    <th className="py-2 px-2">Rate</th>
                    <th className="py-2 pl-2 text-right">Amount</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(viewing.items || []).map((it, idx) => (
                    <tr key={it.id || idx}>
                      <td className="py-2 pr-2">
                        <p className="font-semibold text-slate-900">{it.description}</p>
                        {it.specification && <p className="text-[11px] text-slate-500">{it.specification}</p>}
                      </td>
                      <td className="py-2 px-2 tabular-nums whitespace-nowrap">
                        {it.quantity} {it.unit}
                      </td>
                      <td className="py-2 px-2 tabular-nums whitespace-nowrap">{formatHubINR(it.rate)}</td>
                      <td className="py-2 pl-2 text-right font-semibold tabular-nums whitespace-nowrap">
                        {formatHubINR(it.amount ?? Number(it.quantity || 0) * Number(it.rate || 0))}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <div className="mt-3 space-y-1 border-t border-slate-200 pt-3 text-right text-xs tabular-nums">
                <p>Subtotal: <strong>{formatHubINR(viewing.subtotal)}</strong></p>
                {Number(viewing.discount_amount) > 0 && (
                  <p className="text-emerald-700">Discount: -{formatHubINR(viewing.discount_amount)}</p>
                )}
                {viewing.include_gst && <p>GST ({viewing.gst_rate || 18}%): {formatHubINR(viewing.gst_amount)}</p>}
                <p className="text-sm font-bold text-[#0F2942]">Total: {formatHubINR(viewing.total)}</p>
              </div>
            </div>
            <div className="flex flex-wrap justify-between gap-2 border-t border-slate-200 px-4 py-2.5">
              <div className="flex flex-wrap gap-2">
                <Button type="button" variant="secondary" onClick={() => onCopy(buildWhatsAppSummary(viewing), "Quotation summary")}>
                  <Copy className="h-3.5 w-3.5" aria-hidden="true" /> Copy summary
                </Button>
                {viewing.inquiry_customer_id && (
                  <Link
                    to={`/quotations/quick?customer=${viewing.inquiry_customer_id}`}
                    className="inline-flex min-h-[34px] items-center gap-1 rounded-lg bg-[#0F2942] px-3 text-xs font-semibold text-white"
                  >
                    Open in Quick Quote <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                  </Link>
                )}
              </div>
              {viewing.inquiry_lead_id && (
                <Link
                  to={`/opportunities/${viewing.inquiry_lead_id}`}
                  className="inline-flex min-h-[34px] items-center text-xs font-semibold text-[#0F766E] hover:underline"
                >
                  View linked lead
                </Link>
              )}
            </div>
          </div>
        </div>
      )}
    </SectionCard>
  );
}
