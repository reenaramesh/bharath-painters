import { useEffect } from "react";

const FIELD_SELECTOR = "input, select, textarea";
const CONTAINER_SELECTOR = "label, .bp-field";
const TILT_SELECTOR =
  ".bp-stat-card, .contractor-attention-row, .crm-visit-card, .bp-dashboard-shortcut, .contractor-service-grid > a, .contractor-tools-grid > a, .customer-quick-action, .employee-quick-actions > a";

/**
 * Lightweight, non-intrusive form-filling & 3D tilt motion observer.
 * Toggles transient data-* attributes on user focus, input, invalid events,
 * and fine-pointer hover tilt without stealing focus or mutating React state.
 */
export default function GlobalMotionEffects() {
  useEffect(() => {
    const media = window.matchMedia?.("(prefers-reduced-motion: reduce)");
    const finePointer = window.matchMedia?.("(hover: hover) and (pointer: fine)");
    const timers = new WeakMap();
    let tiltFrame = 0;
    let activeTiltEl = null;

    const pulseAttr = (el, attr, ms = 300) => {
      if (!el || media?.matches) return;
      const existing = timers.get(el)?.[attr];
      if (existing) window.clearTimeout(existing);
      el.setAttribute(attr, "true");
      const timerId = window.setTimeout(() => {
        el.removeAttribute(attr);
      }, ms);
      timers.set(el, { ...(timers.get(el) || {}), [attr]: timerId });
    };

    const clearTilt = (el) => {
      if (!el) return;
      el.removeAttribute("data-bp-tilting");
      el.style.removeProperty("--bp-rx");
      el.style.removeProperty("--bp-ry");
    };

    const handleFocusIn = (event) => {
      const target = event.target;
      if (!(target instanceof Element) || !target.matches(FIELD_SELECTOR)) return;
      target.closest(CONTAINER_SELECTOR)?.setAttribute("data-bp-focus", "true");
    };

    const handleFocusOut = (event) => {
      const target = event.target;
      if (!(target instanceof Element) || !target.matches(FIELD_SELECTOR)) return;
      target.closest(CONTAINER_SELECTOR)?.removeAttribute("data-bp-focus");
    };

    const handleInput = (event) => {
      const target = event.target;
      if (!(target instanceof Element) || !target.matches(FIELD_SELECTOR)) return;
      pulseAttr(target, "data-bp-typing", 280);
      const container = target.closest(CONTAINER_SELECTOR);
      if (container) pulseAttr(container, "data-bp-typing", 280);
    };

    const handleInvalid = (event) => {
      const target = event.target;
      if (!(target instanceof Element) || !target.matches(FIELD_SELECTOR)) return;
      pulseAttr(target, "data-bp-shake", 420);
      const form = target.closest("form");
      if (form) pulseAttr(form, "data-bp-shake", 420);
    };

    const handlePointerMove = (event) => {
      if (media?.matches || !finePointer?.matches) return;
      const target = event.target;
      if (!(target instanceof Element)) return;
      const card = target.closest(TILT_SELECTOR);
      if (activeTiltEl && activeTiltEl !== card) clearTilt(activeTiltEl);
      if (!card) {
        activeTiltEl = null;
        return;
      }
      activeTiltEl = card;
      const clientX = event.clientX;
      const clientY = event.clientY;
      window.cancelAnimationFrame(tiltFrame);
      tiltFrame = window.requestAnimationFrame(() => {
        const rect = card.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        const px = (clientX - rect.left) / rect.width - 0.5;
        const py = (clientY - rect.top) / rect.height - 0.5;
        const rx = (-py * 5.2).toFixed(2);
        const ry = (px * 5.2).toFixed(2);
        card.setAttribute("data-bp-tilting", "true");
        card.style.setProperty("--bp-rx", `${rx}deg`);
        card.style.setProperty("--bp-ry", `${ry}deg`);
      });
    };

    const handlePointerOut = (event) => {
      if (!activeTiltEl) return;
      const related = event.relatedTarget;
      if (!(related instanceof Node) || !activeTiltEl.contains(related)) {
        clearTilt(activeTiltEl);
        activeTiltEl = null;
      }
    };

    const alertObserver = new MutationObserver((mutations) => {
      if (media?.matches) return;
      for (const mutation of mutations) {
        const node = mutation.target instanceof Element ? mutation.target : mutation.target.parentElement;
        const alertEl = node?.closest?.('[role="alert"]');
        if (alertEl && !alertEl.classList.contains("sr-only") && alertEl.textContent?.trim()) {
          pulseAttr(alertEl, "data-bp-shake", 420);
        }
      }
    });

    document.addEventListener("focusin", handleFocusIn, true);
    document.addEventListener("focusout", handleFocusOut, true);
    document.addEventListener("input", handleInput, true);
    document.addEventListener("change", handleInput, true);
    document.addEventListener("invalid", handleInvalid, true);
    document.addEventListener("pointermove", handlePointerMove, { passive: true });
    document.addEventListener("pointerout", handlePointerOut, { passive: true });
    alertObserver.observe(document.body, {
      childList: true,
      subtree: true,
      characterData: true,
      attributes: true,
      attributeFilter: ["class"],
    });

    return () => {
      window.cancelAnimationFrame(tiltFrame);
      clearTilt(activeTiltEl);
      document.removeEventListener("focusin", handleFocusIn, true);
      document.removeEventListener("focusout", handleFocusOut, true);
      document.removeEventListener("input", handleInput, true);
      document.removeEventListener("change", handleInput, true);
      document.removeEventListener("invalid", handleInvalid, true);
      document.removeEventListener("pointermove", handlePointerMove);
      document.removeEventListener("pointerout", handlePointerOut);
      alertObserver.disconnect();
    };
  }, []);

  return null;
}
