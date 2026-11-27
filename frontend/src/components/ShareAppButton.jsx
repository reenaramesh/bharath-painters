import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Share2, X } from "lucide-react";

export default function ShareAppButton({ shortcut = false, collapsed = false, sidebar = false, compact = false }) {
  const [message, setMessage] = useState("");
  const dialogRef = useRef(null);
  useEffect(() => {
    if (!message) return undefined;
    const previousFocus = document.activeElement;
    dialogRef.current?.querySelector("button")?.focus();
    const handleKey = (event) => {
      if (event.key === "Escape") { event.preventDefault(); setMessage(""); }
      if (event.key !== "Tab") return;
      const elements = [...dialogRef.current.querySelectorAll("button, input")];
      const first = elements[0], last = elements.at(-1);
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
    };
    document.addEventListener("keydown", handleKey);
    return () => { document.removeEventListener("keydown", handleKey); previousFocus?.focus(); };
  }, [message]);
  const appUrl = window.location.origin;

  async function shareApp() {
    try {
      if (navigator.share) {
        await navigator.share({ title: "Bharath Apps", text: "Join Bharath Apps. Open this link on your phone and install the app.", url: appUrl });
      } else if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(appUrl);
        setMessage("Application link copied. You can paste it in any app.");
      } else {
        setMessage("Copy the application link below to share it.");
      }
    } catch (error) {
      if (error?.name !== "AbortError") setMessage("Copy the application link below to share it.");
    }
  }

  return <>
    <button type="button" onClick={shareApp} title="Share App" aria-label="Share App" className={(sidebar ? `ws-nav-link ${collapsed || compact ? "ws-nav-icon" : ""}` : shortcut ? "bp-dashboard-shortcut" : "flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-[13px] font-semibold text-indigo-700 hover:bg-indigo-50") + " bp-ui-action"}>
      {shortcut ? <><span className="bp-shortcut-icon"><Share2 aria-hidden="true" strokeWidth={1.8} /></span><span className="bp-shortcut-label">Share App</span></> : <><Share2 className="h-5 w-5 shrink-0" /><span className={sidebar ? (collapsed ? "ws-nav-tooltip" : compact ? "sr-only" : "ws-nav-label") : collapsed ? "lg:hidden" : ""}>Share App</span></>}
    </button>
    {message && createPortal(<div ref={dialogRef} data-share-app-dialog className="fixed inset-0 z-[110] grid place-items-center bg-slate-950/55 p-4" role="dialog" aria-modal="true" aria-label="Share Bharath Apps">
      <div className="w-full max-w-sm rounded-3xl bg-white p-5 shadow-2xl">
        <div className="flex items-center justify-between gap-4"><h2 className="font-bold text-slate-900 bp-ui-section-heading">Share App</h2><button type="button" onClick={() => setMessage("")} aria-label="Close sharing" className="rounded-full bg-slate-100 p-2 bp-ui-icon-action"><X className="h-4 w-4" /></button></div>
        <p role="status" className="mt-3 text-sm text-slate-600">{message}</p>
        <input aria-label="Application link" readOnly value={appUrl} onFocus={(event) => event.target.select()} className="mt-3 w-full rounded-xl border p-3 text-sm text-slate-900 bp-ui-control" />
        <button type="button" onClick={() => setMessage("")} className="mt-4 w-full rounded-xl bg-slate-950 px-4 py-3 text-sm font-semibold text-white bp-ui-action">Done</button>
      </div>
    </div>, document.body)}
  </>;
}
