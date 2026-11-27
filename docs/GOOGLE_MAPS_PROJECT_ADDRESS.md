# Completed project address lookup

Contractors can paste a Google Maps **place** share link in **Completed Projects**, select **Fetch address**, review the result, then select **Use this address**. The name, site address, city and PIN remain editable before saving. The PIN is stored separately and appears on the digital card and its PDF.

To enable live lookup, sign in as an administrator and open **API Settings** in the sidebar. Paste a Google Maps key there. Enable **Places API (New)** and billing in the Google Cloud project, with key restrictions appropriate to the backend. The saved key is encrypted in the database and cannot be read back from the admin page. An existing server-side `GOOGLE_MAPS_API_KEY` environment variable remains a fallback when no admin key is saved. Never put the key in the frontend environment.

Run migrations `accounts.0029_completed_project_pincode` and `quotations.0102_platform_integration_secret` on the deployment database before using this feature. Keep `DJANGO_SECRET_KEY` stable across deployments; changing it makes the encrypted admin key unreadable, so the administrator would have to enter the key again. The API Settings page can replace or remove the saved key and records each change in the support audit log without recording the key value.

Some share links point only to a map pin or lack a postal code. In those cases the form keeps the existing manual entry fields. Google Maps may return a nearby place instead of the intended building, so the contractor must confirm the result before using it.

## Short-link connectivity repair — 22 October 2026

Read-only network diagnostics found that this development computer resolved both `maps.app.goo.gl` and `goo.gl` to `49.44.79.236`, where HTTPS connections timed out. Google's public DNS returned Google addresses instead; a direct connection with the correct hostname and certificate verification reached Google. Google Search and the Places API were reachable, and a Maps API key was configured. The failure occurred before the address API request.

The backend now attempts a Google DNS-over-HTTPS fallback after a normal short-link connection failure. This is limited to the two existing allowlisted short-link domains, selects a public IPv4 address, and preserves the original hostname for HTTPS certificate verification and the Host header. It does not change system DNS, bypass configured proxies, retry certificate failures, or send the Maps API key to the DNS resolver. Existing CA-bundle environment settings remain respected. Each short-link redirect is validated before use, with a maximum of three redirects; failures offer a full-link/manual-entry workaround.

Implementation has received static review only. Automated tests and the end-to-end lookup with the user's failing link remain pending for the combined verification round, as requested.
