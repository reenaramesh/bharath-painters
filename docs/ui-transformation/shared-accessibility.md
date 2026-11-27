# Shared accessibility refinements

The shared `SearchableSelect` now exposes a named combobox and listbox with stable React-generated IDs, valid active-option references, selected-option state, and a visible keyboard highlight. Arrow keys move through filtered options; Enter selects the original string or numeric value. Focus stays in the input. Options are removed from the Tab sequence, Tab closes the list without trapping focus, and Escape closes an open list before the containing dialog receives Escape. Existing mouse selection, disabled/invalid styling, search filtering, and the 40-result cap remain in place.

Optional `id`, `aria-label`, and `aria-labelledby` props allow callers to associate their own labels. The placeholder supplies a fallback accessible name. Typing still clears the selected value through `onChange("")`; the controlled value echo no longer erases the first typed query. External selections still update the displayed label.

The Recovery Center operation form now uses the existing shared native `Dialog`, inheriting its focus entry/return, Escape handling, and body scroll lock. Operation handlers, API requests, role checks, ticket requirements, justification limits, confirmation flows, errors, pending submit disabling, and the Cancel action were preserved. Cancel remains available during pending work, as before.

## Verification

Ran `node --test src/components/SearchableSelect.test.mjs src/pages/SupportWorkspace.test.mjs` from `frontend`: 5 tests passed. Tests render the components and invoke their real handlers. They cover numeric keyboard selection, Arrow key wrapping, open/closed Escape propagation, Tab behavior, controlled typing, pointer selection, external value synchronization, disabled and invalid state, empty results, and Recovery Center dialog integration with required support ticket/justification and both close paths. The existing React renderer emits its upstream deprecation notice.

The Recovery Center test substitutes the shared Dialog at the component boundary; native browser focus behavior is owned by that existing component and is not asserted by this renderer test. No new packages, backend changes, or action permissions were introduced. Security review of this narrow change found no new input-to-privileged-operation paths: option labels remain React-escaped text and support action data handling is unchanged.

Focused lint passed with exit code 0: `node node_modules/oxlint/bin/oxlint src/components/SearchableSelect.jsx src/components/SearchableSelect.test.mjs src/pages/SupportWorkspace.jsx src/pages/SupportWorkspace.test.mjs`.
