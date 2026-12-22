import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, CheckCircle2, Send, Users } from "lucide-react";
import api from "../api/client";
import { groupQuotationItems } from "../utils/quotationHeadingGroups.js";
import { connectionCounterparty } from "../utils/subcontract";

const money = (value) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number(value || 0));

const TRADE_DOT_COLORS = {
  painting: "var(--bp-trade-painting, #ea580c)",
  cleaning: "var(--bp-trade-cleaning, #0891b2)",
  carpentry: "var(--bp-trade-carpentry, #a16207)",
  plumbing: "var(--bp-trade-plumbing, #2563eb)",
  electrical: "var(--bp-trade-electrical, #d97706)",
  "waterproofing & civil": "var(--bp-trade-waterproofing, #0d9488)",
  "basic repair": "var(--bp-trade-repair, #7c3aed)",
};

export default function QuotationTradeDispatchCard({ quotation }) {
  const [workOrders, setWorkOrders] = useState([]);
  const [connections, setConnections] = useState([]);
  const [openTrade, setOpenTrade] = useState("");
  const [selectedContractor, setSelectedContractor] = useState("");
  const [startDate, setStartDate] = useState("");
  const [materialMode, setMaterialMode] = useState("WITH_MATERIAL");
  const [dispatching, setDispatching] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const eligible = ["ACCEPTED", "SCHEDULED", "IN_PROGRESS"].includes(quotation?.status);

  useEffect(() => {
    if (!eligible || !quotation?.id) return undefined;
    let active = true;
    Promise.allSettled([
      api.get("/outsourcing/work-orders/"),
      api.get("/quotations/contractor-connections/", { params: { status: "CONNECTED" } }),
    ]).then(([woRes, connRes]) => {
      if (!active) return;
      if (woRes.status === "fulfilled") {
        const list = Array.isArray(woRes.value.data) ? woRes.value.data : woRes.value.data?.results || [];
        setWorkOrders(list.filter((wo) => Number(wo.quotation) === Number(quotation.id)));
      }
      if (connRes.status === "fulfilled") {
        const list = Array.isArray(connRes.value.data) ? connRes.value.data : connRes.value.data?.results || [];
        setConnections(list.filter((row) => row.can_send_work_order !== false));
      }
    });
    return () => {
      active = false;
    };
  }, [eligible, quotation?.id]);

  const tradeGroups = useMemo(() => {
    if (!quotation?.items?.length) return [];
    const includedItems = quotation.items.filter((item) => !item.is_optional || item.customer_selected !== false);
    return groupQuotationItems(includedItems, {}, quotation, "trade");
  }, [quotation]);

  const partnerOptions = useMemo(() => connections.map(connectionCounterparty), [connections]);

  if (!eligible || !tradeGroups.length) return null;

  const findExistingOrderForGroup = (entries) => {
    const ids = new Set(entries.map((entry) => Number(entry.item.id)));
    return workOrders.find((wo) =>
      (wo.scopes || []).some((scope) => ids.has(Number(scope.quotation_item))),
    );
  };

  const openDispatch = (heading) => {
    setOpenTrade(heading === openTrade ? "" : heading);
    setSelectedContractor(partnerOptions[0] ? String(partnerOptions[0].id) : "");
    setError("");
    setNotice("");
  };

  const submitDispatch = async (group) => {
    if (!selectedContractor) {
      setError("Choose a connected contractor partner.");
      return;
    }
    const itemIds = group.entries.map((entry) => entry.item.id).filter(Boolean);
    if (!itemIds.length) return;
    setDispatching(true);
    setError("");
    try {
      const propertyLabel = quotation.property_details?.name || quotation.property_name || "Property";
      const { data } = await api.post("/outsourcing/work-orders/", {
        quotation: quotation.id,
        receiving_contractor: Number(selectedContractor),
        project_title: `${propertyLabel} · ${group.heading}`,
        material_mode: materialMode,
        required_start_date: startDate || null,
        quotation_item_ids: itemIds,
        agreed_scope_summary: `${group.heading} scope (${itemIds.length} items) dispatched from ${quotation.quotation_number}.`,
      });
      setWorkOrders((current) => [data, ...current]);
      setOpenTrade("");
      setNotice(`Dispatched ${group.heading} (${data.reference}) to partner without sharing your customer pricing.`);
    } catch (err) {
      setError(err?.response?.data?.detail || Object.values(err?.response?.data || {}).flat().join(" ") || "Could not create work order.");
    } finally {
      setDispatching(false);
    }
  };

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-wide text-indigo-600">Trade Execution Dispatch</p>
          <h2 className="mt-1 text-lg font-bold bp-ui-section-heading">1-Click Trade Handoff to Partners</h2>
          <p className="mt-1 text-sm text-slate-600">
            Split approved scope by trade heading. Partners only see quantities and descriptions for their trade — your customer pricing stays private.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-semibold text-slate-700">
            {partnerOptions.length > 0
              ? `${partnerOptions.length} ${partnerOptions.length === 1 ? "partner" : "partners"} ready`
              : "No partners connected"}
          </span>
          <Link
            to={`/subcontract-work-orders?quotation=${quotation.id}`}
            className="inline-flex items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Users className="h-4 w-4" aria-hidden="true" />
            All Work Orders
          </Link>
        </div>
      </div>

      {notice && (
        <p role="status" className="mt-3 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-sm text-emerald-900">
          {notice}
        </p>
      )}
      {error && (
        <p role="alert" className="mt-3 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-700">
          {error}
        </p>
      )}

      <div className="mt-4 grid gap-3 md:grid-cols-2">
        {tradeGroups.map((group) => {
          const existing = findExistingOrderForGroup(group.entries);
          const isOpen = openTrade === group.heading;
          return (
            <div key={group.heading} className="rounded-2xl border border-slate-200 p-4">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="flex items-center gap-2 font-bold text-slate-950">
                    <span
                      className="inline-block h-2.5 w-2.5 shrink-0 rounded-full"
                      style={{ backgroundColor: TRADE_DOT_COLORS[group.heading.toLowerCase()] || "var(--bp-trade-other, #475569)" }}
                      aria-hidden="true"
                    />
                    {group.heading}
                  </h3>
                  <p className="mt-0.5 text-xs text-slate-500 tabular-nums">
                    {group.entries.length} {group.entries.length === 1 ? "item" : "items"} · Quote value {money(group.netTotal)}
                  </p>
                </div>
                {existing ? (
                  <Link
                    to={`/subcontract-work-orders/${existing.id}`}
                    className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800 hover:bg-emerald-100"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                    {existing.reference} · {existing.status}
                  </Link>
                ) : (
                  <button
                    type="button"
                    onClick={() => openDispatch(group.heading)}
                    className="inline-flex items-center gap-1 rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-800 hover:bg-indigo-100 bp-ui-action"
                  >
                    <Send className="h-3.5 w-3.5" aria-hidden="true" />
                    {isOpen ? "Cancel" : "Dispatch Trade"}
                  </button>
                )}
              </div>

              {isOpen && !existing && (
                <div className="mt-3 space-y-2.5 border-t border-slate-100 pt-3 text-sm">
                  {partnerOptions.length ? (
                    <>
                      <label className="block text-xs font-semibold text-slate-600">
                        Partner contractor
                        <select
                          value={selectedContractor}
                          onChange={(e) => setSelectedContractor(e.target.value)}
                          className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm bp-ui-control"
                        >
                          <option value="">Choose connected partner…</option>
                          {partnerOptions.map((partner) => (
                            <option key={partner.id} value={partner.id}>
                              {partner.company_name || partner.name || partner.mobile || `Contractor #${partner.id}`}
                            </option>
                          ))}
                        </select>
                      </label>
                      <div className="grid grid-cols-2 gap-2">
                        <label className="block text-xs font-semibold text-slate-600">
                          Start by (optional)
                          <input
                            type="date"
                            value={startDate}
                            onChange={(e) => setStartDate(e.target.value)}
                            className="mt-1 w-full rounded-xl border border-slate-300 px-2.5 py-1.5 text-xs bp-ui-control"
                          />
                        </label>
                        <label className="block text-xs font-semibold text-slate-600">
                          Material
                          <select
                            value={materialMode}
                            onChange={(e) => setMaterialMode(e.target.value)}
                            className="mt-1 w-full rounded-xl border border-slate-300 px-2.5 py-1.5 text-xs bp-ui-control"
                          >
                            <option value="WITH_MATERIAL">With material</option>
                            <option value="WITHOUT_MATERIAL">Labour only</option>
                          </select>
                        </label>
                      </div>
                      <button
                        type="button"
                        disabled={dispatching || !selectedContractor}
                        onClick={() => submitDispatch(group)}
                        className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-slate-950 px-3 py-2 text-xs font-semibold text-white disabled:opacity-60 bp-ui-action"
                      >
                        <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                        {dispatching ? "Creating work order…" : `Send ${group.heading} Scope (${group.entries.length} items)`}
                      </button>
                    </>
                  ) : (
                    <p className="text-xs text-slate-500">
                      No connected contractor partners yet. Connect with a trade partner in Contractor Network to dispatch work.
                    </p>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
