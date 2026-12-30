import { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Copy,
  Globe,
  KeyRound,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import { Button, SectionCard, StatusBadge } from "../ui";
import {
  normalizeDomainInput,
  workspaceStatusMeta,
} from "../../utils/clientHubHelpers.js";

const controlCls =
  "min-h-[38px] rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-900 outline-none focus:border-[#0F2942]";

export function IssuedCredentialsBanner({ credentials, onCopy, onDismiss }) {
  if (!credentials?.api_key) return null;
  return (
    <div
      role="status"
      className="space-y-2 rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-bold text-amber-950">
          Copy these server credentials now — they will not be shown again:
        </p>
        {onDismiss && (
          <button
            type="button"
            onClick={onDismiss}
            className="text-xs font-semibold text-amber-900 underline"
          >
            Hide
          </button>
        )}
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-white p-2.5 font-mono">
        <span className="truncate">{credentials.api_key}</span>
        <button
          type="button"
          onClick={() => onCopy(credentials.api_key, "API key")}
          className="inline-flex min-h-[36px] items-center gap-1 rounded border px-2 font-sans font-bold"
        >
          <Copy className="h-3.5 w-3.5" aria-hidden="true" /> Copy key
        </button>
      </div>
      {credentials.hmac_secret && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-white p-2.5 font-mono">
          <span className="truncate">{credentials.hmac_secret}</span>
          <button
            type="button"
            onClick={() => onCopy(credentials.hmac_secret, "HMAC secret")}
            className="inline-flex min-h-[36px] items-center gap-1 rounded border px-2 font-sans font-bold"
          >
            <Copy className="h-3.5 w-3.5" aria-hidden="true" /> Copy HMAC
          </button>
        </div>
      )}
    </div>
  );
}

