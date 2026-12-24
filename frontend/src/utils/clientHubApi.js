import api from "../api/client.js";
import { buildInquiryQuery, buildListingQuery, cleanQuery, extractClientHubError } from "./clientHubHelpers.js";

export { buildInquiryQuery, buildListingQuery, extractClientHubError };

const BASE = "/client-hub/workspaces";

export const listWorkspaces = () => api.get(`${BASE}/`).then((r) => r.data);
export const getWorkspace = (slug) => api.get(`${BASE}/${encodeURIComponent(slug)}/`).then((r) => r.data);
export const updateWorkspace = (slug, payload) =>
  api.patch(`${BASE}/${encodeURIComponent(slug)}/`, payload).then((r) => r.data);

export const listInquiries = (slug, filters = {}) =>
  api.get(`${BASE}/${encodeURIComponent(slug)}/inquiries/${buildInquiryQuery(filters)}`).then((r) => r.data);
export const promoteInquiry = (slug, id, payload = {}) =>
  api.post(`${BASE}/${encodeURIComponent(slug)}/inquiries/${id}/promote/`, payload).then((r) => r.data);
export const markInquirySpam = (slug, id) =>
  api.post(`${BASE}/${encodeURIComponent(slug)}/inquiries/${id}/spam/`).then((r) => r.data);

export const getPricingCatalog = (slug) =>
  api.get(`${BASE}/${encodeURIComponent(slug)}/pricing-catalog/`).then((r) => r.data);
export const savePricingCatalog = (slug, catalog, revision) =>
  api
    .put(`${BASE}/${encodeURIComponent(slug)}/pricing-catalog/`, {
      catalog,
      revision,
    })
    .then((r) => r.data);

export const listDirectoryUsers = (slug, filters = {}) =>
  api.get(`${BASE}/${encodeURIComponent(slug)}/users/${cleanQuery(filters)}`).then((r) => r.data);

export const listListings = (slug, filters = {}) =>
  api.get(`${BASE}/${encodeURIComponent(slug)}/listings/${buildListingQuery(filters)}`).then((r) => r.data);
export const createListing = (slug, payload) =>
  api.post(`${BASE}/${encodeURIComponent(slug)}/listings/`, payload).then((r) => r.data);
export const updateListing = (slug, id, payload) =>
  api.patch(`${BASE}/${encodeURIComponent(slug)}/listings/${id}/`, payload).then((r) => r.data);
export const deleteListing = (slug, id) =>
  api.delete(`${BASE}/${encodeURIComponent(slug)}/listings/${id}/`).then((r) => r.data);

export const listApiKeys = (slug) =>
  api.get(`${BASE}/${encodeURIComponent(slug)}/api-keys/`).then((r) => r.data);
export const createApiKey = (slug, payload) =>
  api.post(`${BASE}/${encodeURIComponent(slug)}/api-keys/`, payload).then((r) => r.data);
export const revokeApiKey = (slug, id) =>
  api.post(`${BASE}/${encodeURIComponent(slug)}/api-keys/${id}/revoke/`).then((r) => r.data);

export const listMembers = (slug) =>
  api.get(`${BASE}/${encodeURIComponent(slug)}/members/`).then((r) => r.data);
export const upsertMember = (slug, payload) =>
  api.post(`${BASE}/${encodeURIComponent(slug)}/members/`, payload).then((r) => r.data);

export const listWebhooks = (slug) =>
  api.get(`${BASE}/${encodeURIComponent(slug)}/webhooks/`).then((r) => r.data);
export const createWebhook = (slug, payload) =>
  api.post(`${BASE}/${encodeURIComponent(slug)}/webhooks/`, payload).then((r) => r.data);
export const deleteWebhook = (slug, id) =>
  api.delete(`${BASE}/${encodeURIComponent(slug)}/webhooks/${id}/`).then((r) => r.data);

export const listAuditLogs = (slug, filters = {}) =>
  api.get(`${BASE}/${encodeURIComponent(slug)}/audit/${cleanQuery(filters)}`).then((r) => r.data);
