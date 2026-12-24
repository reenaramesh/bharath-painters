from datetime import timedelta
from decimal import Decimal
import io

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import BharathUser
from .models import (
    Customer,
    Property,
    Quotation,
    QuotationItem,
    ServiceCategory,
    SiteInspectionImage,
    SiteInspectionItem,
    SiteVisit,
    Unit,
)


@override_settings(ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"])
class PropertyDashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = BharathUser.objects.create_superuser(
            mobile="9100000001", email="pd-admin@test.local", password="StrongPassword!1"
        )
        cls.contractor_a = BharathUser.objects.create_user(
            mobile="9100000002", email="pd-a@test.local", password="StrongPassword!1",
            role=BharathUser.Roles.CONTRACTOR, is_verified=True, verification_status="VERIFIED",
        )
        cls.contractor_b = BharathUser.objects.create_user(
            mobile="9100000003", email="pd-b@test.local", password="StrongPassword!1",
            role=BharathUser.Roles.CONTRACTOR, is_verified=True, verification_status="VERIFIED",
        )
        cls.customer_user = BharathUser.objects.create_user(
            mobile="9100000004", email="pd-cust@test.local", password="StrongPassword!1",
            role=BharathUser.Roles.CUSTOMER, is_verified=True, verification_status="VERIFIED",
        )

        cls.cust_a = Customer.objects.create(
            contractor=cls.contractor_a, name="Owner A", mobile="9800000001", portal_user=cls.customer_user
        )
        cls.cust_b = Customer.objects.create(
            contractor=cls.contractor_b, name="Owner B", mobile="9800000002"
        )
        cls.prop_a = Property.objects.create(
            contractor=cls.contractor_a, customer=cls.cust_a, name="Flat 402 Whitefield", city="Bangalore"
        )
        cls.prop_b = Property.objects.create(
            contractor=cls.contractor_b, customer=cls.cust_b, name="Villa 9 HSR", city="Bangalore"
        )
        cls.cat_paint, _ = ServiceCategory.objects.get_or_create(name="Painting")
        cls.cat_plumb, _ = ServiceCategory.objects.get_or_create(name="Plumbing")
        cls.unit_job, _ = Unit.objects.get_or_create(name="Job", defaults={"symbol": "job"})

        today = timezone.localdate()
        cls.visit_a = SiteVisit.objects.create(
            contractor=cls.contractor_a,
            customer=cls.cust_a,
            property=cls.prop_a,
            scheduled_date=today - timedelta(days=1),
            status=SiteVisit.Status.SCHEDULED,
        )
        cls.visit_b = SiteVisit.objects.create(
            contractor=cls.contractor_b,
            customer=cls.cust_b,
            property=cls.prop_b,
            scheduled_date=today,
            status=SiteVisit.Status.SCHEDULED,
        )

        cls.item_owner = SiteInspectionItem.objects.create(
            site_visit=cls.visit_a,
            area_tag="Living Room",
            service_category=cls.cat_paint,
            description="=HYPERLINK(\"http://evil\") repaint wall",
            severity=SiteInspectionItem.Severity.ROUTINE,
            quantity=Decimal("1.00"),
            unit=cls.unit_job,
            estimated_rate=Decimal("12000.00"),
            paid_by=QuotationItem.PaidBy.OWNER,
        )
        cls.item_tenant = SiteInspectionItem.objects.create(
            site_visit=cls.visit_a,
            area_tag="Kitchen",
            service_category=cls.cat_plumb,
            description="Broken faucet replacement",
            severity=SiteInspectionItem.Severity.SAFETY,
            quantity=Decimal("2.00"),
            unit=cls.unit_job,
            estimated_rate=Decimal("750.00"),
            paid_by=QuotationItem.PaidBy.TENANT,
        )
        cls.item_shared = SiteInspectionItem.objects.create(
            site_visit=cls.visit_a,
            area_tag="Balcony",
            custom_service_category="Waterproofing & Civil",
            description="Seepage grouting",
            severity=SiteInspectionItem.Severity.URGENT,
            quantity=Decimal("1.00"),
            estimated_rate=Decimal("3000.00"),
            paid_by=QuotationItem.PaidBy.SHARED,
        )
        cls.item_b = SiteInspectionItem.objects.create(
            site_visit=cls.visit_b,
            area_tag="Bedroom",
            service_category=cls.cat_paint,
            description="Private B finding",
            severity=SiteInspectionItem.Severity.URGENT,
            quantity=Decimal("1.00"),
            estimated_rate=Decimal("5000.00"),
            paid_by=QuotationItem.PaidBy.OWNER,
        )

        tiny_png = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00"
            b"\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        SiteInspectionImage.objects.create(
            inspection_item=cls.item_tenant,
            image=SimpleUploadedFile("tap.png", tiny_png, content_type="image/png"),
            caption="Leaking tap",
            uploaded_by=cls.contractor_a,
        )

        cls.quote_a = Quotation.objects.create(
            contractor=cls.contractor_a,
            customer=cls.cust_a,
            property=cls.prop_a,
            quotation_number="TEST-PD-0001",
            grand_total=Decimal("1500.00"),
        )
        QuotationItem.objects.create(
            quotation=cls.quote_a,
            description="Broken faucet replacement",
            calculation_method=QuotationItem.CalculationMethod.MANUAL,
            quantity=Decimal("2.00"),
            rate=Decimal("750.00"),
            amount=Decimal("1500.00"),
            specification_details={"source_inspection_item_id": cls.item_tenant.id},
        )

    def test_contractor_a_dashboard_math_and_isolation(self):
        client = APIClient()
        client.force_authenticate(self.contractor_a)
        res = client.get("/api/quotations/property-management/dashboard/")
        self.assertEqual(res.status_code, 200, res.data)
        summary = res.data["summary"]
        self.assertEqual(summary["total_properties"], 1)
        self.assertEqual(summary["inspected_properties"], 1)
        self.assertEqual(summary["overdue_visits"], 1)
        self.assertEqual(summary["open_findings"], 3)
        self.assertEqual(summary["urgent_findings"], 1)
        self.assertEqual(summary["safety_findings"], 1)
        self.assertEqual(summary["evidence_photos"], 1)
        self.assertEqual(summary["quotes_from_inspections"], 1)
        self.assertEqual(summary["owner_total"], "12000.00")
        self.assertEqual(summary["tenant_total"], "1500.00")
        self.assertEqual(summary["shared_total"], "3000.00")
        self.assertEqual(summary["estimated_total"], "16500.00")

        linked = next(r for r in res.data["recent_findings"] if r["id"] == self.item_tenant.id)
        self.assertEqual(linked["linked_quotation_id"], self.quote_a.id)
        self.assertEqual(linked["photo_count"], 1)

        # Contractor B must not see Contractor A's property, findings, or summary.
        client_b = APIClient()
        client_b.force_authenticate(self.contractor_b)
        res_b = client_b.get("/api/quotations/property-management/dashboard/")
        self.assertEqual(res_b.status_code, 200)
        self.assertEqual(res_b.data["summary"]["total_properties"], 1)
        self.assertEqual(res_b.data["summary"]["open_findings"], 1)
        self.assertEqual(res_b.data["recent_findings"][0]["description"], "Private B finding")
        self.assertEqual(
            client_b.get(f"/api/quotations/properties/{self.prop_a.id}/inspection-summary/").status_code,
            404,
        )

    def test_filters_invalid_date_csv_neutralization_and_role_guards(self):
        client = APIClient()
        client.force_authenticate(self.contractor_a)

        filtered = client.get("/api/quotations/property-management/dashboard/?severity=SAFETY&paid_by=TENANT")
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(len(filtered.data["recent_findings"]), 1)
        self.assertEqual(filtered.data["recent_findings"][0]["id"], self.item_tenant.id)

        bad_date = client.get("/api/quotations/property-management/dashboard/?date_from=not-a-date")
        self.assertEqual(bad_date.status_code, 400)

        csv_res = client.get("/api/quotations/property-management/dashboard/?export=csv")
        self.assertEqual(csv_res.status_code, 200)
        self.assertIn("attachment; filename=\"property-inspections-", csv_res["Content-Disposition"])
        body = csv_res.content.decode("utf-8")
        self.assertIn("'=HYPERLINK", body)

        prop_summary = client.get(f"/api/quotations/properties/{self.prop_a.id}/inspection-summary/")
        self.assertEqual(prop_summary.status_code, 200)
        self.assertEqual(prop_summary.data["summary"]["photo_count"], 1)
        self.assertEqual(len(prop_summary.data["linked_quotations"]), 1)

        # Customer and anonymous callers cannot access dashboard.
        cust_client = APIClient()
        cust_client.force_authenticate(self.customer_user)
        self.assertEqual(cust_client.get("/api/quotations/property-management/dashboard/").status_code, 403)
        self.assertEqual(APIClient().get("/api/quotations/property-management/dashboard/").status_code, 401)

        # Admin sees platform-wide aggregate across both contractors.
        admin_client = APIClient()
        admin_client.force_authenticate(self.admin)
        admin_res = admin_client.get("/api/quotations/property-management/dashboard/")
        self.assertEqual(admin_res.status_code, 200)
        self.assertEqual(admin_res.data["summary"]["open_findings"], 4)
