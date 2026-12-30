import assert from "node:assert/strict";
import test from "node:test";
import {
  buildInquiryQuery,
  buildListingQuery,
  buildQuotationQuery,
  extractClientHubError,
  formatFileSize,
  formatHubINR,
  normalizeDomainInput,
  quotationStatusMeta,
  resolveClientMediaUrl,
  workspaceStatusMeta,
} from "./clientHubHelpers.js";

test("buildInquiryQuery drops empty parameters and trims strings", () => {
  assert.equal(buildInquiryQuery({}), "");
  assert.equal(
    buildInquiryQuery({ promotion_status: "PROMOTED", source: " calculator ", q: "   ", page: 2 }),
    "?promotion_status=PROMOTED&source=calculator&page=2",
  );
});

test("buildListingQuery formats listing filters cleanly", () => {
  assert.equal(buildListingQuery({ listing_type: "", status: "  " }), "");
  assert.equal(
    buildListingQuery({ listing_type: "GALLERY_ITEM", status: "published", q: "Teak", page_size: 25 }),
    "?listing_type=GALLERY_ITEM&status=published&q=Teak&page_size=25",
  );
});

test("extractClientHubError formats 409 conflict, DRF fields, and HTML safely", () => {
  assert.match(
    extractClientHubError({ response: { status: 409, data: { detail: "Catalog updated elsewhere." } } }),
    /Catalog updated elsewhere/,
  );
  assert.match(
    extractClientHubError({ response: { status: 409, data: {} } }),
    /Reload the latest version/,
  );
  assert.equal(
    extractClientHubError({ response: { status: 400, data: { owner_user: ["Wrong workspace."] } } }),
    "owner_user: Wrong workspace.",
  );
  assert.equal(
    extractClientHubError({ response: { status: 500, data: "<html>Server Error</html>" } }, "Fallback msg"),
    "Fallback msg",
  );
});

test("workspaceStatusMeta and normalizeDomainInput handle approval statuses and URLs", () => {
  assert.deepEqual(workspaceStatusMeta("PENDING_APPROVAL"), { label: "Pending Approval", tone: "warning" });
  assert.deepEqual(workspaceStatusMeta("ACTIVE"), { label: "Active", tone: "success" });
  assert.deepEqual(workspaceStatusMeta("REJECTED"), { label: "Changes Needed", tone: "danger" });
  assert.equal(normalizeDomainInput("  https://HomeRefix.IN/quotes/new  "), "homerefix.in");
  assert.equal(normalizeDomainInput("example.com."), "example.com");
});

test("resolveClientMediaUrl maps /media uploads safely and blocks unsafe schemes", () => {
  assert.equal(resolveClientMediaUrl("/media/abc.webp"), "/images/uploads/abc.webp");
  assert.equal(resolveClientMediaUrl("/media/work_photos/secret.jpg"), "");
  assert.equal(resolveClientMediaUrl("/images/real-projects/homerefix-project-001.jpg"), "/images/real-projects/homerefix-project-001.jpg");
  assert.equal(resolveClientMediaUrl("https://cdn.example.com/a.jpg"), "https://cdn.example.com/a.jpg");
  assert.equal(resolveClientMediaUrl("javascript:alert(1)"), "");
  assert.equal(resolveClientMediaUrl("//evil.example/x.jpg"), "");
});

test("buildQuotationQuery, quotationStatusMeta, and format helpers work cleanly", () => {
  assert.equal(buildQuotationQuery({ status: "sent", q: "HR-EST", inquiry: " 4 " }), "?status=sent&inquiry=4&q=HR-EST");
  assert.deepEqual(quotationStatusMeta("accepted"), { label: "Accepted", tone: "success" });
  assert.equal(formatHubINR(78180), "₹78,180");
  assert.equal(formatFileSize(2048), "2 KB");
});
