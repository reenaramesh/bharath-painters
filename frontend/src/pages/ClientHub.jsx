import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, Navigate, useNavigate, useParams, useSearchParams } from "react-router-dom";
import {
  ArrowRight,
  Ban,
  Building2,
  CheckCircle2,
  Copy,
  FileText,
  FolderOpen,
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
  approveWebsiteConnection,
  createApiKey,
  createListing,
  createQuotation,
  createWebhook,
  deleteListing,
  deleteQuotation,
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
  listQuotations,
  listWebhooks,
  listWorkspaces,
  markInquirySpam,
  promoteInquiry,
  rejectWebsiteConnection,
  requestWebsiteConnection,
  resubmitWebsiteConnection,
  revokeApiKey,
  savePricingCatalog,
  updateListing,
  updateQuotation,
  upsertMember,
  verifyWorkspaceDomain,
} from "../utils/clientHubApi.js";
import { workspaceStatusMeta } from "../utils/clientHubHelpers.js";
import { AssetLibraryPanel } from "../components/clientHub/AssetLibraryPanel.jsx";
import { ListingsGalleryPanel } from "../components/clientHub/ListingsGalleryPanel.jsx";
import { PricingCatalogPanel } from "../components/clientHub/PricingCatalogPanel.jsx";
import { QuotationsPanel } from "../components/clientHub/QuotationsPanel.jsx";
import {
  IssuedCredentialsBanner,
  PendingApprovalsPanel,
  RequestWebsiteForm,
  WorkspaceApprovalCard,
} from "../components/clientHub/WebsiteConnectionPanels.jsx";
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
  { id: "tolet", label: "To-Let & Properties", icon: Building2 },
  { id: "inquiries", label: "Enquiries", icon: Inbox },
  { id: "quotations", label: "Quotations", icon: FileText },
  { id: "gallery", label: "Gallery & Q&A", icon: Images },
  { id: "assets", label: "Assets", icon: FolderOpen },
  { id: "pricing", label: "Rate Card", icon: Tag },
  { id: "users", label: "Users", icon: Users },
  { id: "security", label: "Keys & Audit", icon: ShieldCheck },
];

const VALID_TABS = new Set(TABS.map((t) => t.id));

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
  "min-h-[38px] rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-900 outline-none focus:border-[#0F2942]";

