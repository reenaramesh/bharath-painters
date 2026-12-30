import { AlertCircle, Inbox, LoaderCircle } from "lucide-react";
import { useId } from "react";
import { useLanguage } from "../i18n/LanguageContext";
import { ScriptKnownText } from '../i18n/ScriptText';
import { Button } from './ui/Button.jsx';
import { AnimatedValue } from './dashboard/PilotMotion';

export function PageHeader({ eyebrow, title, description, actions }) {
  return (
    <header className="bp-page-header bp-ui-page-header">
      <div className="min-w-0">
        {eyebrow && <p className="bp-eyebrow">{eyebrow}</p>}
        <h1 className="bp-ui-page-title">{title}</h1>
        {description && <p className="bp-page-description">{description}</p>}
      </div>
      {actions && <div className="bp-page-actions">{actions}</div>}
    </header>
  );
}
export const AppPageHeader = PageHeader;

const tones = {
  VERIFIED: "success",
  ACTIVE: "success",
  ACCEPTED: "success",
  APPROVED: "success",
  COMPLETED: "success",
  PAID: "success",
  CONNECTED: "success",
  PENDING: "warning",
  PART_PAID: "warning",
  CORRECTION_REQUESTED: "warning",
  DRAFT: "neutral",
  NEW: "info",
  SENT: "info",
  IN_PROGRESS: "info",
  SUBMITTED_FOR_REVIEW: "info",
  SCHEDULED: "info",
  ISSUED: "info",
  PROPOSED: "info",
  EXPIRED: "neutral",
  RELEASED: "neutral",
  REJECTED: "danger",
  DECLINED: "danger",
  CANCELLED: "danger",
  WITHDRAWN: "danger",
  BLOCKED: "danger",
  VOID: "danger",
  SUSPENDED: "danger",
  FAILED: "danger",
};
const badgeTones = ["success", "warning", "danger", "info", "neutral"];
export function StatusBadge({ status, label, tone, className = "" }) {
  const { t } = useLanguage();
  const rawStatus = String(status || label || "Unknown");
  const semanticTone = String(tone || tones[rawStatus.toUpperCase()] || "neutral").toLowerCase();
  const badgeTone = badgeTones.includes(semanticTone) ? semanticTone : "neutral";
  const visibleText = String(label || rawStatus.toUpperCase());
  return (
    <span
      className={`bp-badge bp-badge-${badgeTone} ${className}`.trim()}
    >
      {label ? t(label) : t(`statuses:${rawStatus.toLowerCase()}`, { defaultValue: visibleText.replaceAll("_", " ") })}
    </span>
  );
}
export { Button };

export function CompactCard({ as: Component = "article", className = "", ...props }) {
  return <Component {...props} className={`bp-card ${className}`.trim()} />;
}

export function FormField({
  id,
  label,
  as: Control = "input",
  required = false,
  helpText: _helpText,
  error,
  className = "",
  controlClassName = "",
  children,
  ...controlProps
}) {
  const generatedId = useId();
  const controlId = id || generatedId;
  const errorId = error ? `${controlId}-error` : undefined;
  const describedBy = [controlProps["aria-describedby"], errorId]
    .filter(Boolean)
    .join(" ") || undefined;
  const invalid = error ? true : controlProps["aria-invalid"];
  const props = {
    ...controlProps,
    id: controlId,
    required,
    "aria-invalid": invalid,
    "aria-describedby": describedBy,
    className: `bp-control ${error ? "bp-control-invalid" : ""} ${controlClassName}`.trim(),
  };
  const control = Control === "input"
    ? <input {...props} className={`bp-ui-control ${props.className}`.trim()} />
    : <Control {...props}>{children}</Control>;

  return (
    <div className={`bp-field ${className}`.trim()}>
      <label className="bp-field-label" htmlFor={controlId}>
        {label}
        {required && <span className="bp-required" aria-hidden="true">*</span>}
      </label>
      {control}

      {error && <p id={errorId} className="bp-field-error" role="alert">{error}</p>}
    </div>
  );
}

export function StatCard({ icon: Icon, label, value, hint, tone = "brand", className = "", onClick, active = false }) {
  if (onClick) {
    return (
      <button type="button" onClick={onClick} aria-pressed={active} className={`bp-stat-card bp-stat-card-action ${className}`.trim()}>
        <span className={`bp-stat-icon bp-stat-${tone}`} aria-hidden="true">{Icon && <Icon />}</span>
        <span className="bp-stat-card-content">
          <span className="bp-stat-card-label">{label}</span>
          <strong>{Number.isSafeInteger(value) ? <AnimatedValue value={value} /> : value ?? 0}</strong>
          {hint && <small className="bp-stat-hint">{hint}</small>}
        </span>
      </button>
    );
  }
  return (
    <article className={`bp-stat-card ${className}`.trim()}>
      <span className={`bp-stat-icon bp-stat-${tone}`} aria-hidden={Icon ? "true" : undefined}>{Icon && <Icon />}</span>
      <div>
        <p>{label}</p>
        <strong>{Number.isSafeInteger(value) ? <AnimatedValue value={value} /> : value ?? 0}</strong>
        {hint && <small className="bp-stat-hint">{hint}</small>}
      </div>
    </article>
  );
}
export function LoadingState({ label, className = "" }) {
  return (
    <div className={`bp-state ${className}`.trim()} role="status" aria-live="polite">
      <LoaderCircle className="bp-state-loader animate-spin" aria-hidden="true" />
      <p>{label || "Loading data..."}</p>
      <div className="premium-loading-lines" aria-hidden="true"><span className="premium-skeleton" /><span className="premium-skeleton" /></div>
    </div>
  );
}
export function EmptyState({
  title,
  description,
  className = "",
}) {
  return (
    <div className={`bp-state ${className}`.trim()} role="status">
      <Inbox aria-hidden="true" />
      <strong>{title || "Nothing here yet"}</strong>
      {description && <p>{description}</p>}
    </div>
  );
}
export function ErrorState({ message, onRetry, className = "" }) {
  const { t } = useLanguage();
  return (
    <div className={`bp-state bp-state-error ${className}`.trim()} role="alert">
      <AlertCircle aria-hidden="true" />
      <strong>{t("Unable to load")}</strong>
      <p>{message ? <ScriptKnownText source={message} /> : "Something went wrong."}</p>
      {onRetry && (
        <Button type="button" variant="secondary" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
  );
}
export function Avatar({ name = "User", src, size = "md" }) {
  return src ? (
    <img src={src} alt="" className={`bp-avatar bp-avatar-${size}`} />
  ) : (
    <span className={`bp-avatar bp-avatar-${size}`}>
      {name.trim().charAt(0).toUpperCase() || "?"}
    </span>
  );
}
export function SectionCard({
  title,
  description,
  action,
  children,
  className = "",
  bodyClassName = "",
}) {
  return (
    <section className={`bp-section-card ${className}`}>
      <header>
        <div>
          <h2 className="bp-ui-section-heading">{title}</h2>
          {description && <p>{description}</p>}
        </div>
        {action}
      </header>
      <div className={`bp-section-card-body ${bodyClassName}`.trim()}>
        {children}
      </div>
    </section>
  );
}
