import io
import json
import tempfile
import time
from pathlib import Path
from unittest.mock import MagicMock, patch
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from accounts.models import BharathUser
from quotations.models import Customer, Lead, SavedCustomerContact
from .checks import is_safe_webhook_target, webhook_url_error
from .crypto import (
    decrypt_secret,
    encrypt_secret,
    generate_api_key,
    generate_hmac_secret,
    sign_payload,
    verify_hmac_signature,
)
from .models import (
    ClientApiKey,
    ClientDirectoryUser,
    ClientInquiry,
    ClientLeadAttribution,
    ClientListing,
    ClientMembership,
    ClientPricingCatalog,
    ClientWebhookEndpoint,
    ClientWorkspace,
)
from .webhooks import _deliver


@override_settings(ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"])
class ClientHubTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = BharathUser.objects.create_superuser(
            mobile="9000000001", email="admin@bharath.test", password="StrongPassword!1"
        )
        cls.hr_owner = BharathUser.objects.create_user(
            mobile="9000000002", email="hr@homerefix.test", password="StrongPassword!1",
            role=BharathUser.Roles.CONTRACTOR, is_verified=True, verification_status="VERIFIED",
        )
        cls.tp_owner = BharathUser.objects.create_user(
            mobile="9000000003", email="tp@praxis.test", password="StrongPassword!1",
            role=BharathUser.Roles.CONTRACTOR, is_verified=True, verification_status="VERIFIED",
        )
        cls.hr_viewer = BharathUser.objects.create_user(
            mobile="9000000004", email="viewer@homerefix.test", password="StrongPassword!1",
            role=BharathUser.Roles.CONTRACTOR, is_verified=True, verification_status="VERIFIED",
        )
        cls.homerefix = ClientWorkspace.objects.create(
            slug="homerefix", name="HomeRefix", owner_contractor=cls.hr_owner, default_city="Bangalore",
        )
        cls.techypraxis = ClientWorkspace.objects.create(
            slug="techypraxis", name="TechyPraxis", owner_contractor=cls.tp_owner, default_city="Bangalore",
        )
        ClientMembership.objects.create(client=cls.homerefix, user=cls.hr_viewer, role=ClientMembership.Role.VIEWER)

        cls.hr_raw_key, hr_prefix, hr_hash = generate_api_key()
        cls.hr_hmac = generate_hmac_secret()
        cls.hr_key = ClientApiKey.objects.create(
            client=cls.homerefix,
            name="HomeRefix server",
            key_prefix=hr_prefix,
            key_hash=hr_hash,
            hmac_ciphertext=encrypt_secret(cls.hr_hmac),
            hmac_hint=cls.hr_hmac[-4:],
            require_hmac=True,
            scopes=list(ClientApiKey.VALID_SCOPES),
        )
        cls.tp_raw_key, tp_prefix, tp_hash = generate_api_key()
        cls.tp_hmac = generate_hmac_secret()
        cls.tp_key = ClientApiKey.objects.create(
            client=cls.techypraxis,
            name="TechyPraxis server",
            key_prefix=tp_prefix,
            key_hash=tp_hash,
            hmac_ciphertext=encrypt_secret(cls.tp_hmac),
            hmac_hint=cls.tp_hmac[-4:],
            require_hmac=True,
            scopes=list(ClientApiKey.VALID_SCOPES),
        )

    def _signed_headers(self, raw_key, secret, body_bytes, ts=None, extra=None):
        timestamp = str(int(time.time() if ts is None else ts))
        headers = {
            "HTTP_X_CLIENT_KEY": raw_key,
            "HTTP_X_CLIENT_TIMESTAMP": timestamp,
            "HTTP_X_CLIENT_SIGNATURE": sign_payload(secret, timestamp, body_bytes),
        }
        if extra:
            headers.update(extra)
        return headers

    def _post_signed(self, url, payload, raw_key, secret, ts=None, extra=None):
        client = APIClient()
        body = json.dumps(payload).encode("utf-8")
        return client.post(
            url,
            data=body,
            content_type="application/json",
            **self._signed_headers(raw_key, secret, body, ts=ts, extra=extra),
        )

    def test_lead_intake_idempotent_and_promotes_with_calculator_scope(self):
        payload = {
            "id": "hr-enq-1001",
            "name": "Ravi Kumar",
            "phone": "9845012345",
            "email": "ravi@example.com",
            "service": "Interior Painting",
            "propertyType": "2 BHK",
            "carpetArea": "1100 sq.ft",
            "locality": "Whitefield",
            "source": "calculator",
            "calculatorScope": {
                "surfaceScope": "walls_and_ceiling",
                "productName": "Nippon Matex Gold",
                "coatLabel": "2 Coats",
                "totalPaintableSqFt": 2800,
                "netTotal": 38500,
            },
            "selectedShades": {"main": "Morning Fog", "accent": "Terracotta"},
            "attribution": {"utmSource": "google", "utmCampaign": "blr-painting", "gclid": "G123"},
        }
        resp = self._post_signed("/api/client-hub/intake/homerefix/leads/", payload, self.hr_raw_key, self.hr_hmac)
        self.assertEqual(resp.status_code, 201, resp.data)
        self.assertEqual(resp.data["promotion_status"], "PROMOTED")

        # Duplicate replay returns 200 without duplicating Customer or Lead.
        replay = self._post_signed("/api/client-hub/intake/homerefix/leads/", payload, self.hr_raw_key, self.hr_hmac)
        self.assertEqual(replay.status_code, 200)
        self.assertFalse(replay.data["created"])
        self.assertEqual(ClientInquiry.objects.filter(client=self.homerefix).count(), 1)
        self.assertEqual(Customer.objects.filter(normalized_mobile="+919845012345").count(), 1)
        lead = Lead.objects.get(pk=resp.data["lead_id"])
        self.assertIn("Nippon Matex Gold", lead.description)
        self.assertIn("Morning Fog", lead.description)
        attr = ClientLeadAttribution.objects.get(lead=lead)
        self.assertEqual(attr.gclid, "G123")
        self.assertEqual(attr.utm_campaign, "blr-painting")

    def test_shared_phone_stays_isolated_between_clients(self):
        self._post_signed(
            "/api/client-hub/intake/homerefix/leads/",
            {"id": "hr-1", "name": "Priya HR", "phone": "9845099999", "locality": "Indiranagar", "notes": "HR private note"},
            self.hr_raw_key, self.hr_hmac,
        )
        self._post_signed(
            "/api/client-hub/intake/techypraxis/leads/",
            {"id": "tp-1", "name": "Priya TP", "phone": "9845099999", "locality": "Koramangala", "notes": "TP private note"},
            self.tp_raw_key, self.tp_hmac,
        )
        self.assertEqual(Customer.objects.filter(normalized_mobile="+919845099999").count(), 1)
        hr_contact = SavedCustomerContact.objects.get(contractor=self.hr_owner)
        tp_contact = SavedCustomerContact.objects.get(contractor=self.tp_owner)
        self.assertEqual(hr_contact.details["notes"], "HR private note")
        self.assertEqual(tp_contact.details["notes"], "TP private note")

        # HomeRefix viewer cannot read TechyPraxis workspace data.
        viewer_client = APIClient()
        viewer_client.force_authenticate(self.hr_viewer)
        self.assertEqual(viewer_client.get("/api/client-hub/workspaces/homerefix/inquiries/").status_code, 200)
        self.assertEqual(viewer_client.get("/api/client-hub/workspaces/techypraxis/inquiries/").status_code, 403)

    def test_email_only_inquiry_stages_then_promotes_with_phone(self):
        resp = self._post_signed(
            "/api/client-hub/intake/techypraxis/leads/",
            {"id": "tp-email-1", "name": "Agency Lead", "email": "ceo@example.com", "service": "Web App"},
            self.tp_raw_key, self.tp_hmac,
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data["promotion_status"], "STAGED")
        self.assertIsNone(resp.data["customer_id"])

        client = APIClient()
        client.force_authenticate(self.tp_owner)
        promoted = client.post(
            f"/api/client-hub/workspaces/techypraxis/inquiries/{resp.data['id']}/promote/",
            {"mobile": "9845011122"},
            format="json",
        )
        self.assertEqual(promoted.status_code, 200, promoted.data)
        self.assertEqual(promoted.data["promotion_status"], "PROMOTED")
        self.assertIsNotNone(promoted.data["lead"])

    def test_hmac_failures_and_honeypot_spam(self):
        expired = self._post_signed(
            "/api/client-hub/intake/homerefix/leads/",
            {"id": "old-1", "name": "Old", "phone": "9845011111"},
            self.hr_raw_key, self.hr_hmac, ts=time.time() - 600,
        )
        self.assertEqual(expired.status_code, 401)

        wrong_key = self._post_signed(
            "/api/client-hub/intake/techypraxis/leads/",
            {"id": "cross-1", "name": "Cross", "phone": "9845011111"},
            self.hr_raw_key, self.hr_hmac,
        )
        self.assertEqual(wrong_key.status_code, 401)

        spam = self._post_signed(
            "/api/client-hub/intake/homerefix/leads/",
            {"id": "spam-1", "name": "Bot", "phone": "9845011112", "_hp": "http://spam.example"},
            self.hr_raw_key, self.hr_hmac,
        )
        self.assertEqual(spam.status_code, 201)
        self.assertEqual(spam.data["promotion_status"], "SPAM")
        self.assertIsNone(spam.data["customer_id"])

    def test_user_sync_rejects_passwords_and_stores_profile(self):
        bad = self._post_signed(
            "/api/client-hub/intake/homerefix/users/",
            {"external_id": "m-1", "name": "Test", "passwordHash": "scrypt:abc"},
            self.hr_raw_key, self.hr_hmac,
        )
        self.assertEqual(bad.status_code, 400)

        good = self._post_signed(
            "/api/client-hub/intake/homerefix/users/",
            {"external_id": "m-1", "name": "Ananya", "email": "ananya@example.com", "phone": "9845055555", "role": "owner"},
            self.hr_raw_key, self.hr_hmac,
        )
        self.assertEqual(good.status_code, 201)
        self.assertEqual(ClientDirectoryUser.objects.filter(client=self.homerefix).count(), 1)

    def test_pricing_revision_lock_and_etag_sync(self):
        admin_client = APIClient()
        admin_client.force_authenticate(self.admin)
        first = admin_client.put(
            "/api/client-hub/workspaces/homerefix/pricing-catalog/",
            {"catalog": {"settings": {"wallsMultiplier": 2.1}}, "revision": 0},
            format="json",
        )
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.data["revision"], 1)

        stale = admin_client.put(
            "/api/client-hub/workspaces/homerefix/pricing-catalog/",
            {"catalog": {"settings": {"wallsMultiplier": 2.5}}, "revision": 0},
            format="json",
        )
        self.assertEqual(stale.status_code, 409)

        sync_client = APIClient()
        headers = self._signed_headers(self.hr_raw_key, self.hr_hmac, b"")
        res = sync_client.get("/api/client-hub/sync/homerefix/pricing-catalog/", **headers)
        self.assertEqual(res.status_code, 200)
        etag = res["ETag"]
        not_mod = sync_client.get(
            "/api/client-hub/sync/homerefix/pricing-catalog/",
            **{**headers, "HTTP_IF_NONE_MATCH": etag},
        )
        self.assertEqual(not_mod.status_code, 304)

    def test_listing_sync_hides_drafts_and_internal_evidence(self):
        ClientListing.objects.create(
            client=self.homerefix, listing_type=ClientListing.ListingType.PROPERTY_LISTING,
            external_id="lst-pub", title="3 BHK Whitefield", status=ClientListing.Status.PUBLISHED,
            locality="Whitefield", internal_evidence="Private permission note",
        )
        ClientListing.objects.create(
            client=self.homerefix, listing_type=ClientListing.ListingType.PROPERTY_LISTING,
            external_id="lst-draft", title="Draft Listing", status=ClientListing.Status.DRAFT,
        )
        sync_client = APIClient()
        headers = self._signed_headers(self.hr_raw_key, self.hr_hmac, b"")
        res = sync_client.get("/api/client-hub/sync/homerefix/listings/?type=PROPERTY_LISTING", **headers)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data["items"]), 1)
        self.assertEqual(res.data["items"][0]["external_id"], "lst-pub")
        self.assertNotIn("internal_evidence", res.data["items"][0])

    def test_webhook_ssrf_guard(self):
        self.assertTrue(bool(webhook_url_error("http://example.com/hook", allow_http=False)))
        self.assertTrue(bool(webhook_url_error("https://127.0.0.1/hook", allow_http=False)))
        self.assertTrue(bool(webhook_url_error("https://169.254.169.254/latest", allow_http=False)))
        self.assertEqual(webhook_url_error("https://homerefix.in/api/revalidate", allow_http=False), "")

    def test_import_command_dry_run_and_apply(self):
        sample = [
            {"id": "imp-1", "name": "Import User", "phone": "9845077777", "service": "Waterproofing", "locality": "Bellandur"},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "enquiries.json"
            path.write_text(json.dumps(sample), encoding="utf-8")
            out = io.StringIO()
            call_command("import_client_data", "--client", "homerefix", "--kind", "enquiries", "--file", str(path), "--dry-run", stdout=out)
            self.assertEqual(ClientInquiry.objects.filter(external_id="imp-1").count(), 0)
            call_command("import_client_data", "--client", "homerefix", "--kind", "enquiries", "--file", str(path), stdout=out)
            self.assertEqual(ClientInquiry.objects.filter(external_id="imp-1").count(), 1)

    def test_directory_user_does_not_leak_unconnected_customer_name(self):
        tp_customer = Customer.objects.create(
            contractor=self.tp_owner,
            name="Private TP Customer",
            mobile="9845088888",
        )
        res = self._post_signed(
            "/api/client-hub/intake/homerefix/users/",
            {"external_id": "m-iso-1", "name": "HR Visitor", "phone": "9845088888"},
            self.hr_raw_key,
            self.hr_hmac,
        )
        self.assertEqual(res.status_code, 201)
        dir_user = ClientDirectoryUser.objects.get(client=self.homerefix, external_id="m-iso-1")
        self.assertIsNone(dir_user.customer_id)

        # Even if linked directly in DB, serializer must hide unconnected customer name.
        dir_user.customer = tp_customer
        dir_user.save(update_fields=("customer",))
        client = APIClient()
        client.force_authenticate(self.hr_owner)
        listed = client.get("/api/client-hub/workspaces/homerefix/users/")
        self.assertEqual(listed.status_code, 200)
        row = next(r for r in listed.data["results"] if r["external_id"] == "m-iso-1")
        self.assertEqual(row["customer_name"], "")

    def test_listing_crud_and_cross_workspace_owner_user_rejected(self):
        tp_user = ClientDirectoryUser.objects.create(
            client=self.techypraxis, external_id="tp-u-1", name="TP Owner"
        )
        client = APIClient()
        client.force_authenticate(self.hr_owner)

        cross = client.post(
            "/api/client-hub/workspaces/homerefix/listings/",
            {
                "listing_type": "PROPERTY_LISTING",
                "external_id": "hr-l-bad",
                "title": "Cross Owner Attempt",
                "owner_user": tp_user.pk,
            },
            format="json",
        )
        self.assertEqual(cross.status_code, 400)

        bad_media = client.post(
            "/api/client-hub/workspaces/homerefix/listings/",
            {
                "listing_type": "PROPERTY_LISTING",
                "external_id": "hr-l-xss",
                "title": "Bad Media",
                "media_urls": ["javascript:alert(1)"],
            },
            format="json",
        )
        self.assertEqual(bad_media.status_code, 400)

        created = client.post(
            "/api/client-hub/workspaces/homerefix/listings/",
            {
                "listing_type": "PROPERTY_LISTING",
                "external_id": "hr-l-ok",
                "title": "2 BHK HSR",
                "status": "draft",
                "media_urls": ["https://cdn.example.com/a.jpg", "/gallery/b.jpg"],
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.data)
        listing_id = created.data["id"]

        patched = client.patch(
            f"/api/client-hub/workspaces/homerefix/listings/{listing_id}/",
            {"status": "published"},
            format="json",
        )
        self.assertEqual(patched.status_code, 200)
        self.assertIsNotNone(patched.data["published_at"])

        deleted = client.delete(f"/api/client-hub/workspaces/homerefix/listings/{listing_id}/")
        self.assertEqual(deleted.status_code, 204)

    def test_workspace_patch_protects_slug_and_validates_default_assignee(self):
        client = APIClient()
        client.force_authenticate(self.hr_owner)

        bad_slug = client.patch(
            "/api/client-hub/workspaces/homerefix/",
            {"slug": "hijacked-slug"},
            format="json",
        )
        self.assertEqual(bad_slug.status_code, 403)

        bad_owner = client.patch(
            "/api/client-hub/workspaces/homerefix/",
            {"owner_contractor": self.tp_owner.pk},
            format="json",
        )
        self.assertEqual(bad_owner.status_code, 403)

        bad_assignee = client.patch(
            "/api/client-hub/workspaces/homerefix/",
            {"default_assignee": self.tp_owner.pk},
            format="json",
        )
        self.assertEqual(bad_assignee.status_code, 400)

        same_slug = client.patch(
            "/api/client-hub/workspaces/homerefix/",
            {"slug": "homerefix", "default_city": "Bengaluru"},
            format="json",
        )
        self.assertEqual(same_slug.status_code, 200)
        self.assertEqual(same_slug.data["default_city"], "Bengaluru")

    def test_pricing_requires_revision_on_update_and_module_gates_sync(self):
        admin_client = APIClient()
        admin_client.force_authenticate(self.admin)
        first = admin_client.put(
            "/api/client-hub/workspaces/homerefix/pricing-catalog/",
            {"catalog": {"walls": 20}},
            format="json",
        )
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.data["revision"], 1)

        missing_rev = admin_client.put(
            "/api/client-hub/workspaces/homerefix/pricing-catalog/",
            {"catalog": {"walls": 25}},
            format="json",
        )
        self.assertEqual(missing_rev.status_code, 400)

        self.homerefix.enabled_modules = {"calculator": False, "listings": False}
        self.homerefix.save(update_fields=("enabled_modules",))
        sync_client = APIClient()
        headers = self._signed_headers(self.hr_raw_key, self.hr_hmac, b"")
        self.assertEqual(sync_client.get("/api/client-hub/sync/homerefix/pricing-catalog/", **headers).status_code, 403)
        self.assertEqual(sync_client.get("/api/client-hub/sync/homerefix/listings/", **headers).status_code, 403)

    def test_api_key_lifecycle_members_and_audit_log(self):
        admin_client = APIClient()
        admin_client.force_authenticate(self.admin)

        created = admin_client.post(
            "/api/client-hub/workspaces/homerefix/api-keys/",
            {"name": "Temp CI key", "scopes": ["listings:read"], "expires_in_days": 30},
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.data)
        raw_key = created.data["api_key"]
        hmac_secret = created.data["hmac_secret"]
        key_id = created.data["id"]

        sync_client = APIClient()
        ok = sync_client.get(
            "/api/client-hub/sync/homerefix/listings/",
            **self._signed_headers(raw_key, hmac_secret, b""),
        )
        self.assertEqual(ok.status_code, 200)

        revoked = admin_client.post(f"/api/client-hub/workspaces/homerefix/api-keys/{key_id}/revoke/")
        self.assertEqual(revoked.status_code, 200)
        self.assertIsNotNone(revoked.data["revoked_at"])

        blocked = sync_client.get(
            "/api/client-hub/sync/homerefix/listings/",
            **self._signed_headers(raw_key, hmac_secret, b""),
        )
        self.assertEqual(blocked.status_code, 401)

        member = admin_client.post(
            "/api/client-hub/workspaces/homerefix/members/",
            {"user": self.hr_viewer.pk, "role": "MANAGER"},
            format="json",
        )
        self.assertEqual(member.status_code, 201)

        owner_client = APIClient()
        owner_client.force_authenticate(self.hr_owner)
        audit = owner_client.get("/api/client-hub/workspaces/homerefix/audit/")
        self.assertEqual(audit.status_code, 200)
        actions = {row["action"] for row in audit.data["results"]}
        self.assertIn("API_KEY_REVOKED", actions)
        self.assertIn("MEMBER_UPDATED", actions)

    def test_webhook_validation_and_redirect_blocked_delivery(self):
        self.assertTrue(bool(webhook_url_error("https://0.0.0.0/hook", allow_http=False)))
        with patch("client_hub.checks.socket.getaddrinfo", return_value=[(2, 1, 6, "", ("93.184.216.34", 0))]):
            self.assertTrue(is_safe_webhook_target("https://homerefix.in/hook", allow_http=False))
        with patch("client_hub.checks.socket.getaddrinfo", return_value=[(2, 1, 6, "", ("127.0.0.1", 0))]):
            self.assertFalse(is_safe_webhook_target("https://rebind.example/hook", allow_http=False))
            self.assertTrue(is_safe_webhook_target("http://127.0.0.1:8000/hook", allow_http=True))

        signing_secret = generate_hmac_secret()
        endpoint = ClientWebhookEndpoint.objects.create(
            client=self.homerefix,
            url="https://homerefix.in/api/revalidate",
            events=["pricing.updated"],
            secret_ciphertext=encrypt_secret(signing_secret),
            is_active=True,
        )
        mock_resp = MagicMock(status_code=302, is_redirect=True)
        with patch("client_hub.checks.socket.getaddrinfo", return_value=[(2, 1, 6, "", ("93.184.216.34", 0))]), \
                patch("client_hub.webhooks.requests.post", return_value=mock_resp) as mock_post, \
                override_settings(DEBUG=False):
            _deliver(endpoint.pk, "pricing.updated", {"client": "homerefix", "revision": 2})

        self.assertFalse(mock_post.call_args.kwargs["allow_redirects"])
        sent_headers = mock_post.call_args.kwargs["headers"]
        sent_body = mock_post.call_args.kwargs["data"]
        ok, _ = verify_hmac_signature(
            signing_secret,
            sent_headers["X-Bharath-Timestamp"],
            sent_headers["X-Bharath-Signature"],
            sent_body,
        )
        self.assertTrue(ok)
        endpoint.refresh_from_db()
        self.assertEqual(endpoint.last_status_code, 302)
        self.assertIsNotNone(endpoint.last_delivered_at)

    def test_dedicated_encryption_key_decrypts_legacy_secret(self):
        legacy_ct = encrypt_secret("legacy-hmac-value")
        with override_settings(CLIENT_HUB_ENCRYPTION_KEY="dedicated-rotation-passphrase-v2"):
            self.assertEqual(decrypt_secret(legacy_ct), "legacy-hmac-value")
            new_ct = encrypt_secret("new-hmac-value")
            with override_settings(SECRET_KEY="completely-rotated-django-secret-key"):
                self.assertEqual(decrypt_secret(new_ct), "new-hmac-value")

    def test_import_command_pricing_users_tolet_and_gallery(self):
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            pricing_file = tmp_path / "pricing.json"
            pricing_file.write_text(json.dumps({"catalog": {"walls": 18}, "revision": 1}), encoding="utf-8")
            call_command("import_client_data", "--client", "homerefix", "--kind", "pricing", "--file", str(pricing_file), stdout=out)
            self.assertEqual(ClientPricingCatalog.objects.get(client=self.homerefix).revision, 1)

            pricing_file.write_text(json.dumps({"catalog": {"walls": 22}, "revision": 1}), encoding="utf-8")
            call_command("import_client_data", "--client", "homerefix", "--kind", "pricing", "--file", str(pricing_file), stdout=out)
            self.assertEqual(ClientPricingCatalog.objects.get(client=self.homerefix).revision, 2)

            users_file = tmp_path / "users.json"
            users_file.write_text(json.dumps([{"id": "mem-10", "name": "Kiran", "phone": "9845066666"}]), encoding="utf-8")
            call_command("import_client_data", "--client", "homerefix", "--kind", "users", "--file", str(users_file), stdout=out)

            tolet_file = tmp_path / "tolet.json"
            tolet_file.write_text(json.dumps([
                {"id": "tl-1", "title": "2 BHK Indiranagar", "memberId": "mem-10", "status": "published", "photos": ["https://cdn.example.com/1.jpg", 123, ""]},
            ]), encoding="utf-8")
            call_command("import_client_data", "--client", "homerefix", "--kind", "tolet", "--file", str(tolet_file), stdout=out)
            listing = ClientListing.objects.get(client=self.homerefix, external_id="tl-1")
            self.assertEqual(listing.owner_user.external_id, "mem-10")
            self.assertEqual(listing.media_urls, ["https://cdn.example.com/1.jpg"])

            gallery_file = tmp_path / "gallery.json"
            gallery_file.write_text(json.dumps([{"id": "gal-1", "title": "Living Room Finish", "image": "/gallery/living.jpg"}]), encoding="utf-8")
            call_command("import_client_data", "--client", "homerefix", "--kind", "gallery", "--file", str(gallery_file), stdout=out)
            self.assertTrue(ClientListing.objects.filter(client=self.homerefix, listing_type="GALLERY_ITEM", external_id="gal-1").exists())

    def test_promote_already_promoted_inquiry_keeps_original_phone(self):
        created = self._post_signed(
            "/api/client-hub/intake/homerefix/leads/",
            {"id": "hr-prom-1", "name": "Suresh", "phone": "9845012399", "service": "Texture Paint"},
            self.hr_raw_key,
            self.hr_hmac,
        )
        self.assertEqual(created.status_code, 201)
        client = APIClient()
        client.force_authenticate(self.hr_owner)
        again = client.post(
            f"/api/client-hub/workspaces/homerefix/inquiries/{created.data['id']}/promote/",
            {"mobile": "9845000000"},
            format="json",
        )
        self.assertEqual(again.status_code, 200)
        self.assertEqual(again.data["normalized_phone"], "+919845012399")

    def test_bootstrap_client_workspace_idempotent_and_secret_safe(self):
        dry_out = io.StringIO()
        call_command(
            "bootstrap_client_workspace",
            "--slug", "newbrand",
            "--name", "New Brand",
            "--owner-mobile", self.hr_owner.mobile,
            "--issue-key",
            "--dry-run",
            stdout=dry_out,
        )
        self.assertFalse(ClientWorkspace.objects.filter(slug="newbrand").exists())
        self.assertNotIn("bhc_", dry_out.getvalue())

        out1 = io.StringIO()
        call_command(
            "bootstrap_client_workspace",
            "--slug", "newbrand",
            "--name", "New Brand",
            "--owner-mobile", self.hr_owner.mobile,
            "--domain", "newbrand.in",
            "--issue-key",
            stdout=out1,
        )
        call_command(
            "bootstrap_client_workspace",
            "--slug", "newbrand",
            "--name", "New Brand Updated",
            "--owner-mobile", self.hr_owner.mobile,
            stdout=io.StringIO(),
        )
        self.assertEqual(ClientWorkspace.objects.filter(slug="newbrand").count(), 1)
        ws = ClientWorkspace.objects.get(slug="newbrand")
        self.assertEqual(ws.name, "New Brand Updated")
        printed = out1.getvalue()
        self.assertIn("BHARATH_CLIENT_KEY=bhc_", printed)
        raw_key_line = [ln for ln in printed.splitlines() if ln.startswith("BHARATH_CLIENT_KEY=")][0]
        raw_key = raw_key_line.split("=", 1)[1]
        hmac_line = [ln for ln in printed.splitlines() if ln.startswith("BHARATH_CLIENT_HMAC_SECRET=")][0]
        hmac_val = hmac_line.split("=", 1)[1]
        for log in ws.audit_logs.all():
            self.assertNotIn(raw_key, log.summary)
            self.assertNotIn(hmac_val, json.dumps(log.metadata))

        with self.assertRaises(CommandError):
            call_command(
                "bootstrap_client_workspace",
                "--slug", "badowner",
                "--name", "Bad",
                "--owner-mobile", "9999900000",
                stdout=io.StringIO(),
            )

    def test_import_preflight_catches_credentials_and_unsafe_media_and_handles_src(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            bad_users = tmp_path / "bad_users.json"
            bad_users.write_text(json.dumps([
                {"id": "u-1", "name": "Leaky", "passwordHash": "scrypt:abc"},
            ]), encoding="utf-8")
            with self.assertRaises(CommandError):
                call_command(
                    "import_client_data",
                    "--client", "homerefix",
                    "--kind", "users",
                    "--file", str(bad_users),
                    "--validate-only",
                    stdout=io.StringIO(),
                )
            self.assertEqual(ClientDirectoryUser.objects.filter(external_id="u-1").count(), 0)

            enq_file = tmp_path / "enq_preflight.json"
            enq_file.write_text(json.dumps([
                {"id": "dup-1", "name": "A", "phone": "9845010101"},
                {"id": "dup-1", "name": "A dup", "phone": "9845010101"},
                {"id": "em-1", "name": "Email Only", "email": "e@example.com"},
                {"id": "sp-1", "name": "Bot", "phone": "9845010102", "_hp": "spam"},
            ]), encoding="utf-8")
            report_path = tmp_path / "report.json"
            call_command(
                "import_client_data",
                "--client", "homerefix",
                "--kind", "enquiries",
                "--file", str(enq_file),
                "--validate-only",
                "--report-file", str(report_path),
                stdout=io.StringIO(),
            )
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["preflight"]["duplicate_keys_in_file"], 1)
            self.assertEqual(report["preflight"]["will_promote"], 2)
            self.assertEqual(report["preflight"]["will_stage_email_only"], 1)
            self.assertEqual(report["preflight"]["spam_honeypot"], 1)
            self.assertNotIn("9845010101", report_path.read_text(encoding="utf-8"))

            gal_file = tmp_path / "gallery_src.json"
            gal_file.write_text(json.dumps([
                {"id": "real-proj-1", "title": "Teak Ceiling", "src": "/images/real-projects/p1.jpg", "category": "Ceiling"},
                {"id": "bad-proj-2", "title": "Unsafe", "photos": ["javascript:alert(1)", "https://cdn.example.com/ok.jpg"]},
            ]), encoding="utf-8")
            call_command(
                "import_client_data",
                "--client", "homerefix",
                "--kind", "gallery",
                "--file", str(gal_file),
                stdout=io.StringIO(),
            )
            g1 = ClientListing.objects.get(client=self.homerefix, external_id="real-proj-1")
            g2 = ClientListing.objects.get(client=self.homerefix, external_id="bad-proj-2")
            self.assertEqual(g1.media_urls, ["/images/real-projects/p1.jpg"])
            self.assertEqual(g2.media_urls, ["https://cdn.example.com/ok.jpg"])
