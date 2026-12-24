import assert from "node:assert/strict";
import test from "node:test";
import {
  buildInquiryQuery,
  buildListingQuery,
  extractClientHubError,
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
