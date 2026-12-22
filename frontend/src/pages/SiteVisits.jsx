import useMobileView from "../hooks/useMobileView.js";
import { recentFirst } from "../utils/workspaceLists.js";
import "./mobile-workspace.css";
import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import useAuth from "../context/useAuth";
import { completeVisitHandoff, visitCompletionRequest, visitMeasurementPath, visitQuotationPath } from "../utils/salesHandoffs.js";
import { Camera, CalendarDays, MapPin, Phone, Plus, RefreshCw } from "lucide-react";
import api from "../api/client";
import { confirmAction } from "../utils/confirmAction.js";
import ContractorDialog from "../components/ContractorDialog";
import { Button, ErrorState, LoadingState, PageHeader } from "../components/ui";
import "./crm-pages.css";
import { siteVisitFollowups } from "../utils/siteVisitFollowups";
import { stageLabel } from "../utils/opportunityOptions";

const STATUS_STYLES = {
  SCHEDULED: "bg-blue-50 text-blue-700",
  COMPLETED: "bg-emerald-50 text-emerald-700",
  RESCHEDULED: "bg-amber-50 text-amber-700",
  CANCELLED: "bg-slate-100 text-slate-600",
  NO_SHOW: "bg-red-50 text-red-700",
};

const STATUS_OPTIONS = ["SCHEDULED", "COMPLETED", "RESCHEDULED", "CANCELLED", "NO_SHOW"];

const input =
  "rounded-xl border border-slate-300 px-3 py-2.5 text-sm outline-none focus:border-slate-900";

function todayISO() {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
}

