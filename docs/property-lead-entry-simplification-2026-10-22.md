# Property entry and new-customer source fields

Implemented locally on 22 October 2026. **Runtime verification is pending:** no tests, builds, linters, browser walkthroughs or database changes were run for this batch, as requested.

## Property entry

The shared property form now presents required property/project name and address first. A preselected customer appears as a name/phone summary. Without a customer context, it displays up to two recent contact cards with names and phone numbers, plus **Find customer** using the same searchable saved-contact popup as Leads. The old owner search box, recent-name chips and overlapping dropdown are removed. Restricted/disabled recent contacts cannot be selected. Save is unavailable until a customer is chosen. An owner chosen on that screen can be changed before saving, while context-selected and existing property owners stay fixed.

Property/project name is now also the apartment/community search field. Users can choose a suggestion to autofill location details or keep a manually entered name. The separate apartment field is removed. Suggestions support arrow keys, Enter and Escape, and outdated responses are ignored.

The main fields are ordered: **Property/project name**, **Flat / Block / Tower** (optional), **Address**, then **City** and **Pincode**. Maps lookup, property type and measurement unit remain under collapsed **More details — optional**. The Area calculation type control is removed; stored measurement types and existing defaults remain intact.

Existing flat and block values are shown together and submitted unchanged unless this combined field is edited. New/edited text uses a comma to separate flat and block details, respecting the existing 50/100-character API limits without a schema change; a longer single block name uses the existing block field. Property detail displays the same combined label.

The complete form state is retained when collapsed and during editing. Existing Other/Interior defaults, contractor-preferred units and saved-measurement unit locking remain in place. A delayed preference response does not overwrite a unit the user has already chosen.

The header and Save/Cancel area remain outside the scrolling fields. Quotation popup sizing accommodates this layout. Structured property errors now reach the dialog in Properties, Property detail and Quotation builder. Hidden optional fields expand for matching API errors or native validation errors. Keyboard focus includes the disclosure summary and moves to the property name after choosing an owner.

Customer-profile Add property links already use the shared Properties entry point, so they receive the same form. No additional property form or API route is introduced.

## Lead sources

New lead keeps source fields visible only when its Add customer save successfully adds a contact to the current contractor. This includes reusing a shared customer identity first saved by another contractor. A saved-contact selection or duplicate-save response does not qualify as new.

Existing selections submit `EXISTING_CUSTOMER` and blank `source_detail`, even if stale form values were present. A different customer or a change between new/existing selection clears source inputs. Reopening lead creation treats saved contacts as existing. Previously recorded sources, lead editing/reporting, identity/ownership restrictions and existing-enquiry checks are unchanged.

## Combined verification checklist — pending

- Add property through Properties, customer profile and Quotation builder; edit through Property detail.
- Confirm name/address-only initial view, customer summary/selection and fixed Save/Cancel controls at desktop/mobile sizes.
- Confirm two recent contact cards (or all available when fewer than two), Find customer search/selection, no overlapping owner dropdown, restricted contact handling, and focus/scroll restoration when closing the contact popup over the property form.
- Expand/collapse optional fields, save and reopen; confirm saved values, Maps/apartment autofill and manual address entry.
- Confirm a single property-name field offers apartment suggestions, supports keyboard selection and permits a manual name when the directory is unavailable.
- Confirm the combined flat/block field preserves untouched legacy values, saves edited comma-separated details, handles empty/long inputs, and displays consistently without duplication in property lists/documents.
- Confirm contractor unit preference, user-chosen unit preservation and measurement-unit locking.
- Confirm native hidden-field validation and API field errors expand optional details without losing entered values.
- Confirm source fields are required/visible for a newly saved contractor contact, including a shared phone identity from another contractor.
- Confirm Find customer, phone lookup of a saved contact and `already_saved: true` use Existing Customer with empty source details.
- Switch between new and existing customers; confirm source data cannot carry into another customer's lead.
- Confirm creation retries, duplicate races, restricted contacts and two-contractor isolation remain enforced.

Existing scripts `qa/application_properties_projects_check.py` and `qa/lead_workspace_check.py` were updated for the new labels and saved-customer source behaviour; **they have not been run**. All other frontend/backend and browser regressions remain for the combined verification round.
