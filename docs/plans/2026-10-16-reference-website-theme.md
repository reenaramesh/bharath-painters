# Website theme from the supplied dashboard screenshots

The first screenshot supplied on 16 October is the approved visual reference. The second, with a cobalt sidebar and plain greeting, is the current version to replace. Earlier native-mobile candidates and the people pilot are not the reference.

Scope: the existing React website and installed web PWA. Preserve all current local changes, API contracts, route visibility, permissions, business calculations, drafts and contact flows. No native mobile changes, push or deployment.

## Design tokens

Plus Jakarta Sans, 14/16px supporting/body text, 20px section headings, responsive 28–32px page headings. Cool canvas #F5F7FC, white surfaces, ink #0F172A, purple #5740EC actions, navy #0D1736 navigation, pink #FB4B8B selected-nav marker. Spacing 4/8/12/16/20/24/32px. Controls 10px, cards/panels 16–20px radius. Light contact and ambient shadows. Keep success/warning/error semantics and explicit custom appearance settings.

## Implementation and verification

1. Save current edited source copies outside Git and capture representative baselines.
2. Update shared tokens, former default colour resolution, shell/sidebar and common headers/cards/forms/dialogs/tables. Preserve user-selected custom colours.
3. Restore the contractor greeting banner with locally stored service artwork, primary quotation action and service-category links to the existing catalogue. Keep all current live dashboard metrics and priority/approval information.
4. Exercise actual screens across roles at 360/390/430/768/1440px with isolated fixtures, including menu collapse/drawer, modal keyboard behaviour and custom themes. Review actual screenshots.
5. Run relevant existing Node tests, lint and production build with the local API proxy; document changed files, results and limits.

The visual reference does not authorize inventing payment statistics or hiding overdue follow-ups/profile completion. These remain driven by existing data.
