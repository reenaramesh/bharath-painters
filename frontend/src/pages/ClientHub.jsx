import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  ArrowRight,
  Ban,
  CheckCircle2,
  Copy,
  Globe,
  Images,
  Inbox,
  KeyRound,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
  Tag,
  Trash2,
  UserCheck,
  Users,
  Webhook,
} from "lucide-react";
import useAuth from "../context/useAuth";
import { confirmAction } from "../utils/confirmAction.js";
import {
  createApiKey,
  createListing,
  createWebhook,
  deleteListing,
  deleteWebhook,
  extractClientHubError,
  getPricingCatalog,
  getWorkspace,
  listApiKeys,
  listAuditLogs,
  listDirectoryUsers,
  listInquiries,
  listListings,
  listMembers,
  listWebhooks,
  listWorkspaces,
  markInquirySpam,
  promoteInquiry,
  revokeApiKey,
  savePricingCatalog,
  updateListing,
  upsertMember,
} from "../utils/clientHubApi.js";
import {
  Button,
  EmptyState,
  ErrorState,
  LoadingState,
  PageHeader,
  SectionCard,
  StatCard,
  StatusBadge,
} from "../components/ui";

const TABS = [
  { id: "overview", label: "Overview", icon: Globe },
  { id: "inquiries", label: "Enquiries", icon: Inbox },
  { id: "pricing", label: "Pricing", icon: Tag },
  { id: "listings", label: "Listings & Gallery", icon: Images },
  { id: "users", label: "Users", icon: Users },
  { id: "security", label: "Keys & Audit", icon: ShieldCheck },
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
};

const SOURCE_LABELS = {
  calculator: "Painting Calculator",
  google_ads_lp: "Google Ads",
  direct_whatsapp: "WhatsApp",
  quote_modal: "Quote Form",
  hero_form: "Hero Form",
  contact_form: "Contact Form",
  colour_studio: "Colour Studio",
  nippon_studio: "Nippon Studio",
  site_inspection: "Site Inspection",
  tolet_visit: "Listing Visit",
  tolet_requirement: "Rental Request",
  property_management: "Property Management",
  community_member: "Community Member",
  manual: "Manual Entry",
};

const sourceLabel = (src) => SOURCE_LABELS[src] || String(src || "website").replaceAll("_", " ");
const controlCls =
  "min-h-[44px] rounded-xl border border-slate-300 bg-white px-3.5 text-base sm:text-sm text-slate-900 outline-none focus:border-[#EA580C]";

