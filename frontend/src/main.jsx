import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import "./i18n/fonts.css";
import App from "./App.jsx";
import "./styles/reference-theme.css";
import "./styles/role-dashboards.css";
import "./styles/contractor-saas-pilot.css";
import "./styles/premium-system.css";
import "./styles/premium-roles.css";
import "./styles/premium-auth.css";
import "./styles/swiss-obsidian-theme.css";
import "./styles/motion-system.css";
import { AuthProvider } from "./context/AuthContext.jsx";
import { LanguageProvider } from "./i18n/LanguageContext.jsx";
import { installPopupInputProtection } from "./utils/popupInputProtection.js";
import { supportedScripts, transliterate } from "./i18n/transliterate.js";

const popupLabels = {
  close: supportedScripts.map(language => transliterate("Close", language)),
  cancel: supportedScripts.map(language => transliterate("Cancel", language)),
};
const releasePopupProtection = installPopupInputProtection(document, window, {getLabels:()=>popupLabels});
document.body.classList.add("bp-ui", "bp-premium-ui");
try {
  const savedTheme = localStorage.getItem("bp-theme-mode");
  if (savedTheme === "obsidian" || savedTheme === "swiss") {
    document.documentElement.dataset.bpTheme = savedTheme;
  }
} catch {
  /* ignore storage failures */
}
if (import.meta.hot) import.meta.hot.dispose(releasePopupProtection);

if ("serviceWorker" in navigator && import.meta.env.PROD) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch((error) => {
      console.warn("Bharath Apps service worker registration failed.", error);
    });
  });
}

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <AuthProvider><LanguageProvider><App /></LanguageProvider></AuthProvider>
  </StrictMode>
);
