import { useEffect, useRef, useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { ArrowRight, CheckCircle2, Eye, EyeOff, LifeBuoy, LoaderCircle, Palette } from "lucide-react";
import useAuth from "../context/useAuth";
import api from "../api/client";
import { useAuthLifecycle } from "../utils/authFlow.js";
import "../styles/auth-reference.css";
import { Dialog } from "../components/ui/Dialog";
import PropertyStage3D from "../components/three/PropertyStage3D.jsx";
import LanguageSelector from "../components/LanguageSelector";
import { useLanguage } from "../i18n/LanguageContext";

export default function Login() {
  const active = useAuthLifecycle();
  const signInPending = useRef(false);
  const { t } = useLanguage();
  const { user, login, googleLogin } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [supportOpen, setSupportOpen] = useState(false);
  const [supportSavedVersion, setSupportSavedVersion] = useState(0);
  const [supportForm, setSupportForm] = useState({ mobile: "", subject: "", description: "", attachment: null });
  const [supportMessage, setSupportMessage] = useState("");
  const googleButtonRef = useRef(null);
  const googleClientId = import.meta.env.VITE_GOOGLE_CLIENT_ID;

  useEffect(() => {
    if (!googleClientId || user) return undefined;
    let active = true;
    function renderGoogleButton() {
      if (!active || !window.google?.accounts?.id || !googleButtonRef.current) return;
      googleButtonRef.current.innerHTML = "";
      window.google.accounts.id.initialize({
        client_id: googleClientId,
        callback: async ({ credential }) => {
          if (!active || signInPending.current) return;
          signInPending.current = true;
          setError("");
          setLoading(true);
          try {
            const signedInUser = await googleLogin(credential);
            if (!active) return;
            navigate(location.state?.from?.pathname || (signedInUser.role === "CUSTOMER" ? "/customer-dashboard" : "/dashboard"), { replace: true });
          } catch (requestError) {
            if (!active) return;
            setError(requestError.response?.data?.error || "Google Sign-In could not be completed.");
          } finally {
            signInPending.current = false;
            if (active) setLoading(false);
          }
        },
      });
      window.google.accounts.id.renderButton(googleButtonRef.current, {
        type: "standard",
        theme: "outline",
        size: "large",
        text: "continue_with",
        shape: "rectangular",
        width: Math.min(400, googleButtonRef.current.clientWidth || 400),
      });
    }
    const existing = document.querySelector('script[data-bharath-google-identity="true"]');
    if (existing) {
      if (window.google?.accounts?.id) renderGoogleButton();
      else existing.addEventListener("load", renderGoogleButton, { once: true });
    } else {
      const script = document.createElement("script");
      script.src = "https://accounts.google.com/gsi/client";
      script.async = true;
      script.defer = true;
      script.dataset.bharathGoogleIdentity = "true";
      script.addEventListener("load", renderGoogleButton, { once: true });
      document.head.appendChild(script);
    }
    return () => { active = false; };
  }, [googleClientId, googleLogin, location.state, navigate, user]);

  if (user) return <Navigate to={user.role === "CUSTOMER" ? "/customer-dashboard" : "/dashboard"} replace />;

  async function handleSubmit(event) {
    event.preventDefault();
    if (loading || signInPending.current) return;
    signInPending.current = true;
    setError("");
    setLoading(true);
    try {
      const signedInUser = await login(identifier.trim(), password);
      if (!active.current) return;
      navigate(location.state?.from?.pathname || (signedInUser.role === "CUSTOMER" ? "/customer-dashboard" : "/dashboard"), { replace: true });
    } catch (requestError) {
      if (!active.current) return;
      const status = requestError.response?.status;
      setError(requestError.response?.data?.error || requestError.response?.data?.detail || (!requestError.response || status === 502 || status === 503 ? "The server is offline. Start the Django backend and try again." : "Unable to sign in. Please try again."));
    } finally {
      signInPending.current = false;
      if (active.current) setLoading(false);
    }
  }

  async function submitSupport(event) {
    event.preventDefault(); setLoading(true); setSupportMessage("");
    try {
      const body = new FormData(); Object.entries(supportForm).forEach(([key, value]) => { if (value) body.append(key, value); });
      const { data } = await api.post("/quotations/support-tickets/public/", body, { headers: { "Content-Type": "multipart/form-data" } });
      setSupportMessage(`Ticket ${data.ticket_number} was submitted. Support will follow up.`);
      setSupportForm({ mobile: "", subject: "", description: "", attachment: null });
      setSupportSavedVersion(current => current + 1);
    } catch (e) {
      const data = e.response?.data;
      const detail = data?.detail || (data && Object.entries(data).map(([field, value]) => `${field}: ${Array.isArray(value) ? value.join(" ") : value}`).join(" "));
      setSupportMessage(detail || (e.response ? `Ticket submission failed (HTTP ${e.response.status}). Please try again.` : `Cannot reach the support server (${e.message}). Check that the backend is running and try again.`));
    }
    finally { setLoading(false); }
  }

  const hasIdentifier = identifier.trim().length >= 3;
  const hasPassword = password.length >= 1;
  const formProgress = (hasIdentifier ? 50 : 0) + (hasPassword ? 50 : 0);

  return (
    <main className="bp-public-auth bp-auth-login auth-reference-page min-h-screen bg-slate-950 grid lg:grid-cols-2">
      <section className="auth-brand-panel bp-auth-brand-stage hidden lg:flex p-14 flex-col justify-between text-white bg-gradient-to-br from-slate-950 via-slate-900 to-amber-950">
        <span className="bp-auth-brand-glow" aria-hidden="true" />
        <span className="bp-auth-brand-glow bp-auth-brand-glow-secondary" aria-hidden="true" />
        <div className="bp-auth-stagger-1 relative flex items-center gap-3">
          <span className="grid h-11 w-11 place-items-center rounded-xl bg-amber-400 text-slate-950"><Palette /></span>
          <span className="text-xl font-bold">Bharath Apps</span>
        </div>
        <div className="relative max-w-xl">
          <p className="auth-brand-eyebrow bp-auth-stagger-2 text-amber-400 font-semibold tracking-wide uppercase text-sm">Business workspace</p>
          <PropertyStage3D
            variant="login"
            mediaQuery="(min-width: 1024px)"
            formProgress={formProgress}
            submitting={loading}
            hasError={Boolean(error)}
            service="painting"
            className="bp-auth-stagger-2 bp-auth-stage-box my-5"
          />
          <h1 className="bp-auth-stagger-3 text-5xl font-bold leading-tight mt-4 bp-ui-page-title">Manage every service project from lead to finish.</h1>
          <div className="bp-auth-stagger-4 mt-6 flex flex-wrap gap-2 text-xs font-semibold text-slate-200/90" aria-hidden="true">
            <span className="rounded-full border border-white/15 bg-white/10 px-3 py-1.5 backdrop-blur-xs">Photo Inspections</span>
            <span className="rounded-full border border-white/15 bg-white/10 px-3 py-1.5 backdrop-blur-xs">Multi-Trade Quotes</span>
            <span className="rounded-full border border-white/15 bg-white/10 px-3 py-1.5 backdrop-blur-xs">Work Orders &amp; Billing</span>
          </div>
        </div>
        <p className="bp-auth-stagger-4 relative text-sm text-slate-500">Bharath Apps Business Workspace</p>
      </section>

      <section className="bg-slate-50 flex items-center justify-center p-6">
        <div className="auth-form-card w-full max-w-md">
          <div className="lg:hidden flex items-center gap-3 mb-4 bp-auth-stagger-1">
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-slate-900 text-white"><Palette className="w-5 h-5" /></span>
            <span className="font-bold text-slate-900">Bharath Apps</span>
          </div>
          <PropertyStage3D
            variant="compact"
            mediaQuery="(max-width: 1023px)"
            formProgress={formProgress}
            submitting={loading}
            hasError={Boolean(error)}
            service="painting"
            className="lg:hidden mb-4 bp-auth-stage-compact"
          />
          <h2 className="bp-auth-stagger-1 text-3xl font-bold text-slate-950 bp-ui-section-heading">{t("auth:welcome")}</h2>
          <p className="bp-auth-stagger-2 text-slate-500 mt-2">{t("auth:signInHint")}</p>
          <div className="bp-auth-progress-track mt-4" aria-hidden="true">
            <div
              className={`bp-auth-progress-fill ${formProgress === 100 ? "is-complete" : ""} ${loading ? "is-submitting" : ""}`}
              style={{ width: `${Math.max(10, formProgress)}%` }}
            />
          </div>
          {location.state?.registered && <p className="mt-5 rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-700">Registration successful. Your verified profile, Bharath ID and QR badge are ready. Sign in to continue.</p>}
          {location.state?.customerRegistered && <p className="mt-5 rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-700">Customer account created. Sign in to open your messages.</p>}
          {location.state?.emailVerified && <p role="status" className="mt-5 rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-700">Email verified. Sign in to continue.</p>}
          {location.state?.passwordReset && <p className="mt-5 rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-700">Password reset successful. Sign in with your new password.</p>}

          {googleClientId && <div className="mt-8 bp-auth-stagger-2">
            <div ref={googleButtonRef} className="flex min-h-11 w-full justify-center" />
            <div className="my-5 flex items-center gap-3 text-xs font-semibold uppercase tracking-wider text-slate-400"><span className="h-px flex-1 bg-slate-200" /><span>or use mobile / email</span><span className="h-px flex-1 bg-slate-200" /></div>
          </div>}

          <form aria-busy={loading} onSubmit={handleSubmit} className={`${googleClientId ? "" : "mt-8"} space-y-5 bp-auth-stagger-3`}>
            <label className="bp-auth-field-row block text-sm font-semibold text-slate-700">
              <span className="flex items-center justify-between gap-2">
                <span>{t("auth:identifier")}</span>
                <span className={`bp-auth-field-badge ${hasIdentifier ? "is-visible" : ""}`} aria-hidden="true">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                </span>
              </span>
              <input aria-describedby="login-error" aria-invalid={Boolean(error)} disabled={loading} required type="text" autoComplete="username" autoCapitalize="none" spellCheck={false} value={identifier} onChange={(e) => setIdentifier(e.target.value)} placeholder={t("auth:identifierPlaceholder")} className="mt-2 w-full rounded-xl border border-slate-300 bg-white px-4 py-3.5 outline-none focus:border-slate-900 focus:ring-2 focus:ring-slate-200 bp-ui-control" />
            </label>
            <label className="bp-auth-field-row block text-sm font-semibold text-slate-700">
              <span className="flex items-center justify-between gap-2">
                <span>{t("password")}</span>
                <span className={`bp-auth-field-badge ${hasPassword ? "is-visible" : ""}`} aria-hidden="true">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                </span>
              </span>
              <span className="relative mt-2 block">
                <input aria-describedby="login-error" aria-invalid={Boolean(error)} disabled={loading} required type={showPassword ? "text" : "password"} autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Enter password" className="w-full rounded-xl border border-slate-300 bg-white py-3.5 pl-4 pr-12 outline-none focus:border-slate-900 focus:ring-2 focus:ring-slate-200 bp-ui-control" />
                <button type="button" onClick={() => setShowPassword((current) => !current)} aria-label={showPassword ? "Hide password" : "Show password"} title={showPassword ? "Hide password" : "Show password"} className="bp-auth-eye-btn absolute inset-y-0 right-1 grid w-11 place-items-center rounded-lg text-slate-500 hover:bg-slate-100 hover:text-slate-900 focus:outline-none focus:ring-2 focus:ring-slate-300 bp-ui-action">
                  {showPassword ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
                </button>
              </span>
            </label>
            <div className="text-right"><Link to="/forgot-password" className="text-sm font-semibold text-slate-700 hover:text-slate-950">Forgot password?</Link></div>
            <p id="login-error" role="alert" className={error ? "rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700" : "sr-only"}>{error}</p>
            <button disabled={loading} className="w-full rounded-xl bg-slate-950 px-5 py-3.5 font-semibold text-white flex items-center justify-center gap-2 hover:bg-slate-800 disabled:opacity-60 bp-ui-action">
               {loading ? t("auth:signingIn") : t("signIn")}{loading ? <LoaderCircle className="w-4 h-4 animate-spin" aria-hidden="true" /> : <ArrowRight className="bp-auth-submit-arrow w-4 h-4" aria-hidden="true" />}
            </button>
          </form>
          <p className="mt-6 text-center text-sm text-slate-500">New to Bharath Apps? <Link to="/register" className="font-semibold text-slate-950">Create an account</Link></p>
          <p className="mt-3 text-center text-sm text-slate-500">Need to finish email verification? <Link to="/verify-email" className="font-semibold text-slate-950">Verify your email</Link></p>
          <p className="mt-3 text-center text-sm text-slate-500">Are you a customer? <Link to="/customer-register" className="font-semibold text-slate-950">Create customer login</Link></p>
          <div className="signin-language mt-6 flex justify-center border-t border-slate-200 pt-4"><LanguageSelector /></div>
          <button type="button" onClick={() => { setSupportOpen(true); setSupportMessage(""); }} className="mx-auto mt-6 flex items-center gap-2 text-sm font-semibold text-[#176b9b] bp-ui-action"><LifeBuoy className="h-4 w-4" />Support Desk</button>
        </div>
      </section>
      {supportOpen && <Dialog title="Support Desk" description="Bharath Apps account support" icon={LifeBuoy} savedVersion={supportSavedVersion} onClose={() => setSupportOpen(false)} closeLabel="Close support form" size="md">{supportMessage && <p role="status" className="mb-4 rounded-xl bg-slate-50 p-3 text-sm">{supportMessage}</p>}<form onSubmit={submitSupport} className="space-y-4"><label className="block text-sm font-semibold">Registered mobile number<input required inputMode="tel" value={supportForm.mobile} onChange={e => setSupportForm({...supportForm,mobile:e.target.value})} className="mt-1.5 w-full rounded-xl border p-3 bp-ui-control" /></label><label className="block text-sm font-semibold">Subject<input required maxLength={180} value={supportForm.subject} onChange={e => setSupportForm({...supportForm,subject:e.target.value})} className="mt-1.5 w-full rounded-xl border p-3 bp-ui-control" /></label><label className="block text-sm font-semibold">How can we help?<textarea required maxLength={4000} rows={4} value={supportForm.description} onChange={e => setSupportForm({...supportForm,description:e.target.value})} className="mt-1.5 w-full rounded-xl border p-3 bp-ui-control" /></label><label className="block text-sm font-semibold">Attach an image or video (up to 10 MB)<input type="file" accept="image/*,video/*" onChange={e => setSupportForm({...supportForm,attachment:e.target.files?.[0] || null})} className="mt-1.5 block w-full text-sm" /></label><button disabled={loading} className="w-full rounded-xl bg-slate-950 p-3 font-semibold text-white disabled:opacity-60 bp-ui-action">{loading ? "Submitting..." : "Submit ticket"}</button></form></Dialog>}
    </main>
  );
}