export function RequestWebsiteForm({
  initialValues = null,
  submitLabel = "Submit for Admin Approval",
  title = "Request Website Connection",
  description = "Connect your own website so leads, pricing, listings, and contacts flow into your private CRM workspace after verification and admin approval.",
  busy = false,
  onSubmit,
  onCancel,
}) {
  const [form, setForm] = useState({
    name: initialValues?.name || "",
    public_domain: initialValues?.public_domain || "",
    slug: initialValues?.slug || "",
    contact_email: initialValues?.contact_email || "",
    whatsapp_number: initialValues?.whatsapp_number || "",
    default_city: initialValues?.default_city || "Bangalore",
    request_notes: initialValues?.request_notes || "",
  });

  const isResubmit = Boolean(initialValues?.isResubmit);
  const cleanedDomain = normalizeDomainInput(form.public_domain);

  const handleSubmit = (e) => {
    e.preventDefault();
    onSubmit({
      name: form.name.trim(),
      public_domain: cleanedDomain,
      ...(isResubmit ? {} : { slug: form.slug.trim().toLowerCase() }),
      contact_email: form.contact_email.trim(),
      whatsapp_number: form.whatsapp_number.trim(),
      default_city: form.default_city.trim() || "Bangalore",
      request_notes: form.request_notes.trim(),
    });
  };

  return (
    <SectionCard title={title} description={description}>
      <form onSubmit={handleSubmit} className="grid gap-3 sm:grid-cols-2">
        <label className="text-xs font-bold text-slate-700">
          Website / Brand Name *
          <input
            required
            minLength={2}
            maxLength={150}
            value={form.name}
            onChange={(e) => setForm((s) => ({ ...s, name: e.target.value }))}
            placeholder="e.g. Mysore Royal Painters"
            className={`${controlCls} mt-1 w-full`}
          />
        </label>
        <label className="text-xs font-bold text-slate-700">
          Public Domain *
          <input
            required
            maxLength={253}
            value={form.public_domain}
            onChange={(e) => setForm((s) => ({ ...s, public_domain: e.target.value }))}
            placeholder="e.g. yourwebsite.in"
            className={`${controlCls} mt-1 w-full`}
          />
          {cleanedDomain && cleanedDomain !== form.public_domain.trim().toLowerCase() && (
            <span className="mt-1 block font-normal text-slate-500">
              Will verify: <code className="font-mono">{cleanedDomain}</code>
            </span>
          )}
        </label>
        {!isResubmit && (
          <label className="text-xs font-bold text-slate-700">
            Workspace Slug (optional)
            <input
              maxLength={60}
              value={form.slug}
              onChange={(e) => setForm((s) => ({ ...s, slug: e.target.value }))}
              placeholder="Auto-generated from name"
              className={`${controlCls} mt-1 w-full font-mono`}
            />
          </label>
        )}
        <label className="text-xs font-bold text-slate-700">
          City
          <input
            maxLength={100}
            value={form.default_city}
            onChange={(e) => setForm((s) => ({ ...s, default_city: e.target.value }))}
            placeholder="Bangalore"
            className={`${controlCls} mt-1 w-full`}
          />
        </label>
        <label className="text-xs font-bold text-slate-700">
          Contact Email
          <input
            type="email"
            maxLength={254}
            value={form.contact_email}
            onChange={(e) => setForm((s) => ({ ...s, contact_email: e.target.value }))}
            placeholder="contact@yourwebsite.in"
            className={`${controlCls} mt-1 w-full`}
          />
        </label>
        <label className="text-xs font-bold text-slate-700">
          WhatsApp Number
          <input
            maxLength={25}
            value={form.whatsapp_number}
            onChange={(e) => setForm((s) => ({ ...s, whatsapp_number: e.target.value }))}
            placeholder="+9198XXXXXXXX"
            className={`${controlCls} mt-1 w-full`}
          />
        </label>
        <label className="text-xs font-bold text-slate-700 sm:col-span-2">
          Notes for Admin Review (optional)
          <textarea
            rows={2}
            maxLength={1000}
            value={form.request_notes}
            onChange={(e) => setForm((s) => ({ ...s, request_notes: e.target.value }))}
            placeholder="Website platform (Next.js, WordPress, custom) or forms you want synced."
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white p-3 text-sm text-slate-900 outline-none focus:border-[#0F2942]"
          />
        </label>
        <div className="flex flex-wrap gap-2 pt-1 sm:col-span-2">
          <Button type="submit" loading={busy} disabled={busy}>
            <Globe className="h-4 w-4" aria-hidden="true" />
            {submitLabel}
          </Button>
          {onCancel && (
            <Button type="button" variant="secondary" onClick={onCancel}>
              Cancel
            </Button>
          )}
        </div>
      </form>
    </SectionCard>
  );
}

export function PendingApprovalsPanel({
  pendingWorkspaces,
  onOpen,
  onQuickApprove,
  onQuickReject,
  busySlug,
}) {
  const [rejectingSlug, setRejectingSlug] = useState("");
  const [rejectReason, setRejectReason] = useState("");

  if (!pendingWorkspaces?.length) return null;

  return (
    <SectionCard
      title={`Pending Website Approvals (${pendingWorkspaces.length})`}
      description="Review contractor requests, confirm domain ownership, and approve individual CRM workspaces."
    >
      <ul className="space-y-3">
        {pendingWorkspaces.map((item) => {
          const busy = busySlug === item.slug;
          const verified = Boolean(item.domain_verified_at);
          return (
            <li
              key={item.slug}
              className="space-y-3 rounded-xl border border-amber-200 bg-amber-50/50 p-3.5"
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-sm font-bold text-slate-950">{item.name}</h3>
                    <StatusBadge
                      status={verified ? "VERIFIED" : "UNVERIFIED"}
                      label={verified ? "Domain verified" : "Domain unverified"}
                      tone={verified ? "success" : "warning"}
                    />
                  </div>
                  <p className="text-xs text-slate-700">
                    <span className="font-mono font-semibold">{item.public_domain || item.slug}</span>
                    {" · "}Contractor: {item.owner_contractor_name || `#${item.owner_contractor}`}
                    {item.default_city ? ` · ${item.default_city}` : ""}
                  </p>
                  {item.request_notes && (
                    <p className="text-xs text-slate-600">{item.request_notes}</p>
                  )}
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button type="button" variant="secondary" onClick={() => onOpen(item.slug)}>
                    Inspect
                  </Button>
                  <Button
                    type="button"
                    loading={busy}
                    disabled={busy}
                    onClick={() =>
                      onQuickApprove(item.slug, {
                        mark_domain_verified: !verified,
                        issue_key: true,
                      })
                    }
                  >
                    <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                    Approve & Issue Key
                  </Button>
                  <Button
                    type="button"
                    variant="secondary"
                    disabled={busy}
                    onClick={() => {
                      setRejectingSlug(rejectingSlug === item.slug ? "" : item.slug);
                      setRejectReason("");
                    }}
                  >
                    <XCircle className="h-4 w-4" aria-hidden="true" />
                    Reject
                  </Button>
                </div>
              </div>
              {rejectingSlug === item.slug && (
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    if (!rejectReason.trim()) return;
                    onQuickReject(item.slug, rejectReason.trim()).then(() => {
                      setRejectingSlug("");
                      setRejectReason("");
                    });
                  }}
                  className="flex flex-wrap gap-2 border-t border-amber-200 pt-2.5"
                >
                  <input
                    required
                    maxLength={240}
                    value={rejectReason}
                    onChange={(e) => setRejectReason(e.target.value)}
                    placeholder="Reason for rejection (shown to contractor)"
                    className={`${controlCls} min-w-[220px] flex-1`}
                  />
                  <Button type="submit" disabled={busy}>
                    Confirm Reject
                  </Button>
                </form>
              )}
            </li>
          );
        })}
      </ul>
    </SectionCard>
  );
}