export default function ClientHub() {
  const { slug: routeSlug } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const isAdmin = user?.role === "ADMIN" || Boolean(user?.is_superuser);

  const [workspaces, setWorkspaces] = useState([]);
  const [workspace, setWorkspace] = useState(null);
  const [tab, setTab] = useState("overview");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  // Overview / Enquiries
  const [inquiries, setInquiries] = useState({ results: [], count: 0 });
  const [inqFilters, setInqFilters] = useState({ q: "", promotion_status: "", source: "" });
  const [promoteRow, setPromoteRow] = useState(null);
  const [promoteMobile, setPromoteMobile] = useState("");
  const [busyId, setBusyId] = useState(null);

  // Pricing
  const [pricingText, setPricingText] = useState("{}");
  const [pricingRev, setPricingRev] = useState(0);
  const [pricingConflict, setPricingConflict] = useState(false);
  const [pricingBusy, setPricingBusy] = useState(false);

  // Listings
  const [listings, setListings] = useState({ results: [], count: 0 });
  const [listFilters, setListFilters] = useState({ q: "", listing_type: "", status: "" });
  const [editingListing, setEditingListing] = useState(null);
  const [listingBusy, setListingBusy] = useState(false);

  // Directory users
  const [dirUsers, setDirUsers] = useState({ results: [], count: 0 });
  const [userSearch, setUserSearch] = useState("");

  // Security / Audit
  const [apiKeys, setApiKeys] = useState([]);
  const [webhooks, setWebhooks] = useState([]);
  const [members, setMembers] = useState([]);
  const [auditLogs, setAuditLogs] = useState({ results: [], count: 0 });
  const [newKeyName, setNewKeyName] = useState("");
  const [issuedSecret, setIssuedSecret] = useState(null);
  const [newWebhookUrl, setNewWebhookUrl] = useState("");
  const [memberUserId, setMemberUserId] = useState("");
  const [memberRole, setMemberRole] = useState("VIEWER");

  const activeSlug = routeSlug || workspace?.slug || workspaces[0]?.slug || "";

  const loadWorkspacesList = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const list = await listWorkspaces();
      const rows = Array.isArray(list) ? list : list?.results || [];
      setWorkspaces(rows);
      const chosen = routeSlug
        ? rows.find((item) => item.slug === routeSlug)?.slug || routeSlug
        : rows[0]?.slug || "";
      if (chosen) {
        const detail = await getWorkspace(chosen);
        setWorkspace(detail);
        if (!routeSlug) navigate(`/connected-sites/${encodeURIComponent(chosen)}`, { replace: true });
      } else {
        setWorkspace(null);
      }
    } catch (err) {
      setError(extractClientHubError(err, "Connected sites could not be loaded."));
    } finally {
      setLoading(false);
    }
  }, [routeSlug, navigate]);

  useEffect(() => {
    loadWorkspacesList();
  }, [loadWorkspacesList]);

  const loadInquiriesData = useCallback(
    async (slug, filters) => {
      if (!slug) return;
      const data = await listInquiries(slug, { ...filters, page_size: 50 });
      setInquiries(Array.isArray(data) ? { results: data, count: data.length } : data);
    },
    [],
  );

  const loadPricingData = useCallback(async (slug) => {
    if (!slug) return;
    const data = await getPricingCatalog(slug);
    setPricingText(JSON.stringify(data.catalog || {}, null, 2));
    setPricingRev(Number(data.revision || 0));
    setPricingConflict(false);
  }, []);

  const loadListingsData = useCallback(async (slug, filters) => {
    if (!slug) return;
    const data = await listListings(slug, { ...filters, page_size: 50 });
    setListings(Array.isArray(data) ? { results: data, count: data.length } : data);
  }, []);

  const loadUsersData = useCallback(async (slug, q) => {
    if (!slug) return;
    const data = await listDirectoryUsers(slug, { q, page_size: 50 });
    setDirUsers(Array.isArray(data) ? { results: data, count: data.length } : data);
  }, []);

  const loadSecurityData = useCallback(
    async (slug) => {
      if (!slug) return;
      const logs = await listAuditLogs(slug, { page_size: 25 });
      setAuditLogs(Array.isArray(logs) ? { results: logs, count: logs.length } : logs);
      if (isAdmin) {
        const [keys, hooks, mems] = await Promise.all([
          listApiKeys(slug),
          listWebhooks(slug),
          listMembers(slug),
        ]);
        setApiKeys(Array.isArray(keys) ? keys : []);
        setWebhooks(Array.isArray(hooks) ? hooks : []);
        setMembers(Array.isArray(mems) ? mems : []);
      }
    },
    [isAdmin],
  );

  useEffect(() => {
    if (!workspace?.slug) return;
    let active = true;
    const run = async () => {
      setError("");
      try {
        if (tab === "overview" || tab === "inquiries") await loadInquiriesData(workspace.slug, inqFilters);
        else if (tab === "pricing") await loadPricingData(workspace.slug);
        else if (tab === "listings") await loadListingsData(workspace.slug, listFilters);
        else if (tab === "users") await loadUsersData(workspace.slug, userSearch);
        else if (tab === "security") await loadSecurityData(workspace.slug);
      } catch (err) {
        if (active) setError(extractClientHubError(err, "Could not load workspace section."));
      }
    };
    run();
    return () => {
      active = false;
    };
  }, [
    workspace?.slug,
    tab,
    inqFilters,
    listFilters,
    userSearch,
    loadInquiriesData,
    loadPricingData,
    loadListingsData,
    loadUsersData,
    loadSecurityData,
  ]);

  const sourceBreakdown = useMemo(() => {
    const counts = new Map();
    for (const row of inquiries.results || []) {
      const key = row.source || "website";
      counts.set(key, (counts.get(key) || 0) + 1);
    }
    return [...counts.entries()].sort((a, b) => b[1] - a[1]);
  }, [inquiries.results]);

  const refreshWorkspace = async () => {
    if (!activeSlug) return loadWorkspacesList();
    setError("");
    setNotice("");
    try {
      const detail = await getWorkspace(activeSlug);
      setWorkspace(detail);
      if (tab === "overview" || tab === "inquiries") await loadInquiriesData(activeSlug, inqFilters);
      if (tab === "pricing") await loadPricingData(activeSlug);
      if (tab === "listings") await loadListingsData(activeSlug, listFilters);
      if (tab === "users") await loadUsersData(activeSlug, userSearch);
      if (tab === "security") await loadSecurityData(activeSlug);
      setNotice("Workspace refreshed.");
    } catch (err) {
      setError(extractClientHubError(err, "Could not refresh workspace."));
    }
  };

  const handlePromote = async (row, mobileOverride = "") => {
    setBusyId(row.id);
    setError("");
    setNotice("");
    try {
      const payload = mobileOverride ? { mobile: mobileOverride } : {};
      const updated = await promoteInquiry(workspace.slug, row.id, payload);
      setPromoteRow(null);
      setPromoteMobile("");
      setNotice(
        updated.promotion_status === "PROMOTED"
          ? "Enquiry promoted into Bharath CRM lead."
          : `Status updated: ${updated.promotion_error || updated.promotion_status}`,
      );
      await loadInquiriesData(workspace.slug, inqFilters);
      setWorkspace(await getWorkspace(workspace.slug));
    } catch (err) {
      setError(extractClientHubError(err, "Could not promote enquiry."));
    } finally {
      setBusyId(null);
    }
  };

  const handleSpam = async (row) => {
    if (!(await confirmAction({ question: "Mark this enquiry as spam?", detail: row.name || row.phone || row.external_id }))) return;
    setBusyId(row.id);
    setError("");
    try {
      await markInquirySpam(workspace.slug, row.id);
      await loadInquiriesData(workspace.slug, inqFilters);
      setNotice("Marked as spam.");
    } catch (err) {
      setError(extractClientHubError(err, "Could not update enquiry."));
    } finally {
      setBusyId(null);
    }
  };

  const handleSavePricing = async (event) => {
    event.preventDefault();
    setError("");
    setNotice("");
    setPricingConflict(false);
    let parsed;
    try {
      parsed = JSON.parse(pricingText);
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        throw new Error("Catalog JSON must be an object.");
      }
    } catch (err) {
      setError(err.message || "Enter valid JSON before saving.");
      return;
    }
    setPricingBusy(true);
    try {
      const saved = await savePricingCatalog(workspace.slug, parsed, pricingRev);
      setPricingRev(Number(saved.revision || pricingRev + 1));
      setPricingText(JSON.stringify(saved.catalog || parsed, null, 2));
      setNotice(`Pricing catalog saved (v${saved.revision}).`);
    } catch (err) {
      if (err?.response?.status === 409) setPricingConflict(true);
      setError(extractClientHubError(err, "Could not save pricing catalog."));
    } finally {
      setPricingBusy(false);
    }
  };

  const openEditListing = (row = null) => {
    if (!row) {
      setEditingListing({ ...EMPTY_LISTING });
      return;
    }
    setEditingListing({
      id: row.id,
      listing_type: row.listing_type || "PROPERTY_LISTING",
      external_id: row.external_id || "",
      slug: row.slug || "",
      title: row.title || "",
      status: row.status || "draft",
      locality: row.locality || "",
      category: row.category || "",
      mediaText: (row.media_urls || []).join("\n"),
      attributesText: JSON.stringify(row.attributes || {}, null, 2),
      internal_evidence: row.internal_evidence || "",
    });
  };

  const handleSaveListing = async (event) => {
    event.preventDefault();
    if (!editingListing) return;
    setError("");
    setNotice("");
    let attrs;
    try {
      attrs = JSON.parse(editingListing.attributesText || "{}");
      if (!attrs || typeof attrs !== "object" || Array.isArray(attrs)) throw new Error();
    } catch {
      setError("Attributes must be a valid JSON object.");
      return;
    }
    const payload = {
      listing_type: editingListing.listing_type,
      external_id: editingListing.external_id.trim(),
      slug: editingListing.slug.trim(),
      title: editingListing.title.trim(),
      status: editingListing.status,
      locality: editingListing.locality.trim(),
      category: editingListing.category.trim(),
      media_urls: editingListing.mediaText.split(/\r?\n/).map((line) => line.trim()).filter(Boolean),
      attributes: attrs,
      internal_evidence: editingListing.internal_evidence,
    };
    setListingBusy(true);
    try {
      if (editingListing.id) {
        await updateListing(workspace.slug, editingListing.id, payload);
        setNotice("Listing updated.");
      } else {
        await createListing(workspace.slug, payload);
        setNotice("Listing created.");
      }
      setEditingListing(null);
      await loadListingsData(workspace.slug, listFilters);
      setWorkspace(await getWorkspace(workspace.slug));
    } catch (err) {
      setError(extractClientHubError(err, "Could not save listing."));
    } finally {
      setListingBusy(false);
    }
  };

  const handleDeleteListing = async (row) => {
    if (!(await confirmAction({ question: "Delete this listing?", detail: row.title }))) return;
    setError("");
    try {
      await deleteListing(workspace.slug, row.id);
      await loadListingsData(workspace.slug, listFilters);
      setWorkspace(await getWorkspace(workspace.slug));
      setNotice("Listing deleted.");
    } catch (err) {
      setError(extractClientHubError(err, "Could not delete listing."));
    }
  };

  const handleCreateKey = async (event) => {
    event.preventDefault();
    if (!newKeyName.trim()) return;
    setError("");
    setIssuedSecret(null);
    try {
      const created = await createApiKey(workspace.slug, { name: newKeyName.trim() });
      setIssuedSecret({ api_key: created.api_key, hmac_secret: created.hmac_secret, prefix: created.key_prefix });
      setNewKeyName("");
      await loadSecurityData(workspace.slug);
    } catch (err) {
      setError(extractClientHubError(err, "Could not issue API key."));
    }
  };

  const handleRevokeKey = async (key) => {
    if (!(await confirmAction({ question: "Revoke this API key immediately?", detail: `${key.name} (${key.key_prefix})` }))) return;
    setError("");
    try {
      await revokeApiKey(workspace.slug, key.id);
      await loadSecurityData(workspace.slug);
      setNotice("API key revoked.");
    } catch (err) {
      setError(extractClientHubError(err, "Could not revoke API key."));
    }
  };

  const handleAddWebhook = async (event) => {
    event.preventDefault();
    if (!newWebhookUrl.trim()) return;
    setError("");
    try {
      await createWebhook(workspace.slug, { url: newWebhookUrl.trim() });
      setNewWebhookUrl("");
      await loadSecurityData(workspace.slug);
      setNotice("Webhook endpoint added.");
    } catch (err) {
      setError(extractClientHubError(err, "Could not add webhook."));
    }
  };

  const handleDeleteWebhook = async (hook) => {
    if (!(await confirmAction({ question: "Remove this webhook endpoint?", detail: hook.url }))) return;
    setError("");
    try {
      await deleteWebhook(workspace.slug, hook.id);
      await loadSecurityData(workspace.slug);
    } catch (err) {
      setError(extractClientHubError(err, "Could not remove webhook."));
    }
  };

  const handleSaveMember = async (event) => {
    event.preventDefault();
    if (!memberUserId.trim()) return;
    setError("");
    try {
      await upsertMember(workspace.slug, { user: Number(memberUserId.trim()), role: memberRole });
      setMemberUserId("");
      await loadSecurityData(workspace.slug);
      setNotice("Member role updated.");
    } catch (err) {
      setError(extractClientHubError(err, "Could not update member."));
    }
  };

  const copyText = async (val, label) => {
    try {
      await navigator.clipboard.writeText(val);
      setNotice(`${label} copied.`);
    } catch {
      setError("Copy failed. Select and copy the value manually.");
    }
  };

  if (loading) return <LoadingState label="Loading connected websites..." />;
  if (!workspace && !error) {
    return (
      <div className="space-y-4">
        <PageHeader
          eyebrow="Connected Brand CRM"
          title="Connected Sites"
          description="Connect brand websites such as HomeRefix to manage enquiries, pricing, listings, and directory users inside Bharath Apps."
        />
        <EmptyState
          title="No connected websites yet"
          description={
            isAdmin
              ? "Run bootstrap_client_workspace on the server to provision HomeRefix or another brand workspace."
              : "Ask an administrator to connect a brand website to your account."
          }
        />
      </div>
    );
  }
  if (!workspace && error) return <ErrorState message={error} onRetry={loadWorkspacesList} />;

  const counts = workspace?.counts || {};

  return (
    <div className="space-y-5 pb-12">
      <PageHeader
        eyebrow="Connected Brand CRM"
        title={workspace.name}
        description={
          workspace.public_domain
            ? `${workspace.public_domain} · Owner: ${workspace.owner_contractor_name || "Assigned team"}`
            : `Slug: ${workspace.slug} · Owner: ${workspace.owner_contractor_name || "Assigned team"}`
        }
        actions={
          <div className="flex flex-wrap items-center gap-2">
            {workspaces.length > 1 && (
              <select
                aria-label="Switch connected website"
                value={workspace.slug}
                onChange={(e) => navigate(`/connected-sites/${encodeURIComponent(e.target.value)}`)}
                className={controlCls}
              >
                {workspaces.map((item) => (
                  <option key={item.slug} value={item.slug}>
                    {item.name}
                  </option>
                ))}
              </select>
            )}
            <Button type="button" variant="secondary" onClick={refreshWorkspace}>
              <RefreshCw className="h-4 w-4" aria-hidden="true" />
              Refresh
            </Button>
          </div>
        }
      />

      {error && (
        <p role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </p>
      )}
      {notice && (
        <p role="status" className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800">
          {notice}
        </p>
      )}

      {/* Section tabs */}
      <nav aria-label="Connected website sections" className="flex gap-2 overflow-x-auto pb-1">
        {TABS.map(({ id, label, icon: Icon }) => {
          const active = tab === id;
          return (
            <button
              key={id}
              type="button"
              onClick={() => setTab(id)}
              aria-current={active ? "page" : undefined}
              className={`inline-flex min-h-[44px] shrink-0 items-center gap-2 rounded-xl border px-3.5 text-sm font-semibold transition-colors ${
                active
                  ? "border-[#EA580C] bg-[#EA580C] text-white"
                  : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              <Icon className="h-4 w-4" aria-hidden="true" />
              <span>{label}</span>
            </button>
          );
        })}
      </nav>

      {/* 1. Overview & Channels */}
      {tab === "overview" && (
        <div className="space-y-5">
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <StatCard icon={Inbox} label="Website Enquiries" value={counts.inquiries || 0} hint={`${counts.staged_inquiries || 0} awaiting mobile`} tone="brand" />
            <StatCard icon={Images} label="Published Listings" value={counts.published_listings || 0} hint={`${counts.listings || 0} total items`} tone="info" />
            <StatCard icon={Users} label="Directory Users" value={counts.users || 0} hint="Contact profiles synced" tone="success" />
            <StatCard icon={KeyRound} label="Active API Keys" value={counts.api_keys || 0} hint="Server-to-server HMAC" tone="warning" />
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <SectionCard title="Enquiry Sources" description="Recent submissions grouped by channel.">
              {!sourceBreakdown.length ? (
                <p className="text-sm text-slate-500">No enquiries recorded yet.</p>
              ) : (
                <ul className="space-y-2.5">
                  {sourceBreakdown.map(([src, count]) => {
                    const max = sourceBreakdown[0][1] || 1;
                    const pct = Math.round((count / max) * 100);
                    return (
                      <li key={src} className="space-y-1">
                        <div className="flex items-center justify-between text-sm">
                          <span className="font-semibold text-slate-800">{sourceLabel(src)}</span>
                          <span className="font-bold tabular-nums text-slate-900">{count}</span>
                        </div>
                        <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                          <div className="h-full rounded-full bg-[#EA580C]" style={{ width: `${pct}%` }} />
                        </div>
                      </li>
                    );
                  })}
                </ul>
              )}
            </SectionCard>

            <SectionCard title="CRM & Property Workflows" description="Move website enquiries straight into Bharath operations.">
              <div className="grid gap-2.5 sm:grid-cols-2">
                {[
                  { to: "/opportunities", label: "Open CRM Leads", hint: "Follow up & convert" },
                  { to: "/site-visits", label: "Site Visits & Inspections", hint: "Log multi-trade findings" },
                  { to: "/property-management", label: "Inspection Dashboard", hint: "Trade & cost split data" },
                  { to: "/properties", label: "Properties & Rooms", hint: "Measurements & PDFs" },
                ].map((item) => (
                  <Link
                    key={item.to}
                    to={item.to}
                    className="flex min-h-[60px] items-center justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 hover:border-[#EA580C] hover:bg-orange-50/40"
                  >
                    <span>
                      <span className="block text-sm font-bold text-slate-900">{item.label}</span>
                      <span className="block text-xs text-slate-600">{item.hint}</span>
                    </span>
                    <ArrowRight className="h-4 w-4 shrink-0 text-[#EA580C]" aria-hidden="true" />
                  </Link>
                ))}
              </div>
            </SectionCard>
          </div>
        </div>
      )}

      {/* 2. Enquiries & Leads */}
      {tab === "inquiries" && (
        <SectionCard
          title={`Enquiries & Leads (${inquiries.count || 0})`}
          description="Review incoming form and calculator submissions, promote staged leads, or mark spam."
        >
          <div className="mb-4 flex flex-wrap gap-2">
            <label className="relative flex-1 min-w-[200px]">
              <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" aria-hidden="true" />
              <input
                type="search"
                aria-label="Search enquiries"
                placeholder="Search name, phone, locality, service..."
                value={inqFilters.q}
                onChange={(e) => setInqFilters((f) => ({ ...f, q: e.target.value }))}
                className={`${controlCls} w-full pl-9`}
              />
            </label>
            <select
              aria-label="Filter by promotion status"
              value={inqFilters.promotion_status}
              onChange={(e) => setInqFilters((f) => ({ ...f, promotion_status: e.target.value }))}
              className={controlCls}
            >
              <option value="">All statuses</option>
              <option value="PROMOTED">Promoted</option>
              <option value="STAGED">Staged</option>
              <option value="ERROR">Needs Review</option>
              <option value="SPAM">Spam</option>
            </select>
            <select
              aria-label="Filter by source"
              value={inqFilters.source}
              onChange={(e) => setInqFilters((f) => ({ ...f, source: e.target.value }))}
              className={controlCls}
            >
              <option value="">All sources</option>
              {Object.entries(SOURCE_LABELS).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </div>

          {promoteRow && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                handlePromote(promoteRow, promoteMobile.trim());
              }}
              className="mb-4 flex flex-wrap items-end gap-2 rounded-xl border border-orange-200 bg-orange-50/60 p-3.5"
            >
              <label className="flex-1 min-w-[200px] text-xs font-bold text-slate-800">
                Add mobile number to promote {promoteRow.name || promoteRow.email}
                <input
                  type="tel"
                  required
                  value={promoteMobile}
                  onChange={(e) => setPromoteMobile(e.target.value)}
                  placeholder="+9198XXXXXXXX"
                  className={`${controlCls} mt-1 w-full`}
                />
              </label>
              <Button type="submit" disabled={busyId === promoteRow.id}>
                Promote Now
              </Button>
              <Button type="button" variant="secondary" onClick={() => setPromoteRow(null)}>
                Cancel
              </Button>
            </form>
          )}

          {!inquiries.results?.length ? (
            <EmptyState title="No matching enquiries" description="Adjust filters or submit a new website enquiry." />
          ) : (
            <div className="space-y-2.5">
              {inquiries.results.map((row) => (
                <article key={row.id} className="rounded-xl border border-slate-200 bg-white p-3.5 space-y-2">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="min-w-0 space-y-0.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="text-sm font-bold text-slate-950">{row.name || row.email || "Website Enquiry"}</h3>
                        <StatusBadge
                          status={row.promotion_status}
                          tone={
                            row.promotion_status === "PROMOTED"
                              ? "success"
                              : row.promotion_status === "ERROR" || row.promotion_status === "SPAM"
                                ? "danger"
                                : "warning"
                          }
                        />
                        <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                          {sourceLabel(row.source)}
                        </span>
                      </div>
                      <p className="text-xs text-slate-600">
                        {[row.phone, row.email, row.locality, row.service].filter(Boolean).join(" · ") || "No contact summary"}
                      </p>
                      {row.promotion_error && (
                        <p className="text-xs font-medium text-red-700">{row.promotion_error}</p>
                      )}
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      {row.lead ? (
                        <Link
                          to={`/opportunities/${row.lead}`}
                          className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl bg-[#0F172A] px-3 text-xs font-bold text-white"
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                          <span>{row.lead_reference || "Open Lead"}</span>
                        </Link>
                      ) : row.promotion_status !== "SPAM" ? (
                        <button
                          type="button"
                          disabled={busyId === row.id}
                          onClick={() =>
                            row.normalized_phone
                              ? handlePromote(row)
                              : (setPromoteRow(row), setPromoteMobile(""))
                          }
                          className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl bg-[#EA580C] px-3 text-xs font-bold text-white disabled:opacity-50"
                        >
                          <UserCheck className="h-3.5 w-3.5" aria-hidden="true" />
                          <span>Promote to Lead</span>
                        </button>
                      ) : null}
                      {row.promotion_status !== "SPAM" && !row.lead && (
                        <button
                          type="button"
                          disabled={busyId === row.id}
                          onClick={() => handleSpam(row)}
                          className="inline-flex min-h-[40px] items-center gap-1 rounded-xl border border-slate-200 px-3 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                        >
                          <Ban className="h-3.5 w-3.5" aria-hidden="true" />
                          <span>Spam</span>
                        </button>
                      )}
                    </div>
                  </div>
                </article>
              ))}
            </div>
          )}
        </SectionCard>
      )}

      {/* 3. Calculator Pricing */}
      {tab === "pricing" && (
        <SectionCard
          title="Calculator Pricing Catalog"
          description="Edit pricing JSON synchronized to the website calculator. Saving requires the latest revision to prevent overwriting concurrent updates."
          action={
            <div className="flex items-center gap-2">
              <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-slate-800">
                Revision v{pricingRev}
              </span>
              <Button type="button" variant="secondary" onClick={() => loadPricingData(workspace.slug)}>
                <RefreshCw className="h-4 w-4" aria-hidden="true" />
                Reload latest
              </Button>
            </div>
          }
        >
          {pricingConflict && (
            <div role="alert" className="mb-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
              <span>Another user saved a newer pricing version. Reload latest before saving again.</span>
              <Button type="button" variant="secondary" onClick={() => loadPricingData(workspace.slug)}>
                Reload latest
              </Button>
            </div>
          )}
          <form onSubmit={handleSavePricing} className="space-y-3">
            <textarea
              aria-label="Pricing catalog JSON"
              value={pricingText}
              onChange={(e) => setPricingText(e.target.value)}
              rows={16}
              spellCheck={false}
              className="w-full rounded-xl border border-slate-300 bg-slate-950 p-4 font-mono text-xs text-slate-100 outline-none focus:border-[#EA580C]"
            />
            <div className="flex justify-end">
              <Button type="submit" loading={pricingBusy} disabled={pricingBusy}>
                Save Pricing Catalog (v{pricingRev})
              </Button>
            </div>
          </form>
        </SectionCard>
      )}

      {/* 4. Listings & Gallery */}
      {tab === "listings" && (
        <SectionCard
          title={`Listings & Gallery (${listings.count || 0})`}
          description="Manage published property listings and project gallery items synced back to the website."
          action={
            <Button type="button" onClick={() => openEditListing(null)}>
              <Plus className="h-4 w-4" aria-hidden="true" />
              Add Item
            </Button>
          }
        >
          <div className="mb-4 flex flex-wrap gap-2">
            <input
              type="search"
              aria-label="Search listings"
              placeholder="Search title, locality, slug..."
              value={listFilters.q}
              onChange={(e) => setListFilters((f) => ({ ...f, q: e.target.value }))}
              className={`${controlCls} flex-1 min-w-[180px]`}
            />
            <select
              aria-label="Filter by listing type"
              value={listFilters.listing_type}
              onChange={(e) => setListFilters((f) => ({ ...f, listing_type: e.target.value }))}
              className={controlCls}
            >
              <option value="">All types</option>
              <option value="PROPERTY_LISTING">Property / To-Let</option>
              <option value="GALLERY_ITEM">Gallery Item</option>
            </select>
            <select
              aria-label="Filter by listing status"
              value={listFilters.status}
              onChange={(e) => setListFilters((f) => ({ ...f, status: e.target.value }))}
              className={controlCls}
            >
              <option value="">All statuses</option>
              <option value="published">Published</option>
              <option value="pending_review">Pending Review</option>
              <option value="draft">Draft</option>
              <option value="closed">Closed</option>
            </select>
          </div>

          {editingListing && (
            <form onSubmit={handleSaveListing} className="mb-5 grid gap-3 rounded-2xl border border-orange-200 bg-orange-50/40 p-4 sm:grid-cols-2">
              <label className="text-xs font-bold text-slate-700">
                Type
                <select
                  value={editingListing.listing_type}
                  onChange={(e) => setEditingListing((s) => ({ ...s, listing_type: e.target.value }))}
                  className={`${controlCls} mt-1 w-full`}
                >
                  <option value="PROPERTY_LISTING">Property / To-Let</option>
                  <option value="GALLERY_ITEM">Gallery Item</option>
                </select>
              </label>
              <label className="text-xs font-bold text-slate-700">
                Status
                <select
                  value={editingListing.status}
                  onChange={(e) => setEditingListing((s) => ({ ...s, status: e.target.value }))}
                  className={`${controlCls} mt-1 w-full`}
                >
                  <option value="pending_review">Pending Review</option>
                  <option value="published">Published</option>
                  <option value="draft">Draft</option>
                  <option value="closed">Closed</option>
                </select>
              </label>
              <label className="text-xs font-bold text-slate-700">
                External ID *
                <input
                  required
                  value={editingListing.external_id}
                  onChange={(e) => setEditingListing((s) => ({ ...s, external_id: e.target.value }))}
                  className={`${controlCls} mt-1 w-full`}
                />
              </label>
              <label className="text-xs font-bold text-slate-700">
                Slug
                <input
                  value={editingListing.slug}
                  onChange={(e) => setEditingListing((s) => ({ ...s, slug: e.target.value }))}
                  className={`${controlCls} mt-1 w-full`}
                />
              </label>
              <label className="text-xs font-bold text-slate-700 sm:col-span-2">
                Title *
                <input
                  required
                  value={editingListing.title}
                  onChange={(e) => setEditingListing((s) => ({ ...s, title: e.target.value }))}
                  className={`${controlCls} mt-1 w-full`}
                />
              </label>
              <label className="text-xs font-bold text-slate-700">
                Locality
                <input
                  value={editingListing.locality}
                  onChange={(e) => setEditingListing((s) => ({ ...s, locality: e.target.value }))}
                  className={`${controlCls} mt-1 w-full`}
                />
              </label>
              <label className="text-xs font-bold text-slate-700">
                Category
                <input
                  value={editingListing.category}
                  onChange={(e) => setEditingListing((s) => ({ ...s, category: e.target.value }))}
                  className={`${controlCls} mt-1 w-full`}
                />
              </label>
              <label className="text-xs font-bold text-slate-700 sm:col-span-2">
                Media URLs (one per line, https://, http://, or /relative)
                <textarea
                  rows={3}
                  value={editingListing.mediaText}
                  onChange={(e) => setEditingListing((s) => ({ ...s, mediaText: e.target.value }))}
                  className="mt-1 w-full rounded-xl border border-slate-300 bg-white p-3 font-mono text-xs"
                />
              </label>
              <label className="text-xs font-bold text-slate-700 sm:col-span-2">
                Attributes JSON
                <textarea
                  rows={4}
                  value={editingListing.attributesText}
                  onChange={(e) => setEditingListing((s) => ({ ...s, attributesText: e.target.value }))}
                  className="mt-1 w-full rounded-xl border border-slate-300 bg-white p-3 font-mono text-xs"
                />
              </label>
              <label className="text-xs font-bold text-slate-700 sm:col-span-2">
                Private Notes / Verification Reference (never exposed publicly)
                <input
                  value={editingListing.internal_evidence}
                  onChange={(e) => setEditingListing((s) => ({ ...s, internal_evidence: e.target.value }))}
                  className={`${controlCls} mt-1 w-full`}
                />
              </label>
              <div className="flex flex-wrap gap-2 sm:col-span-2">
                <Button type="submit" loading={listingBusy} disabled={listingBusy}>
                  {editingListing.id ? "Save Changes" : "Create Item"}
                </Button>
                <Button type="button" variant="secondary" onClick={() => setEditingListing(null)}>
                  Cancel
                </Button>
              </div>
            </form>
          )}

          {!listings.results?.length ? (
            <EmptyState title="No listings found" description="Try another filter or add your first listing or gallery item." />
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {listings.results.map((row) => (
                <article key={row.id} className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-white p-3.5">
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <StatusBadge
                        status={row.status}
                        tone={row.status === "published" ? "success" : row.status === "pending_review" ? "warning" : "neutral"}
                      />
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-bold uppercase text-slate-600">
                        {row.listing_type === "GALLERY_ITEM" ? "Gallery" : "Listing"}
                      </span>
                    </div>
                    <h3 className="text-sm font-bold text-slate-950">{row.title}</h3>
                    <p className="text-xs text-slate-600">
                      {[row.category, row.locality, row.external_id].filter(Boolean).join(" · ")}
                    </p>
                  </div>
                  <div className="flex items-center gap-2 border-t border-slate-100 pt-2.5">
                    <button
                      type="button"
                      onClick={() => openEditListing(row)}
                      className="inline-flex min-h-[40px] flex-1 items-center justify-center rounded-xl border border-slate-200 text-xs font-bold text-slate-800 hover:bg-slate-50"
                    >
                      Edit
                    </button>
                    <button
                      type="button"
                      aria-label={`Delete ${row.title}`}
                      onClick={() => handleDeleteListing(row)}
                      className="grid h-10 w-10 place-items-center rounded-xl border border-red-200 text-red-600 hover:bg-red-50"
                    >
                      <Trash2 className="h-4 w-4" aria-hidden="true" />
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </SectionCard>
      )}

      {/* 5. Users Directory */}
      {tab === "users" && (
        <SectionCard title={`Directory Users (${dirUsers.count || 0})`} description="Non-credential contact profiles synced from the connected website.">
          <div className="mb-4 max-w-md">
            <input
              type="search"
              aria-label="Search directory users"
              placeholder="Search name, email, phone..."
              value={userSearch}
              onChange={(e) => setUserSearch(e.target.value)}
              className={`${controlCls} w-full`}
            />
          </div>
          {!dirUsers.results?.length ? (
            <EmptyState title="No directory users yet" description="Synced website contacts appear here without passwords or tokens." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[600px] text-left text-sm">
                <thead className="border-b bg-slate-50 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="px-3 py-2.5">Name</th>
                    <th className="px-3 py-2.5">Contact</th>
                    <th className="px-3 py-2.5">Role</th>
                    <th className="px-3 py-2.5">CRM Link</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {dirUsers.results.map((u) => (
                    <tr key={u.id}>
                      <td className="px-3 py-3 font-semibold text-slate-900">{u.name}</td>
                      <td className="px-3 py-3 text-xs text-slate-600">{[u.phone, u.email].filter(Boolean).join(" · ") || "—"}</td>
                      <td className="px-3 py-3 text-xs uppercase text-slate-700">{u.role}</td>
                      <td className="px-3 py-3 text-xs">
                        {u.customer ? (
                          <Link to={`/customers/${u.customer}`} className="font-bold text-[#EA580C] hover:underline">
                            {u.customer_name || `Customer #${u.customer}`}
                          </Link>
                        ) : (
                          <span className="text-slate-400">Not linked</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </SectionCard>
      )}

      {/* 6. Keys, Webhooks & Audit */}
      {tab === "security" && (
        <div className="space-y-4">
          {isAdmin && (
            <>
              <SectionCard title="API Keys & HMAC Secrets" description="Secrets are shown once on creation and never stored in the browser.">
                {issuedSecret && (
                  <div className="mb-4 space-y-2 rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs">
                    <p className="font-bold text-amber-950">Copy these server credentials now — they will not be shown again:</p>
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-white p-2.5 font-mono">
                      <span className="truncate">{issuedSecret.api_key}</span>
                      <button type="button" onClick={() => copyText(issuedSecret.api_key, "API key")} className="inline-flex min-h-[36px] items-center gap-1 rounded border px-2 font-sans font-bold">
                        <Copy className="h-3.5 w-3.5" aria-hidden="true" /> Copy key
                      </button>
                    </div>
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-white p-2.5 font-mono">
                      <span className="truncate">{issuedSecret.hmac_secret}</span>
                      <button type="button" onClick={() => copyText(issuedSecret.hmac_secret, "HMAC secret")} className="inline-flex min-h-[36px] items-center gap-1 rounded border px-2 font-sans font-bold">
                        <Copy className="h-3.5 w-3.5" aria-hidden="true" /> Copy HMAC
                      </button>
                    </div>
                  </div>
                )}
                <form onSubmit={handleCreateKey} className="mb-4 flex flex-wrap gap-2">
                  <input
                    required
                    value={newKeyName}
                    onChange={(e) => setNewKeyName(e.target.value)}
                    placeholder="Key label (e.g. Production website)"
                    className={`${controlCls} flex-1 min-w-[200px]`}
                  />
                  <Button type="submit">
                    <KeyRound className="h-4 w-4" aria-hidden="true" />
                    Issue Key
                  </Button>
                </form>
                <div className="space-y-2">
                  {apiKeys.map((key) => (
                    <div key={key.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 p-3 text-sm">
                      <div>
                        <p className="font-bold text-slate-900">
                          {key.name} <span className="font-mono text-xs text-slate-500">({key.key_prefix}…)</span>
                        </p>
                        <p className="text-xs text-slate-500">{(key.scopes || []).join(", ")}</p>
                      </div>
                      {key.revoked_at ? (
                        <StatusBadge status="REVOKED" label="Revoked" tone="danger" />
                      ) : (
                        <Button type="button" variant="secondary" onClick={() => handleRevokeKey(key)}>
                          Revoke
                        </Button>
                      )}
                    </div>
                  ))}
                </div>
              </SectionCard>

              <div className="grid gap-4 lg:grid-cols-2">
                <SectionCard title="Outbound Webhooks" description="HTTPS endpoints notified on pricing and listing updates.">
                  <form onSubmit={handleAddWebhook} className="mb-3 flex flex-wrap gap-2">
                    <input
                      type="url"
                      required
                      value={newWebhookUrl}
                      onChange={(e) => setNewWebhookUrl(e.target.value)}
                      placeholder="https://homerefix.in/api/revalidate"
                      className={`${controlCls} flex-1 min-w-[200px]`}
                    />
                    <Button type="submit">
                      <Webhook className="h-4 w-4" aria-hidden="true" />
                      Add
                    </Button>
                  </form>
                  <ul className="space-y-2">
                    {webhooks.map((hook) => (
                      <li key={hook.id} className="flex items-center justify-between gap-2 rounded-xl border border-slate-200 p-2.5 text-xs">
                        <span className="truncate font-mono text-slate-800">{hook.url}</span>
                        <button type="button" onClick={() => handleDeleteWebhook(hook)} aria-label="Remove webhook" className="grid h-9 w-9 shrink-0 place-items-center rounded-lg border border-red-200 text-red-600">
                          <Trash2 className="h-4 w-4" aria-hidden="true" />
                        </button>
                      </li>
                    ))}
                    {!webhooks.length && <li className="text-xs text-slate-500">No webhooks configured.</li>}
                  </ul>
                </SectionCard>

                <SectionCard title="Workspace Members" description="Grant VIEWER, MANAGER, or OWNER access by user ID.">
                  <form onSubmit={handleSaveMember} className="mb-3 flex flex-wrap gap-2">
                    <input
                      type="number"
                      required
                      value={memberUserId}
                      onChange={(e) => setMemberUserId(e.target.value)}
                      placeholder="User ID"
                      className={`${controlCls} w-28`}
                    />
                    <select value={memberRole} onChange={(e) => setMemberRole(e.target.value)} className={controlCls}>
                      <option value="VIEWER">Viewer</option>
                      <option value="MANAGER">Manager</option>
                      <option value="OWNER">Owner</option>
                    </select>
                    <Button type="submit">Save</Button>
                  </form>
                  <ul className="space-y-2 text-xs">
                    {members.map((m) => (
                      <li key={m.id} className="flex items-center justify-between rounded-xl border border-slate-200 p-2.5">
                        <span className="font-semibold text-slate-900">{m.user_name} ({m.user_mobile})</span>
                        <span className="rounded bg-slate-100 px-2 py-0.5 font-bold uppercase text-slate-700">{m.role}</span>
                      </li>
                    ))}
                    {!members.length && <li className="text-slate-500">No additional members assigned.</li>}
                  </ul>
                </SectionCard>
              </div>
            </>
          )}

          <SectionCard title="Audit Log" description="Recent workspace configuration, import, and security events.">
            {!auditLogs.results?.length ? (
              <p className="text-sm text-slate-500">No audit entries yet.</p>
            ) : (
              <ul className="divide-y text-sm">
                {auditLogs.results.map((entry) => (
                  <li key={entry.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                    <div>
                      <p className="font-bold text-slate-900">{entry.action.replaceAll("_", " ")}</p>
                      <p className="text-xs text-slate-600">{entry.summary || entry.target_type}</p>
                    </div>
                    <div className="text-right text-xs text-slate-500">
                      <p>{entry.actor_name}</p>
                      <p>{new Date(entry.created_at).toLocaleString("en-IN")}</p>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </SectionCard>
        </div>
      )}
    </div>
  );
}
