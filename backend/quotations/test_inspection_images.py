from io import BytesIO
from PIL import Image
import pymupdf
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import BharathUser
from outsourcing.models import SubcontractWorkOrder
from quotations.models import (
    ContractorConnection,
    ContractorCustomerConnection,
    Customer,
    Property,
    Quotation,
    QuotationItemImage,
    ServiceCategory,
    SiteVisit,
    Unit,
)
from quotations.professional_pdf import build_quotation_pdf
from quotations.indic_pdf import quotation_pdf as build_indic_quotation_pdf


def _test_image(name="defect.png", color=(220, 60, 40)):
    buf = BytesIO()
    Image.new("RGB", (320, 240), color).save(buf, format="PNG")
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type="image/png")


class InspectionAndLineItemImagesTests(TestCase):
    def setUp(self):
        self.contractor = BharathUser.objects.create_user(
            mobile="9200001001",
            password="Password123!",
            role=BharathUser.Roles.CONTRACTOR,
            is_verified=True,
            verification_status="VERIFIED",
        )
        self.other_contractor = BharathUser.objects.create_user(
            mobile="9200001002",
            password="Password123!",
            role=BharathUser.Roles.CONTRACTOR,
            is_verified=True,
            verification_status="VERIFIED",
        )
        self.partner_contractor = BharathUser.objects.create_user(
            mobile="9200001004",
            password="Password123!",
            role=BharathUser.Roles.CONTRACTOR,
            is_verified=True,
            verification_status="VERIFIED",
        )
        ContractorConnection.objects.create(
            requester=self.contractor,
            recipient=self.partner_contractor,
            status=ContractorConnection.Status.CONNECTED,
        )
        self.customer_user = BharathUser.objects.create_user(
            mobile="9200001003",
            password="Password123!",
            role=BharathUser.Roles.CUSTOMER,
        )
        self.customer = Customer.objects.create(
            contractor=self.contractor,
            portal_user=self.customer_user,
            name="Meera Krishnan",
            mobile="9200001003",
        )
        self.connection = ContractorCustomerConnection.objects.create(
            contractor=self.contractor,
            customer=self.customer,
            status=ContractorCustomerConnection.Status.CONNECTED,
        )
        self.prop = Property.objects.create(
            customer=self.customer,
            contractor=self.contractor,
            connection=self.connection,
            name="Greenfield Residency",
            flat_number="C-204",
            city="Bengaluru",
            pincode="560037",
            property_type="2BHK",
        )
        self.visit = SiteVisit.objects.create(
            contractor=self.contractor,
            customer=self.customer,
            property=self.prop,
            scheduled_date="2026-12-10",
            notes="Move-out inspection",
        )
        self.electrical_cat = ServiceCategory.objects.get(name="Electrical")
        self.plumbing_cat = ServiceCategory.objects.get(name="Plumbing")
        self.unit_nos = Unit.objects.get(name="Nos")
        self.client = APIClient()
        self.client.force_authenticate(user=self.contractor)

    def test_inspection_capture_photos_and_build_quotation_with_pdf(self):
        # 1. Capture electrical & plumbing items during site inspection
        r1 = self.client.post(
            f"/api/quotations/site-visits/{self.visit.id}/inspection-items/",
            {
                "area_tag": "Living Room",
                "service_category": self.electrical_cat.id,
                "description": "Hall ceiling fan regulator & switch board replacement",
                "severity": "URGENT",
                "quantity": "2",
                "unit": self.unit_nos.id,
                "estimated_rate": "450",
                "paid_by": "OWNER",
            },
            format="json",
        )
        self.assertEqual(r1.status_code, 201, r1.data)
        item1_id = r1.data["id"]

        r2 = self.client.post(
            f"/api/quotations/site-visits/{self.visit.id}/inspection-items/",
            {
                "area_tag": "Kitchen",
                "service_category": self.plumbing_cat.id,
                "description": "Sink P-trap water leakage fix",
                "severity": "SAFETY",
                "quantity": "1",
                "unit": self.unit_nos.id,
                "estimated_rate": "650",
                "paid_by": "TENANT",
            },
            format="json",
        )
        self.assertEqual(r2.status_code, 201, r2.data)
        item2_id = r2.data["id"]

        # 2. Upload inspection photo per line item & enforce limit of 3
        for idx in range(3):
            up = self.client.post(
                f"/api/quotations/inspection-items/{item1_id}/images/",
                {
                    "image": _test_image(f"fan-{idx}.png", (220 - idx * 45, 60 + idx * 50, 40 + idx * 40)),
                    "caption": f"Burn mark #{idx + 1}",
                },
                format="multipart",
            )
            self.assertEqual(up.status_code, 201, up.data)

        limit_resp = self.client.post(
            f"/api/quotations/inspection-items/{item1_id}/images/",
            {"image": _test_image("extra.png")},
            format="multipart",
        )
        self.assertEqual(limit_resp.status_code, 400)

        up2 = self.client.post(
            f"/api/quotations/inspection-items/{item2_id}/images/",
            {"image": _test_image("sink.png", (40, 120, 220)), "caption": "Broken pipe joint"},
            format="multipart",
        )
        self.assertEqual(up2.status_code, 201)

        # 3. Other contractor cannot read/modify/delete these inspection items or images
        self.client.force_authenticate(user=self.other_contractor)
        self.assertEqual(self.client.get(f"/api/quotations/site-visits/{self.visit.id}/inspection-items/").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/quotations/inspection-images/{up2.data['id']}/").status_code, 404)

        # 4. Build quotation from inspection
        self.client.force_authenticate(user=self.contractor)
        built = self.client.post(
            f"/api/quotations/site-visits/{self.visit.id}/build-quotation/",
            {"group_by_mode": "AREA"},
            format="json",
        )
        self.assertEqual(built.status_code, 201, built.data)
        quote_id = built.data["id"]
        self.assertTrue(built.data["quotation_number"].startswith("BRQ-"))
        self.assertEqual(built.data["linked_site_visit"], self.visit.id)
        self.assertEqual(len(built.data["items"]), 2)
        self.assertEqual(len(built.data["items"][0]["images"]), 3)
        self.assertEqual(len(built.data["items"][1]["images"]), 1)

        self.visit.refresh_from_db()
        self.assertEqual(self.visit.status, SiteVisit.Status.COMPLETED)

        # 5. Customer portal sees line-item images once sent
        quote = Quotation.objects.get(pk=quote_id)
        quote.status = Quotation.Status.SENT
        quote.save(update_fields=["status"])

        self.client.force_authenticate(user=self.customer_user)
        cust_resp = self.client.get(f"/api/quotations/customer-portal/quotations/{quote_id}/")
        self.assertEqual(cust_resp.status_code, 200)
        self.assertEqual(len(cust_resp.data["items"][0]["images"]), 3)
        self.assertEqual(cust_resp.data["items"][1]["images"][0]["caption"], "Broken pipe joint")

        # 6. Export English & Indic PDFs containing Inspection Photo Evidence
        pdf_bytes = build_quotation_pdf(quote)
        with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
            full_text = " ".join(page.get_text() for page in doc)
            self.assertIn("INSPECTION PHOTO EVIDENCE", full_text)
            for caption in ("Burn mark #1", "Burn mark #2", "Burn mark #3", "Broken pipe joint"):
                self.assertIn(caption, full_text)
            self.assertGreaterEqual(sum(len(p.get_images()) for p in doc), 4)

        indic_bytes = build_indic_quotation_pdf(quote, "kn")
        with pymupdf.open(stream=indic_bytes, filetype="pdf") as indic_doc:
            self.assertGreaterEqual(sum(len(p.get_images()) for p in indic_doc), 4)

    def test_staged_image_upload_attaches_on_quotation_create_and_survives_revision(self):
        up = self.client.post(
            "/api/quotations/item-images/upload/",
            {"image": _test_image("staged.png"), "caption": "Switch plate crack"},
            format="multipart",
        )
        self.assertEqual(up.status_code, 201, up.data)
        staged_id = up.data["id"]

        resp = self.client.post(
            "/api/quotations/create/",
            {
                "customer": self.customer.id,
                "property": self.prop.id,
                "quotation_type": "MANUAL_LUMPSUM",
                "items": [
                    {
                        "service_category": self.electrical_cat.id,
                        "description": "Modular switch board repair",
                        "calculation_method": "MANUAL",
                        "is_additional_service": True,
                        "quantity": "1",
                        "unit": self.unit_nos.id,
                        "rate": "5500",
                        "staged_image_ids": [staged_id],
                    }
                ],
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 201, resp.data)
        self.assertEqual(len(resp.data["items"][0]["images"]), 1)
        self.assertEqual(resp.data["items"][0]["images"][0]["caption"], "Switch plate crack")

        # Revision clone preserves item photos
        quote = Quotation.objects.get(pk=resp.data["id"])
        quote.status = Quotation.Status.SENT
        quote.save(update_fields=["status"])
        rev = self.client.post(f"/api/quotations/{quote.id}/revision-draft/")
        self.assertEqual(rev.status_code, 201, rev.data)
        cloned = Quotation.objects.get(pk=rev.data["id"])
        self.assertEqual(cloned.items.first().images.count(), 1)

        # Subcontract scope inherits line-item photo for dispatched specialist
        quote.status = Quotation.Status.ACCEPTED
        quote.save(update_fields=["status"])
        wo_resp = self.client.post(
            "/api/outsourcing/work-orders/",
            {
                "quotation": quote.id,
                "receiving_contractor": self.partner_contractor.id,
                "project_title": "Greenfield Electrical",
                "quotation_item_ids": [quote.items.first().id],
            },
            format="json",
        )
        self.assertEqual(wo_resp.status_code, 201, wo_resp.data)
        self.assertEqual(len(wo_resp.data["scopes"][0]["images"]), 1)