export function WorkspaceApprovalCard({
  workspace,
  isAdmin,
  busy = false,
  verifyResult,
  onVerify,
  onApprove,
  onReject,
  onResubmit,
  onCopy,
}) {
  const [markVerified, setMarkVerified] = useState(!workspace.domain_verified_at);
  const [issueKey, setIssueKey] = useState(true);
  const [rejectReason, setRejectReason] = useState("");
  const [showReject, setShowReject] = useState(false);
  const [showResubmit, setShowResubmit] = useState(false);

  const meta = workspaceStatusMeta(workspace.status);
  const instructions = workspace.verification_instructions;
  const isVerified = Boolean(workspace.domain_verified_at);
  const canVerify = isAdmin || workspace.is_owner;

  if (workspace.status === "ACTIVE") return null;

  return (
    <SectionCard
      title={`Connection Status: ${meta.label}`}
      description={
        workspace.status === "PENDING_APPROVAL"
          ? "Complete domain ownership verification below. API intake stays paused until an administrator approves this website."
          : workspace.status === "REJECTED"
            ? "Update your website details or verification setup and resubmit for approval."
            : "This workspace is currently paused. Contact an administrator to reactivate live sync."
      }
    >
      <div className="space-y-4">
        {workspace.status === "REJECTED" && (
          <div className="space-y-3">
            <div className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 p-3.5 text-sm text-red-800">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <div>
                <p className="font-bold">Changes requested by administrator</p>
                <p className="mt-0.5 text-xs">{workspace.rejection_reason || "No reason provided."}</p>
              </div>
            </div>
            {canVerify && !showResubmit && (
              <Button type="button" onClick={() => setShowResubmit(true)}>
                Update & Resubmit
              </Button>
            )}
            {showResubmit && (
              <RequestWebsiteForm
                title="Resubmit Website Request"
                description="Changing the domain generates a new verification token."
                submitLabel="Resubmit for Approval"
                busy={busy}
                initialValues={{
                  name: workspace.name,
                  public_domain: workspace.public_domain,
                  contact_email: workspace.contact_email,
                  whatsapp_number: workspace.whatsapp_number,
                  default_city: workspace.default_city,
                  request_notes: workspace.request_notes,
                  isResubmit: true,
                }}
                onSubmit={(payload) => onResubmit(payload).then(() => setShowResubmit(false))}
                onCancel={() => setShowResubmit(false)}
              />
            )}
          </div>
        )}

        {instructions && canVerify && (workspace.status === "PENDING_APPROVAL" || !isVerified) && (
          <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm font-bold text-slate-900">Step 1 — Verify domain ownership</p>
              <StatusBadge
                status={isVerified ? "VERIFIED" : "UNVERIFIED"}
                label={isVerified ? `Verified (${workspace.domain_verification_method})` : "Not verified yet"}
                tone={isVerified ? "success" : "warning"}
              />
            </div>

            <div className="grid gap-3 md:grid-cols-2">
              <div className="space-y-1.5 rounded-lg border border-slate-200 bg-white p-3 text-xs">
                <p className="font-bold text-slate-800">Option A — Verification file</p>
                <p className="text-slate-600">
                  Publish a plain-text file returning HTTP 200 at:
                </p>
                <code className="block break-all rounded bg-slate-100 px-2 py-1 font-mono text-[11px]">
                  {instructions.well_known_url}
                </code>
                <div className="flex items-center justify-between gap-2 pt-1">
                  <code className="truncate font-mono text-[11px]">{instructions.well_known_content}</code>
                  <button
                    type="button"
                    onClick={() => onCopy(instructions.well_known_content, "Verification token")}
                    className="inline-flex min-h-[36px] shrink-0 items-center gap-1 rounded border px-2 font-bold"
                  >
                    <Copy className="h-3.5 w-3.5" aria-hidden="true" /> Copy
                  </button>
                </div>
              </div>

              <div className="space-y-1.5 rounded-lg border border-slate-200 bg-white p-3 text-xs">
                <p className="font-bold text-slate-800">Option B — Homepage meta tag</p>
                <p className="text-slate-600">Add this tag inside your homepage {"<head>"}:</p>
                <code className="block break-all rounded bg-slate-100 px-2 py-1 font-mono text-[11px]">
                  {instructions.meta_tag}
                </code>
                <button
                  type="button"
                  onClick={() => onCopy(instructions.meta_tag, "Meta tag")}
                  className="inline-flex min-h-[36px] items-center gap-1 rounded border px-2 font-bold"
                >
                  <Copy className="h-3.5 w-3.5" aria-hidden="true" /> Copy meta tag
                </button>
              </div>
            </div>

            <div className="flex flex-wrap gap-2">
              <Button type="button" loading={busy} disabled={busy} onClick={() => onVerify("WELL_KNOWN")}>
                <ShieldCheck className="h-4 w-4" aria-hidden="true" />
                Verify File
              </Button>
              <Button type="button" variant="secondary" disabled={busy} onClick={() => onVerify("META_TAG")}>
                Verify Meta Tag
              </Button>
            </div>

            {verifyResult?.detail && (
              <p
                role={verifyResult.verified ? "status" : "alert"}
                className={`rounded-lg px-3 py-2 text-xs font-semibold ${
                  verifyResult.verified
                    ? "bg-emerald-50 text-emerald-800 border border-emerald-200"
                    : "bg-red-50 text-red-700 border border-red-200"
                }`}
              >
                {verifyResult.detail}
              </p>
            )}
          </div>
        )}

        {isAdmin && workspace.status !== "ACTIVE" && (
          <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50 p-4">
            <p className="text-sm font-bold text-slate-900">Administrator Review</p>
            <div className="flex flex-wrap gap-4 text-xs text-slate-700">
              {!isVerified && (
                <label className="inline-flex items-center gap-2 font-semibold">
                  <input
                    type="checkbox"
                    checked={markVerified}
                    onChange={(e) => setMarkVerified(e.target.checked)}
                    className="h-4 w-4 rounded border-slate-300"
                  />
                  Mark domain manually verified
                </label>
              )}
              <label className="inline-flex items-center gap-2 font-semibold">
                <input
                  type="checkbox"
                  checked={issueKey}
                  onChange={(e) => setIssueKey(e.target.checked)}
                  className="h-4 w-4 rounded border-slate-300"
                />
                Issue API key & HMAC secret on approval
              </label>
            </div>
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                loading={busy}
                disabled={busy}
                onClick={() =>
                  onApprove({
                    mark_domain_verified: !isVerified && markVerified,
                    issue_key: issueKey,
                  })
                }
              >
                <KeyRound className="h-4 w-4" aria-hidden="true" />
                {issueKey ? "Approve & Issue Key" : "Approve Website"}
              </Button>
              {workspace.status === "PENDING_APPROVAL" && (
                <Button
                  type="button"
                  variant="secondary"
                  disabled={busy}
                  onClick={() => setShowReject((v) => !v)}
                >
                  <XCircle className="h-4 w-4" aria-hidden="true" />
                  Reject Request
                </Button>
              )}
            </div>
            {showReject && (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  if (!rejectReason.trim()) return;
                  onReject(rejectReason.trim()).then(() => {
                    setShowReject(false);
                    setRejectReason("");
                  });
                }}
                className="flex flex-wrap gap-2 border-t border-orange-200 pt-2.5"
              >
                <input
                  required
                  maxLength={240}
                  value={rejectReason}
                  onChange={(e) => setRejectReason(e.target.value)}
                  placeholder="Reason for rejection (shown to contractor)"
                  className={`${controlCls} min-w-[220px] flex-1`}
                />
                <Button type="submit" disabled={busy}>
                  Confirm Reject
                </Button>
              </form>
            )}
          </div>
        )}
      </div>
    </SectionCard>
  );
}
