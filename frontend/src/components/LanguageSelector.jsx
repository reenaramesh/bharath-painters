import { useId, useState } from "react";
import { ChevronDown } from "lucide-react";
import { languages, useLanguage } from "../i18n/LanguageContext";
import useAuth from "../context/useAuth";
import api from "../api/client";

const COMPACT_CODES = { en: "EN", te: "తె", kn: "ಕ", hi: "हि", ta: "த" };

export default function LanguageSelector({ compact = false }) {
  const id = useId();
  const { language, setLanguage, t } = useLanguage();
  const { user, refreshUser } = useAuth();
  const [message, setMessage] = useState(null);
  const [saving, setSaving] = useState(false);
  const currentEntry = languages.find(([code]) => code === language) || languages[0];
  const shortCode = COMPACT_CODES[currentEntry[0]] || currentEntry[0].toUpperCase();

  async function change(value) {
    setLanguage(value); setMessage(null);
    if (!user) return;
    setSaving(true);
    try {
      await api.patch("/accounts/me/", { preferred_language: value });
      await refreshUser(); setMessage({ key: "languageSaved" });
    } catch { setMessage({ key: "languageSaveFailed" }); }
    finally { setSaving(false); }
  }

  if (compact) {
    return (
      <div className="bp-topbar-lang-wrap relative shrink-0">
        <label htmlFor={id} className="sr-only">{t("language")}</label>
        <div className="bp-topbar-lang-pill inline-flex min-h-11 items-center gap-0.5 rounded-xl border border-[var(--bp-line,rgb(203_213_225))] bg-[var(--bp-card,#fff)] px-2 text-xs font-bold text-[var(--bp-ink,#0f172a)] shadow-2xs sm:gap-1 sm:px-3 sm:text-sm">
          <span className="sm:hidden" aria-hidden="true">{shortCode}</span>
          <span className="hidden whitespace-nowrap sm:inline" aria-hidden="true">{currentEntry[1]}</span>
          <ChevronDown className="h-3.5 w-3.5 shrink-0 opacity-70" aria-hidden="true" />
        </div>
        <select
          id={id}
          aria-label={t("language")}
          value={language}
          disabled={saving}
          onChange={(event) => change(event.target.value)}
          className="bp-topbar-lang-select absolute inset-0 h-full w-full cursor-pointer opacity-0 !text-[16px]"
        >
          {languages.map(([code, nativeName]) => <option key={code} value={code}>{nativeName}</option>)}
        </select>
        <p role="status" aria-live="polite" className="sr-only">{message ? t(message.key) : ""}</p>
      </div>
    );
  }

  return <div className="space-y-1">
    <label htmlFor={id} className="block text-sm font-semibold">{t("language")}</label>
    <select id={id} value={language} disabled={saving} onChange={(event) => change(event.target.value)} className="min-h-11 rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#176b9b] bp-ui-control">
      {languages.map(([code, nativeName]) => <option key={code} value={code}>{nativeName}</option>)}
    </select>
    
    <p role="status" aria-live="polite" className="text-xs text-slate-600">{message ? t(message.key) : ""}</p>
  </div>;
}