export default function SiteVisits() {
  const mobile = useMobileView();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const requestedDate = params.get("date") || "";
  const { user } = useAuth();
  const [visits, setVisits] = useState(null);
  const [statusFilter, setStatusFilter] = useState("");
  const [dateFilter, setDateFilter] = useState(requestedDate);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState(null);
  const [showSchedule, setShowSchedule] = useState(() => Boolean(params.get("opportunity") || params.get("customer")));
  const selectedVisitShown = useRef(false);

  async function load() {
    setError("");
    try {
      const params = new URLSearchParams();
      if (statusFilter) params.set("status", statusFilter);
      if (dateFilter) params.set("date", dateFilter);
      const [{ data }, { data: tasks }] = await Promise.all([api.get(`/quotations/site-visits/?${params}`), api.get("/quotations/tasks/?completed=all")]);
      const followups = siteVisitFollowups(tasks.results || tasks, { status: statusFilter, date: dateFilter });
      setVisits([...(data.results || data), ...followups]);
    } catch (requestError) {
      setVisits([]);
      setError(
        requestError.response?.data?.detail || "Site visits could not be loaded.",
      );
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter, dateFilter]);

  async function updateStatus(visit, status, keepBusy = false) {
    if (!keepBusy && ["CANCELLED", "NO_SHOW"].includes(status)) {
      const ok = await confirmAction({
        question: `Mark this visit as ${status === "NO_SHOW" ? "Did Not Show" : "Cancelled"}?`,
        detail: `${visit.customer_name || visit.contact_person || "Visit"} · ${visit.scheduled_date}`,
      });
      if (!ok) return null;
    }
    setBusyId(visit.id);
    setError("");
    try {
      if (visit.followup_id) {
        await api.patch(`/quotations/tasks/${visit.followup_id}/`, { is_completed: status === "COMPLETED" });
        await load();
        return { ...visit, status };
      }
      const request = status === "COMPLETED" ? visitCompletionRequest(visit) : { url: `/quotations/site-visits/${visit.id}/`, payload: { status } };
      const { data } = await api.patch(request.url, request.payload);
      setVisits((current) =>
        (current || []).map((item) => (item.id === visit.id ? data : item)),
      );
      return data;
    } catch (requestError) {
      setError(
        requestError.response?.data?.detail || "Visit could not be updated.",
      );
    } finally {
      if (!keepBusy) setBusyId(null);
    }
  }

  async function handoff(visit, kind) {
    if (visit.status === "CANCELLED") return;
    setBusyId(visit.id);
    setError("");
    try {
      let destination = visitQuotationPath(visit);
      if (kind === "measurement") {
        if (!visit.property) return;
        const { data } = await api.get(`/quotations/properties/${visit.property}/measurement-records/`);
        destination = visitMeasurementPath(visit, data.results || data, user?.id);
      }
      await completeVisitHandoff(visit, destination, { complete: (item) => updateStatus(item, "COMPLETED", true), navigate });
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "The next step could not be opened. Please retry.");
    } finally {
      setBusyId(null);
    }
  }

  const groups = useMemo(() => {
    const all = visits || [];
    const today = todayISO();
    return {
      today: all.filter((v) => v.scheduled_date === today && !["COMPLETED", "CANCELLED"].includes(v.status)),
      upcoming: all.filter((v) => v.scheduled_date > today && !["COMPLETED", "CANCELLED"].includes(v.status)),
      overdue: all.filter((v) => v.scheduled_date < today && v.status === "SCHEDULED"),
      past: all.filter((v) => ["COMPLETED", "CANCELLED", "NO_SHOW"].includes(v.status) || (v.scheduled_date < today && v.status === "RESCHEDULED")),
    };
  }, [visits]);

  const [tab, setTab] = useState(() => requestedDate ? (requestedDate > todayISO() ? "upcoming" : requestedDate < todayISO() ? "overdue" : "today") : "today");
  useEffect(() => {
    if (visits === null || selectedVisitShown.current) return;
    selectedVisitShown.current = true;
    const selected = visits.find(visit => String(visit.followup_id) === params.get("followup"));
    if (selected && ["COMPLETED", "CANCELLED", "NO_SHOW"].includes(selected.status)) setTab("past");
  }, [visits, params]);
  const visible = mobile ? recentFirst(groups[tab] || []) : groups[tab] || [];

  return (
    <div className="space-y-6 crm-page crm-site-visits-page">
      <PageHeader eyebrow="Sales" title="Site Visits" description="Plan site visits and review upcoming, overdue and completed appointments." actions={<><Button variant="secondary" onClick={load} aria-label="Refresh site visits"><RefreshCw size={17} aria-hidden="true" />Refresh</Button><Button onClick={() => setShowSchedule(true)}><Plus size={17} aria-hidden="true" />Schedule Visit</Button></>} />

      {error && (
        <ErrorState message={error} onRetry={load} />
      )}

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3">
        <select
          aria-label="Filter site visits by status"
          value={statusFilter}
          onChange={(event) => setStatusFilter(event.target.value)}
          className={(input) + " bp-ui-control"}
        >
          <option value="">All statuses</option>
          {STATUS_OPTIONS.map((value) => (
            <option key={value} value={value}>
              {stageLabel(value)}
            </option>
          ))}
        </select>
        <input
          type="date"
          aria-label="Filter site visits by date"
          value={dateFilter}
          onChange={(event) => setDateFilter(event.target.value)}
          className={(input) + " bp-ui-control"}
        />
        {(statusFilter || dateFilter) && (
          <button
            onClick={() => {
              setStatusFilter("");
              setDateFilter("");
            }}
            className="text-sm font-semibold text-slate-500 underline bp-ui-action"
          >
            Clear
          </button>
        )}
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2">
        {[
          ["today", `Today (${groups.today.length})`],
          ["upcoming", `Upcoming (${groups.upcoming.length})`],
          ["overdue", `Overdue (${groups.overdue.length})`],
          ["past", `Completed / Past (${groups.past.length})`],
        ].map(([key, label]) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={(`rounded-full px-4 py-2 text-sm font-semibold ${tab === key
                ? "bg-slate-950 text-white"
                : "bg-white text-slate-600 ring-1 ring-slate-200"
              }`) + " bp-ui-action"}
          >
            {label}
          </button>
        ))}
      </div>

      {/* Visit list */}
      {visits === null ? (
        <LoadingState label="Loading site visits..." />
      ) : visible.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center">
          <p className="font-semibold text-slate-700">
            {tab === "today" && "No site visits scheduled for today."}
            {tab === "upcoming" && "No upcoming site visits."}
            {tab === "overdue" && "No overdue visits. Good job staying on top of things!"}
            {tab === "past" && "No completed visits yet."}
          </p>
          <button
            onClick={() => setShowSchedule(true)}
            className="mt-4 inline-flex items-center gap-2 rounded-xl bg-slate-950 px-5 py-2.5 text-sm font-semibold text-white bp-ui-action"
          >
            <Plus className="h-4 w-4" /> Schedule your first visit
          </button>
        </div>
      ) : (
        <div className="space-y-3">
          {visible.map((visit) => (
            <article
              key={visit.id}
              aria-current={String(visit.followup_id) === params.get("followup") ? "true" : undefined}
              className={`crm-visit-card flex flex-wrap items-start justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 ${String(visit.followup_id) === params.get("followup") ? "ring-2 ring-slate-900" : ""}`}
            >
              <div className="crm-visit-details min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-xs font-bold text-slate-500">
                    {visit.reference_no}
                  </span>
                  <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${STATUS_STYLES[visit.status] || "bg-slate-100"}`}>
                    {stageLabel(visit.status)}
                  </span>
                  {!visit.followup_id && (visit.inspection_item_count > 0 || visit.inspection_photo_count > 0) && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-bold text-indigo-700">
                      <Camera className="h-3 w-3" aria-hidden="true" />
                      {visit.inspection_item_count || 0} items · {visit.inspection_photo_count || 0} photos
                    </span>
                  )}
                </div>
                <h3 className="mt-1.5 font-bold text-slate-900">
                  {visit.opportunity_title}
                </h3>
                <p className="text-sm text-slate-500">
                  {visit.opportunity_reference} · {visit.customer_name} ·{" "}
                  {visit.customer_mobile}
                </p>
                <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-slate-600">
                  <span className="flex items-center gap-1.5">
                    <CalendarDays className="h-4 w-4" />
                    {visit.scheduled_date}
                    {visit.scheduled_time ? ` · ${String(visit.scheduled_time).slice(0, 5)}` : ""}
                  </span>
                  {visit.property_name && (
                    <span className="flex items-center gap-1.5">
                      <MapPin className="h-4 w-4" /> {visit.property_name}
                    </span>
                  )}
                  {visit.contact_person && <span>Contact: {visit.contact_person}</span>}
                </div>
                {visit.notes && (
                  <p className="mt-2 rounded-lg bg-slate-50 px-3 py-2 text-sm text-slate-600">
                    {visit.notes}
                  </p>
                )}
              </div>
              <div className="crm-visit-actions flex w-full flex-col items-stretch gap-2 sm:w-auto sm:items-end">
                <div className="flex gap-2">
                  {visit.customer_mobile && (
                    <a
                      href={`tel:${visit.customer_mobile}`}
                      className="flex items-center gap-1.5 rounded-xl border border-slate-300 px-3 py-2 text-sm font-semibold hover:border-slate-900"
                    >
                      <Phone className="h-4 w-4" /> Call
                    </a>
                  )}
                </div>
                {visit.status !== "CANCELLED" && (
                  <div className="flex flex-wrap justify-end gap-2">
                    {!visit.followup_id && (
                      <Button
                        variant="secondary"
                        disabled={busyId === visit.id}
                        onClick={() => navigate(`/site-visits/${visit.id}/inspect`)}
                      >
                        <Camera className="h-4 w-4" aria-hidden="true" />
                        {visit.inspection_item_count > 0 ? `Inspect (${visit.inspection_item_count})` : "Inspect & Photos"}
                      </Button>
                    )}
                    {visitQuotationPath(visit) && <Button variant="secondary" disabled={busyId === visit.id} onClick={() => handoff(visit, "quotation")}>{visit.status === "COMPLETED" ? "Create quotation" : "Complete & create quotation"}</Button>}
                    {visit.property && <Button variant="secondary" disabled={busyId === visit.id} onClick={() => handoff(visit, "measurement")}>{visit.status === "COMPLETED" ? "Open measurement" : "Complete & open measurement"}</Button>}
                  </div>
                )}
                {visit.status !== "COMPLETED" && visit.status !== "CANCELLED" && (
                  <select
                    disabled={busyId === visit.id}
                    aria-label={`Status for ${visit.customer_name || visit.contact_person || "site visit"}`}
                    value={visit.status}
                    onChange={(event) => updateStatus(visit, event.target.value)}
                    className={(`${input} disabled:opacity-50`) + " bp-ui-control"}
                  >
                    {(visit.followup_id ? ["SCHEDULED", "COMPLETED"] : STATUS_OPTIONS).map((value) => (
                      <option key={value} value={value}>
                        Mark: {value === "NO_SHOW" ? "Did Not Show" : stageLabel(value)}
                      </option>
                    ))}
                  </select>
                )}
              </div>
            </article>
          ))}
        </div>
      )}

      {showSchedule && (
        <ScheduleVisitModal
          initialOpportunity={params.get("opportunity") || ""}
          initialCustomer={params.get("customer") || ""}
          initialProperty={params.get("property") || ""}
          onClose={() => setShowSchedule(false)}
          onCreated={() => {
            setShowSchedule(false);
            load();
          }}
        />
      )}
    </div>
  );
}

function ScheduleVisitModal({ onClose, onCreated, initialOpportunity = "", initialCustomer = "", initialProperty = "" }) {
  const [opportunities, setOpportunities] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [properties, setProperties] = useState([]);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [mode, setMode] = useState(initialCustomer && !initialOpportunity ? "customer" : "opportunity");
  const [form, setForm] = useState({
    opportunity: initialOpportunity,
    customer: initialCustomer,
    property: initialProperty,
    scheduled_date: todayISO(),
    scheduled_time: "",
    contact_person: "",
    contact_mobile: "",
    notes: "",
  });

  useEffect(() => {
    api
      .get("/quotations/leads/?queue=active")
      .then(({ data }) => setOpportunities(data.results || data))
      .catch(() => { });
    api
      .get("/quotations/customers/?include_saved=1")
      .then(({ data }) => setCustomers((data.results || data).filter((c) => c.connection_status === "CONNECTED")))
      .catch(() => { });
  }, []);

  const selected = opportunities.find((o) => String(o.id) === String(form.opportunity));
  const activeCustomerId = mode === "opportunity" ? selected?.customer : form.customer;

  useEffect(() => {
    if (!activeCustomerId) {
      setProperties([]);
      return;
    }
    api
      .get(`/quotations/properties/?customer=${activeCustomerId}`)
      .then(({ data }) => setProperties(data.results || data))
      .catch(() => setProperties([]));
  }, [activeCustomerId]);

  async function submit(event) {
    event.preventDefault();
    if (mode === "opportunity" && !form.opportunity) {
      setError("Select an opportunity for this visit.");
      return;
    }
    if (mode === "customer" && !form.customer) {
      setError("Select a connected customer for this visit.");
      return;
    }
    setSaving(true);
    setError("");
    try {
      const payload = mode === "opportunity"
        ? {
            opportunity: form.opportunity,
            scheduled_date: form.scheduled_date,
            scheduled_time: form.scheduled_time || null,
            contact_person: form.contact_person,
            contact_mobile: form.contact_mobile,
            notes: form.notes,
          }
        : {
            customer: form.customer,
            property: form.property || null,
            scheduled_date: form.scheduled_date,
            scheduled_time: form.scheduled_time || null,
            contact_person: form.contact_person,
            contact_mobile: form.contact_mobile,
            notes: form.notes,
          };
      await api.post("/quotations/site-visits/", payload);
      onCreated();
    } catch (requestError) {
      setError(
        Object.values(requestError.response?.data || {})
          .flat()
          .join(" ") || "Visit could not be scheduled.",
      );
      setSaving(false);
    }
  }

  return (
    <ContractorDialog title="Schedule site visit" icon={CalendarDays} size="md" onClose={onClose}>
      <form onSubmit={submit}>
        {error && (
          <div role="alert" className="mt-3 rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>
        )}
        <div className="mt-4 space-y-3">
          <div className="grid grid-cols-2 gap-2 rounded-xl bg-slate-100 p-1">
            <button
              type="button"
              onClick={() => setMode("opportunity")}
              className={`min-h-[44px] rounded-lg px-3 py-2 text-xs font-bold ${mode === "opportunity" ? "bg-white text-slate-950 shadow-sm" : "text-slate-600"}`}
            >
              From Opportunity
            </button>
            <button
              type="button"
              onClick={() => setMode("customer")}
              className={`min-h-[44px] rounded-lg px-3 py-2 text-xs font-bold ${mode === "customer" ? "bg-white text-slate-950 shadow-sm" : "text-slate-600"}`}
            >
              Direct Customer / Property
            </button>
          </div>
          {mode === "opportunity" ? (
            <>
              <label className="block text-sm font-semibold">
                Opportunity *
                <select
                  required
                  value={form.opportunity}
                  onChange={(event) => setForm({ ...form, opportunity: event.target.value })}
                  className={(`mt-2 w-full ${input}`) + " bp-ui-control"}
                >
                  <option value="">Select an open opportunity</option>
                  {opportunities.map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.reference_no} · {item.title} · {item.customer_name}
                    </option>
                  ))}
                </select>
              </label>
              {selected && (
                <p className="rounded-lg bg-slate-50 px-3 py-2 text-sm text-slate-600">
                  Client: <strong>{selected.customer_name}</strong>
                  {selected.customer ? ` · ${selected.customer_mobile || ""}` : ""}
                </p>
              )}
            </>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block text-sm font-semibold">
                Customer *
                <select
                  required
                  value={form.customer}
                  onChange={(event) => setForm({ ...form, customer: event.target.value, property: "" })}
                  className={(`mt-2 w-full ${input}`) + " bp-ui-control"}
                >
                  <option value="">Select connected customer</option>
                  {customers.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name} · {c.mobile}
                    </option>
                  ))}
                </select>
              </label>
              <label className="block text-sm font-semibold">
                Property
                <select
                  value={form.property}
                  onChange={(event) => setForm({ ...form, property: event.target.value })}
                  className={(`mt-2 w-full ${input}`) + " bp-ui-control"}
                >
                  <option value="">Optional property</option>
                  {properties.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name || p.property_type}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          )}
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="block text-sm font-semibold">
              Visit date *
              <input
                required
                type="date"
                value={form.scheduled_date}
                onChange={(event) => setForm({ ...form, scheduled_date: event.target.value })}
                className={(`mt-2 w-full ${input}`) + " bp-ui-control"}
              />
            </label>
            <label className="block text-sm font-semibold">
              Time
              <input
                type="time"
                value={form.scheduled_time}
                onChange={(event) => setForm({ ...form, scheduled_time: event.target.value })}
                className={(`mt-2 w-full ${input}`) + " bp-ui-control"}
              />
            </label>
            <label className="block text-sm font-semibold">
              Contact person
              <input
                value={form.contact_person}
                onChange={(event) => setForm({ ...form, contact_person: event.target.value })}
                className={(`mt-2 w-full ${input}`) + " bp-ui-control"}
              />
            </label>
            <label className="block text-sm font-semibold">
              Contact mobile
              <input
                inputMode="numeric"
                value={form.contact_mobile}
                onChange={(event) => setForm({ ...form, contact_mobile: event.target.value })}
                className={(`mt-2 w-full ${input}`) + " bp-ui-control"}
              />
            </label>
          </div>
          <label className="block text-sm font-semibold">
            Notes
            <textarea
              rows="2"
              value={form.notes}
              onChange={(event) => setForm({ ...form, notes: event.target.value })}
              className="mt-2 w-full resize-none rounded-xl border border-slate-300 px-3 py-2.5 text-sm outline-none focus:border-slate-900 bp-ui-control"
            />
          </label>
        </div>
        <div className="mt-5 flex justify-end gap-2 border-t pt-4">
          <button type="button" onClick={onClose} className="rounded-xl border px-4 py-2.5 text-sm font-semibold bp-ui-action">
            Cancel
          </button>
          <button
            disabled={saving}
            className="rounded-xl bg-slate-950 px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50 bp-ui-action"
          >
            {saving ? "Scheduling..." : "Schedule visit"}
          </button>
        </div>
      </form>
    </ContractorDialog>
  );
}
