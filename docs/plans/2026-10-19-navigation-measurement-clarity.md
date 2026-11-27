# Stable navigation and measurement PDF clarity

User-authorized fixes: keep sidebar position/state while navigating and reveal the current page's group; make typed menu-search text white; group measurement additions/deductions and explain resulting net areas in the PDF.

Root cause: AppRoutes keys its outer error boundary by pathname, remounting DashboardLayout/Sidebar on every route. Generic control styling also overrides the search input colour. Existing PDF opening rows display measured area but do not reconcile effective percentage deductions, additions and net totals beside those rows.

1. Add regression tests for healthy boundary state preservation and failure recovery on route change, plus PDF reconciliation with percentage/reference/linked adjustments and per-surface zero floors.
2. Replace boundary remounting with error-only reset; isolate page loading/error state inside the persistent layout. Keep active link visible without resetting sidebar scroll, and scope white search colour.
3. Group PDF adjustments by room with target, measured calculation and signed applied value. Add room and overall gross-minus-deductions-plus-additions reconciliation using existing authoritative surface values. Keep current summaries and saved measurement scope. Explain any zero-floor correction and preserve fractional areas.
4. Run focused backend/frontend regressions, actual navigation browser checks, render example PDFs and inspect mobile/desktop and PDF captures. Preserve business data and stop owned test services.