export default function ClientHub() {
  const { slug: routeSlug } = useParams();
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const isAdmin = user?.role === "ADMIN" || Boolean(user?.is_superuser);
  const canRequestWebsite = isAdmin || user?.role === "CONTRACTOR";

  const initialTab = searchParams.get("tab") || "overview";
  const [workspaces, setWorkspaces] = useState([]);
  const [workspace, setWorkspace] = useState(null);
  const [tab, setTabState] = useState(VALID_TABS.has(initialTab) ? initialTab : "overview");
  const setTab = useCallback(
    (next) => {
      setTabState(next);
      setSearchParams(next === "overview" ? {} : { tab: next }, { replace: true });
    },
    [setSearchParams],
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [showRequestForm, setShowRequestForm] = useState(false);
  const [requestBusy, setRequestBusy] = useState(false);
  const [approvalBusySlug, setApprovalBusySlug] = useState("");
  const [verifyResult, setVerifyResult] = useState(null);
  const [approvalCreds, setApprovalCreds] = useState(null);

  // Overview / Enquiries
  const [inquiries, setInquiries] = useState({ results: [], count: 0 });
  const [inqFilters, setInqFilters] = useState({ q: "", promotion_status: "", source: "" });
  const [promoteRow, setPromoteRow] = useState(null);
  const [promoteMobile, setPromoteMobile] = useState("");
  const [busyId, setBusyId] = useState(null);

  // Quotations
  const [quotations, setQuotations] = useState({ results: [], count: 0 });
  const [quoteFilters, setQuoteFilters] = useState({ q: "", status: "" });
  const [quoteBusy, setQuoteBusy] = useState(false);

  // Pricing
  const [pricingText, setPricingText] = useState("{}");
  const [pricingRev, setPricingRev] = useState(0);
  const [pricingConflict, setPricingConflict] = useState(false);
  const [pricingBusy, setPricingBusy] = useState(false);

  // Property / To-Let listings
  const [toletListings, setToletListings] = useState({ results: [], count: 0 });
  const [toletFilters, setToletFilters] = useState({ q: "", listing_type: "PROPERTY_LISTING", status: "" });

  // Gallery / Community
  const [listings, setListings] = useState({ results: [], count: 0 });
  const [listFilters, setListFilters] = useState({ q: "", listing_type: "GALLERY_ITEM", status: "" });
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
  const pendingWorkspaces = useMemo(
    () => (isAdmin ? workspaces.filter((item) => item.status === "PENDING_APPROVAL") : []),
    [isAdmin, workspaces],
  );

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
    if (user && !["ADMIN", "CONTRACTOR"].includes(user.role) && !user.is_superuser) return;
    loadWorkspacesList();
  }, [loadWorkspacesList, user]);

  const loadInquiriesData = useCallback(async (slug, filters) => {
    if (!slug) return;
    const data = await listInquiries(slug, { ...filters, page_size: 50 });
    setInquiries(Array.isArray(data) ? { results: data, count: data.length } : data);
  }, []);

  const loadQuotationsData = useCallback(async (slug, filters) => {
    if (!slug) return;
    const data = await listQuotations(slug, { ...filters, page_size: 50 });
    setQuotations(Array.isArray(data) ? { results: data, count: data.length } : data);
  }, []);

  const loadPricingData = useCallback(async (slug) => {
    if (!slug) return;
    const data = await getPricingCatalog(slug);
    setPricingText(JSON.stringify(data.catalog || {}, null, 2));
    setPricingRev(Number(data.revision || 0));
    setPricingConflict(false);
  }, []);

  const loadToletData = useCallback(async (slug, filters) => {
    if (!slug) return;
    const data = await listListings(slug, { ...filters, listing_type: "PROPERTY_LISTING", page_size: 60 });
    setToletListings(Array.isArray(data) ? { results: data, count: data.length } : data);
  }, []);

  const loadListingsData = useCallback(async (slug, filters) => {
    if (!slug) return;
    const data = await listListings(slug, { ...filters, page_size: 60 });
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
    if (!workspace?.slug || workspace.status !== "ACTIVE") return;
    let active = true;
    const run = async () => {
      setError("");
      try {
        if (tab === "overview" || tab === "inquiries") await loadInquiriesData(workspace.slug, inqFilters);
        else if (tab === "tolet") await loadToletData(workspace.slug, toletFilters);
        else if (tab === "quotations") await loadQuotationsData(workspace.slug, quoteFilters);
        else if (tab === "pricing") await loadPricingData(workspace.slug);
        else if (tab === "gallery") await loadListingsData(workspace.slug, listFilters);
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
    workspace?.status,
    tab,
    inqFilters,
    toletFilters,
    quoteFilters,
    listFilters,
    userSearch,
    loadInquiriesData,
    loadToletData,
    loadQuotationsData,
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

  // Early role guard for unauthorized roles
  if (user && !isAdmin && user.role !== "CONTRACTOR") {
    return <Navigate to="/dashboard" replace />;
  }

  const refreshWorkspace = async () => {
    if (!activeSlug) return loadWorkspacesList();
    setError("");
    setNotice("");
    try {
      const [list, detail] = await Promise.all([listWorkspaces(), getWorkspace(activeSlug)]);
      setWorkspaces(Array.isArray(list) ? list : list?.results || []);
      setWorkspace(detail);
      if (detail.status === "ACTIVE") {
        if (tab === "overview" || tab === "inquiries") await loadInquiriesData(activeSlug, inqFilters);
        if (tab === "tolet") await loadToletData(activeSlug, toletFilters);
        if (tab === "quotations") await loadQuotationsData(activeSlug, quoteFilters);
        if (tab === "pricing") await loadPricingData(activeSlug);
        if (tab === "gallery") await loadListingsData(activeSlug, listFilters);
        if (tab === "users") await loadUsersData(activeSlug, userSearch);
        if (tab === "security") await loadSecurityData(activeSlug);
      }
      setNotice("Workspace refreshed.");
    } catch (err) {
      setError(extractClientHubError(err, "Could not refresh workspace."));
    }
  };

  const handleRequestWebsite = async (payload) => {
    setRequestBusy(true);
    setError("");
    setNotice("");
    try {
      const created = await requestWebsiteConnection(payload);
      setShowRequestForm(false);
      setVerifyResult(null);
      setApprovalCreds(null);
      setWorkspaces((prev) => [created, ...prev.filter((w) => w.slug !== created.slug)]);
      setWorkspace(created);
      setNotice("Website request submitted.");
      navigate(`/connected-sites/${encodeURIComponent(created.slug)}`);
    } catch (err) {
      setError(extractClientHubError(err, "Could not submit website connection request."));
    } finally {
      setRequestBusy(false);
    }
  };

  const handleVerifyDomain = async (method) => {
    if (!workspace?.slug) return;
    setApprovalBusySlug(workspace.slug);
    setError("");
    setNotice("");
    setVerifyResult(null);
    try {
      const res = await verifyWorkspaceDomain(workspace.slug, method);
      setVerifyResult({ verified: res.verified, detail: res.detail });
      if (res.workspace) {
        setWorkspace(res.workspace);
        setWorkspaces((prev) => prev.map((w) => (w.slug === res.workspace.slug ? res.workspace : w)));
      }
    } catch (err) {
      setError(extractClientHubError(err, "Could not run domain verification."));
    } finally {
      setApprovalBusySlug("");
    }
  };

  const handleApproveWebsite = async (targetSlug, payload) => {
    setApprovalBusySlug(targetSlug);
    setError("");
    setNotice("");
    setApprovalCreds(null);
    try {
      const updated = await approveWebsiteConnection(targetSlug, payload);
      setWorkspaces((prev) => prev.map((w) => (w.slug === updated.slug ? updated : w)));
      if (workspace?.slug === updated.slug) setWorkspace(updated);
      if (updated.issued_credentials) {
        setApprovalCreds({ ...updated.issued_credentials, slug: updated.slug, name: updated.name });
      }
      setNotice(`Approved ${updated.name}.`);
      if (targetSlug !== workspace?.slug) navigate(`/connected-sites/${encodeURIComponent(updated.slug)}`);
    } catch (err) {
      setError(extractClientHubError(err, "Could not approve website."));
    } finally {
      setApprovalBusySlug("");
    }
  };

  const handleRejectWebsite = async (targetSlug, reason) => {
    setApprovalBusySlug(targetSlug);
    setError("");
    setNotice("");
    try {
      const updated = await rejectWebsiteConnection(targetSlug, reason);
      setWorkspaces((prev) => prev.map((w) => (w.slug === updated.slug ? updated : w)));
      if (workspace?.slug === updated.slug) setWorkspace(updated);
      setNotice(`Updated ${updated.name} as needing changes.`);
    } catch (err) {
      setError(extractClientHubError(err, "Could not reject website request."));
    } finally {
      setApprovalBusySlug("");
    }
  };

  const handleResubmitWebsite = async (payload) => {
    if (!workspace?.slug) return;
    setApprovalBusySlug(workspace.slug);
    setError("");
    setNotice("");
    setVerifyResult(null);
    try {
      const updated = await resubmitWebsiteConnection(workspace.slug, payload);
      setWorkspaces((prev) => prev.map((w) => (w.slug === updated.slug ? updated : w)));
      setWorkspace(updated);
      setNotice("Website request resubmitted.");
    } catch (err) {
      setError(extractClientHubError(err, "Could not resubmit request."));
      throw err;
    } finally {
      setApprovalBusySlug("");
    }
  };

  const handlePromote = async (row, mobileOverride = "") => {
    setBusyId(row.id);
    setError("");
    setNotice("");
    try {
      const updated = await promoteInquiry(workspace.slug, row.id, mobileOverride ? { mobile: mobileOverride } : {});
      setPromoteRow(null);
      setPromoteMobile("");
      setNotice(
        updated.promotion_status === "PROMOTED"
          ? "Enquiry promoted to CRM lead."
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

  const handleSaveQuotation = async (id, payload) => {
    setQuoteBusy(true);
    setError("");
    setNotice("");
    try {
      if (id) {
        await updateQuotation(workspace.slug, id, payload);
        setNotice("Quotation updated.");
      } else {
        await createQuotation(workspace.slug, payload);
        setNotice("Quotation created.");
      }
      await loadQuotationsData(workspace.slug, quoteFilters);
      setWorkspace(await getWorkspace(workspace.slug));
      return true;
    } catch (err) {
      setError(extractClientHubError(err, "Could not save quotation."));
      return false;
    } finally {
      setQuoteBusy(false);
    }
  };

  const handleDeleteQuotation = async (row) => {
    if (!(await confirmAction({ question: "Delete this quotation?", detail: row.quote_number || row.external_id }))) return;
    setError("");
    try {
      await deleteQuotation(workspace.slug, row.id);
      await loadQuotationsData(workspace.slug, quoteFilters);
      setWorkspace(await getWorkspace(workspace.slug));
      setNotice("Quotation deleted.");
    } catch (err) {
      setError(extractClientHubError(err, "Could not delete quotation."));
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
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error("Catalog JSON must be an object.");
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

  const handleSaveListing = async (id, payload) => {
    setListingBusy(true);
    setError("");
    setNotice("");
    try {
      if (id) {
        await updateListing(workspace.slug, id, payload);
        setNotice("Item updated.");
      } else {
        await createListing(workspace.slug, payload);
        setNotice("Item created.");
      }
      if (tab === "tolet") await loadToletData(workspace.slug, toletFilters);
      else await loadListingsData(workspace.slug, listFilters);
      setWorkspace(await getWorkspace(workspace.slug));
      return true;
    } catch (err) {
      setError(extractClientHubError(err, "Could not save item."));
      return false;
    } finally {
      setListingBusy(false);
    }
  };

  const handleDeleteListing = async (row) => {
    if (!(await confirmAction({ question: "Delete this item?", detail: row.title }))) return;
    setError("");
    try {
      await deleteListing(workspace.slug, row.id);
      if (tab === "tolet") await loadToletData(workspace.slug, toletFilters);
      else await loadListingsData(workspace.slug, listFilters);
      setWorkspace(await getWorkspace(workspace.slug));
      setNotice("Item deleted.");
    } catch (err) {
      setError(extractClientHubError(err, "Could not delete item."));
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
    if (!(await confirmAction({ question: "Revoke this API key?", detail: `${key.name} (${key.key_prefix})` }))) return;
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
    if (!(await confirmAction({ question: "Remove this webhook?", detail: hook.url }))) return;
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
      setError("Copy failed. Select and copy manually.");
    }
  };

  if (loading) return <LoadingState label="Loading connected sites..." />;
  if (!workspace && !error) {
    return (
      <div className="space-y-4">
        <PageHeader
          title="Connected Sites"
          actions={
            canRequestWebsite && !showRequestForm ? (
              <Button type="button" onClick={() => setShowRequestForm(true)}>
                <Plus className="h-4 w-4" aria-hidden="true" />
                Connect Website
              </Button>
            ) : null
          }
        />
        {notice && (
          <p role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-sm font-medium text-emerald-800">
            {notice}
          </p>
        )}
        {canRequestWebsite && showRequestForm ? (
          <RequestWebsiteForm busy={requestBusy} onSubmit={handleRequestWebsite} onCancel={() => setShowRequestForm(false)} />
        ) : (
          <EmptyState
            title="No connected websites yet"
            description="Connect a website to manage its enquiries, quotations, listings, assets, and rate card."
          />
        )}
      </div>
    );
  }
  if (!workspace && error) return <ErrorState message={error} onRetry={loadWorkspacesList} />;

  const counts = workspace?.counts || {};
  const statusMeta = workspaceStatusMeta(workspace.status);

  const workflowLinks = isAdmin
    ? [
        { to: "/property-management", label: "Inspection Dashboard", hint: "Trade & cost split data" },
        { to: "/work-photos", label: "Work Photos", hint: "Uploaded field photos" },
        { to: "/master-services", label: "Service Catalogue", hint: "Master rates & categories" },
        { to: "/activity-log", label: "Activity Log", hint: "Recent workspace events" },
      ]
    : [
        { to: "/opportunities", label: "CRM Leads", hint: "Follow up & convert" },
        { to: "/quotations", label: "Quotations", hint: "Build & share PDFs" },
        { to: "/property-management", label: "Inspection Dashboard", hint: "Multi-trade findings" },
        { to: "/properties", label: "Properties & Rooms", hint: "Measurements & records" },
      ];

  return (
    <div className="space-y-4 pb-10">
      <PageHeader
        title={workspace.name}
        description={
          [
            workspace.public_domain || workspace.slug,
            workspace.owner_contractor_name || "",
            statusMeta.label,
            workspace.domain_verified_at ? "Verified" : "",
            counts.last_synced_at ? `Synced ${new Date(counts.last_synced_at).toLocaleString("en-IN")}` : "",
          ]
            .filter(Boolean)
            .join(" · ")
        }
        actions={
          <div className="flex flex-wrap items-center gap-2">
            {workspaces.length > 1 && (
              <select
                aria-label="Switch connected website"
                value={workspace.slug}
                onChange={(e) => {
                  setVerifyResult(null);
                  navigate(`/connected-sites/${encodeURIComponent(e.target.value)}`);
                }}
                className={controlCls}
              >
                {workspaces.map((item) => (
                  <option key={item.slug} value={item.slug}>
                    {item.name} ({workspaceStatusMeta(item.status).label})
                  </option>
                ))}
              </select>
            )}
            {canRequestWebsite && (
              <Button type="button" onClick={() => setShowRequestForm((v) => !v)}>
                <Plus className="h-4 w-4" aria-hidden="true" />
                Connect Website
              </Button>
            )}
            <Button type="button" variant="secondary" onClick={refreshWorkspace}>
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              Refresh
            </Button>
          </div>
        }
      />

      {error && (
        <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm font-medium text-red-700">
          {error}
        </p>
      )}
      {notice && (
        <p role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-sm font-medium text-emerald-800">
          {notice}
        </p>
      )}

      {approvalCreds && (
        <IssuedCredentialsBanner credentials={approvalCreds} onCopy={copyText} onDismiss={() => setApprovalCreds(null)} />
      )}
      {showRequestForm && canRequestWebsite && (
        <RequestWebsiteForm busy={requestBusy} onSubmit={handleRequestWebsite} onCancel={() => setShowRequestForm(false)} />
      )}
      {isAdmin && pendingWorkspaces.length > 0 && (
        <PendingApprovalsPanel
          pendingWorkspaces={pendingWorkspaces}
          busySlug={approvalBusySlug}
          onOpen={(targetSlug) => {
            setVerifyResult(null);
            navigate(`/connected-sites/${encodeURIComponent(targetSlug)}`);
          }}
          onQuickApprove={handleApproveWebsite}
          onQuickReject={handleRejectWebsite}
        />
      )}
      {workspace.status !== "ACTIVE" && (
        <WorkspaceApprovalCard
          workspace={workspace}
          isAdmin={isAdmin}
          busy={approvalBusySlug === workspace.slug}
          verifyResult={verifyResult}
          onVerify={handleVerifyDomain}
          onApprove={(payload) => handleApproveWebsite(workspace.slug, payload)}
          onReject={(reason) => handleRejectWebsite(workspace.slug, reason)}
          onResubmit={handleResubmitWebsite}
          onCopy={copyText}
        />
      )}

      {/* Compact Section Tabs */}
      {workspace.status === "ACTIVE" && (
        <nav
          aria-label="Connected website sections"
          className="bp-workspace-tabs flex gap-1.5 overflow-x-auto pb-1"
          role="tablist"
        >
          {TABS.map(({ id, label, icon: Icon }) => {
            const active = tab === id;
            return (
              <button
                key={id}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => setTab(id)}
                className={`inline-flex min-h-[32px] shrink-0 items-center gap-1.5 rounded-lg border px-2.5 text-xs font-semibold transition-colors sm:px-3 ${
                  active
                    ? "border-[#0F2942] bg-[#0F2942] text-white"
                    : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{label}</span>
              </button>
            );
          })}
        </nav>
      )}

      {/* 1. Overview */}
      {workspace.status === "ACTIVE" && tab === "overview" && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <StatCard icon={Building2} label="To-Let & Properties" value={counts.property_listings || 0} hint="Synced property listings" tone="success" onClick={() => setTab("tolet")} />
            <StatCard icon={Inbox} label="Enquiries" value={counts.inquiries || 0} hint={`${counts.staged_inquiries || 0} awaiting mobile`} tone="brand" onClick={() => setTab("inquiries")} />
            <StatCard icon={FileText} label="Quotations" value={counts.quotations || 0} hint="Synced & local quotes" tone="info" onClick={() => setTab("quotations")} />
            <StatCard icon={Images} label="Gallery & Q&A" value={(counts.gallery_items || 0) + (counts.community_posts || 0)} hint={`${counts.gallery_items || 0} photos · ${counts.community_posts || 0} Q&A`} tone="warning" onClick={() => setTab("gallery")} />
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <SectionCard title="Enquiry Sources">
              {!sourceBreakdown.length ? (
                <p className="text-sm text-slate-500">No enquiries recorded yet.</p>
              ) : (
                <ul className="space-y-2.5">
                  {sourceBreakdown.map(([src, count]) => {
                    const max = sourceBreakdown[0][1] || 1;
                    const pct = Math.round((count / max) * 100);
                    return (
                      <li key={src} className="space-y-1">
                        <div className="flex items-center justify-between text-xs">
                          <span className="font-semibold text-slate-800">{sourceLabel(src)}</span>
                          <span className="font-bold tabular-nums text-slate-900">{count}</span>
                        </div>
                        <div className="h-1.5 overflow-hidden rounded-full bg-slate-100">
                          <div className="h-full rounded-full bg-[#0F766E]" style={{ width: `${pct}%` }} />
                        </div>
                      </li>
                    );
                  })}
                </ul>
              )}
            </SectionCard>

            <SectionCard title="Workspace Shortcuts">
              <div className="grid gap-2 sm:grid-cols-2">
                {workflowLinks.map((item) => (
                  <Link
                    key={item.to}
                    to={item.to}
                    className="flex min-h-[54px] items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 hover:border-[#0F2942] hover:bg-slate-100/70"
                  >
                    <span>
                      <span className="block text-xs font-bold text-slate-900">{item.label}</span>
                      <span className="block text-[11px] text-slate-500">{item.hint}</span>
                    </span>
                    <ArrowRight className="h-3.5 w-3.5 shrink-0 text-[#0F2942]" aria-hidden="true" />
                  </Link>
                ))}
              </div>
            </SectionCard>
          </div>
        </div>
      )}

      {/* 2. Enquiries */}
      {workspace.status === "ACTIVE" && tab === "inquiries" && (
        <SectionCard title={`Enquiries (${inquiries.count || 0})`}>
          <div className="mb-3 flex flex-wrap gap-2">
            <label className="relative min-w-[200px] flex-1">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" aria-hidden="true" />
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
              className="mb-3 flex flex-wrap items-end gap-2 rounded-lg border border-slate-300 bg-slate-50 p-3"
            >
              <label className="min-w-[200px] flex-1 text-xs font-semibold text-slate-800">
                Mobile number to promote {promoteRow.name || promoteRow.email}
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
            <EmptyState title="No matching enquiries" description="Adjust filters or sync incoming submissions." />
          ) : (
            <div className="space-y-2">
              {inquiries.results.map((row) => (
                <article key={row.id} className="rounded-lg border border-slate-200 bg-white p-3">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="min-w-0 space-y-0.5">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <h3 className="text-sm font-bold text-slate-900">{row.name || row.email || "Website Enquiry"}</h3>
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
                        <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[11px] font-medium text-slate-700">
                          {sourceLabel(row.source)}
                        </span>
                        {row.status && (
                          <span className="rounded border border-slate-200 bg-slate-50 px-1.5 py-0.5 text-[11px] font-medium capitalize text-slate-600">
                            {String(row.status).replaceAll("_", " ")}
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-600">
                        {[row.phone, row.email, row.locality, row.property_type, row.carpet_area, row.service].filter(Boolean).join(" · ") || "No contact summary"}
                      </p>
                      {(row.preferred_date || row.estimated_budget || row.assigned_to_external) && (
                        <p className="text-[11px] text-slate-500">
                          {[
                            row.preferred_date ? `Visit: ${row.preferred_date}${row.time_window ? ` (${row.time_window})` : ""}` : "",
                            row.estimated_budget ? `Budget: ${row.estimated_budget}` : "",
                            row.assigned_to_external ? `Assigned: ${row.assigned_to_external}` : "",
                          ].filter(Boolean).join(" · ")}
                        </p>
                      )}
                      {row.promotion_error && <p className="text-xs font-medium text-red-700">{row.promotion_error}</p>}
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      {row.customer && (
                        <Link
                          to={`/quotations/quick?customer=${row.customer}`}
                          className="inline-flex min-h-[32px] items-center gap-1 rounded-lg border border-slate-200 px-2.5 text-xs font-semibold text-slate-800 hover:bg-slate-50"
                        >
                          <FileText className="h-3.5 w-3.5" aria-hidden="true" /> Quote
                        </Link>
                      )}
                      {row.lead ? (
                        <Link
                          to={`/opportunities/${row.lead}`}
                          className="inline-flex min-h-[32px] items-center gap-1 rounded-lg bg-[#0F2942] px-2.5 text-xs font-semibold text-white"
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                          <span>{row.lead_reference || "Open Lead"}</span>
                        </Link>
                      ) : row.promotion_status !== "SPAM" ? (
                        <button
                          type="button"
                          disabled={busyId === row.id}
                          onClick={() =>
                            row.normalized_phone && row.promotion_status !== "ERROR"
                              ? handlePromote(row)
                              : (setPromoteRow(row), setPromoteMobile(""))
                          }
                          className="inline-flex min-h-[32px] items-center gap-1 rounded-lg bg-[#0F2942] px-2.5 text-xs font-semibold text-white disabled:opacity-50"
                        >
                          <UserCheck className="h-3.5 w-3.5" aria-hidden="true" />
                          <span>{row.promotion_status === "ERROR" ? "Set Phone & Promote" : "Promote"}</span>
                        </button>
                      ) : null}
                      {row.promotion_status !== "SPAM" && !row.lead && (
                        <button
                          type="button"
                          disabled={busyId === row.id}
                          onClick={() => handleSpam(row)}
                          className="inline-flex min-h-[32px] items-center gap-1 rounded-lg border border-slate-200 px-2.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                        >
                          <Ban className="h-3.5 w-3.5" aria-hidden="true" /> Spam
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

      {/* 2. To-Let & Property Listings */}
      {workspace.status === "ACTIVE" && tab === "tolet" && (
        <ListingsGalleryPanel
          mode="properties"
          listings={toletListings}
          filters={toletFilters}
          onFiltersChange={setToletFilters}
          onSave={handleSaveListing}
          onDelete={handleDeleteListing}
          busy={listingBusy}
        />
      )}

      {/* 4. Quotations */}
      {workspace.status === "ACTIVE" && tab === "quotations" && (
        <QuotationsPanel
          quotations={quotations}
          filters={quoteFilters}
          onFiltersChange={setQuoteFilters}
          onSave={handleSaveQuotation}
          onDelete={handleDeleteQuotation}
          onCopy={copyText}
          busy={quoteBusy}
        />
      )}

      {/* 5. Gallery & Community Q&A */}
      {workspace.status === "ACTIVE" && tab === "gallery" && (
        <ListingsGalleryPanel
          mode="gallery"
          listings={listings}
          filters={listFilters}
          onFiltersChange={setListFilters}
          onSave={handleSaveListing}
          onDelete={handleDeleteListing}
          busy={listingBusy}
        />
      )}

      {/* 5. Brand & Media Asset Library */}
      {workspace.status === "ACTIVE" && tab === "assets" && (
        <AssetLibraryPanel workspaceSlug={workspace.slug} onCopy={copyText} />
      )}

      {/* 6. Rate Card / Pricing */}
      {workspace.status === "ACTIVE" && tab === "pricing" && (
        <PricingCatalogPanel
          pricingText={pricingText}
          pricingRev={pricingRev}
          pricingConflict={pricingConflict}
          pricingBusy={pricingBusy}
          onPricingTextChange={setPricingText}
          onSave={handleSavePricing}
          onReload={() => loadPricingData(workspace.slug)}
        />
      )}

      {/* 7. Users Directory */}
      {workspace.status === "ACTIVE" && tab === "users" && (
        <SectionCard title={`Directory Users (${dirUsers.count || 0})`}>
          <div className="mb-3 max-w-md">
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
            <EmptyState title="No directory users yet" description="Synced contacts appear here." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[580px] text-left text-sm">
                <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="px-3 py-2">Name</th>
                    <th className="px-3 py-2">Contact</th>
                    <th className="px-3 py-2">Role</th>
                    <th className="px-3 py-2">CRM Link</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {dirUsers.results.map((u) => (
                    <tr key={u.id}>
                      <td className="px-3 py-2.5 font-semibold text-slate-900">{u.name}</td>
                      <td className="px-3 py-2.5 text-xs text-slate-600">{[u.phone, u.email].filter(Boolean).join(" · ") || "—"}</td>
                      <td className="px-3 py-2.5 text-xs uppercase text-slate-700">{u.role}</td>
                      <td className="px-3 py-2.5 text-xs">
                        {u.customer ? (
                          <Link to={`/customers/${u.customer}`} className="font-semibold text-[#0F766E] hover:underline">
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

      {/* 8. Keys, Webhooks & Audit */}
      {workspace.status === "ACTIVE" && tab === "security" && (
        <div className="space-y-4">
          {isAdmin && (
            <>
              <SectionCard title="API Keys & HMAC Secrets">
                {issuedSecret && (
                  <div className="mb-3 space-y-2 rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs">
                    <p className="font-bold text-amber-950">Copy these credentials now — they will not be shown again:</p>
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded bg-white p-2 font-mono">
                      <span className="truncate">{issuedSecret.api_key}</span>
                      <button type="button" onClick={() => copyText(issuedSecret.api_key, "API key")} className="inline-flex min-h-[30px] items-center gap-1 rounded border px-2 font-sans font-semibold">
                        <Copy className="h-3.5 w-3.5" aria-hidden="true" /> Copy key
                      </button>
                    </div>
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded bg-white p-2 font-mono">
                      <span className="truncate">{issuedSecret.hmac_secret}</span>
                      <button type="button" onClick={() => copyText(issuedSecret.hmac_secret, "HMAC secret")} className="inline-flex min-h-[30px] items-center gap-1 rounded border px-2 font-sans font-semibold">
                        <Copy className="h-3.5 w-3.5" aria-hidden="true" /> Copy HMAC
                      </button>
                    </div>
                  </div>
                )}
                <form onSubmit={handleCreateKey} className="mb-3 flex flex-wrap gap-2">
                  <input
                    required
                    value={newKeyName}
                    onChange={(e) => setNewKeyName(e.target.value)}
                    placeholder="Key label (e.g. Production website)"
                    className={`${controlCls} min-w-[200px] flex-1`}
                  />
                  <Button type="submit">
                    <KeyRound className="h-3.5 w-3.5" aria-hidden="true" />
                    Issue Key
                  </Button>
                </form>
                <div className="space-y-2">
                  {apiKeys.map((key) => (
                    <div key={key.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 p-2.5 text-sm">
                      <div>
                        <p className="font-semibold text-slate-900">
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
                <SectionCard title="Outbound Webhooks">
                  <form onSubmit={handleAddWebhook} className="mb-3 flex flex-wrap gap-2">
                    <input
                      type="url"
                      required
                      value={newWebhookUrl}
                      onChange={(e) => setNewWebhookUrl(e.target.value)}
                      placeholder="https://homerefix.in/api/revalidate"
                      className={`${controlCls} min-w-[200px] flex-1`}
                    />
                    <Button type="submit">
                      <Webhook className="h-3.5 w-3.5" aria-hidden="true" />
                      Add
                    </Button>
                  </form>
                  <ul className="space-y-2">
                    {webhooks.map((hook) => (
                      <li key={hook.id} className="flex items-center justify-between gap-2 rounded-lg border border-slate-200 p-2 text-xs">
                        <span className="truncate font-mono text-slate-800">{hook.url}</span>
                        <button type="button" onClick={() => handleDeleteWebhook(hook)} aria-label="Remove webhook" className="grid h-8 w-8 shrink-0 place-items-center rounded-md border border-red-200 text-red-600">
                          <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                        </button>
                      </li>
                    ))}
                    {!webhooks.length && <li className="text-xs text-slate-500">No webhooks configured.</li>}
                  </ul>
                </SectionCard>

                <SectionCard title="Workspace Members">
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
                      <li key={m.id} className="flex items-center justify-between rounded-lg border border-slate-200 p-2">
                        <span className="font-semibold text-slate-900">{m.user_name} ({m.user_mobile})</span>
                        <span className="rounded bg-slate-100 px-2 py-0.5 font-semibold uppercase text-slate-700">{m.role}</span>
                      </li>
                    ))}
                    {!members.length && <li className="text-slate-500">No additional members assigned.</li>}
                  </ul>
                </SectionCard>
              </div>
            </>
          )}

          <SectionCard title="Audit Log">
            {!auditLogs.results?.length ? (
              <p className="text-sm text-slate-500">No audit entries yet.</p>
            ) : (
              <ul className="divide-y divide-slate-100 text-sm">
                {auditLogs.results.map((entry) => (
                  <li key={entry.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                    <div>
                      <p className="font-semibold text-slate-900">{entry.action.replaceAll("_", " ")}</p>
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
