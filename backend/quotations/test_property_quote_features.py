from decimal import Decimal
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import BharathUser
from quotations.models import (
    ContractorConnection,
    ContractorCustomerConnection,
    Customer,
    Property,
    Quotation,
    QuotationItem,
    ServiceCategory,
)
from quotations.pdf_utils import build_quotation_pdf
from quotations.pricing import calculate_pricing, cost_split_breakdown


class PropertyQuoteFeaturesTests(TestCase):
    def setUp(self):
        self.contractor = BharathUser.objects.create_user(
            mobile="9100001001",
            password="Password123!",
            role=BharathUser.Roles.CONTRACTOR,
            is_verified=True,
            verification_status="VERIFIED",
        )
        self.other_contractor = BharathUser.objects.create_user(
            mobile="9100001002",
            password="Password123!",
            role=BharathUser.Roles.CONTRACTOR,
            is_verified=True,
            verification_status="VERIFIED",
        )
        self.customer_user = BharathUser.objects.create_user(
            mobile="9100001003",
            password="Password123!",
            role=BharathUser.Roles.CUSTOMER,
        )
        self.customer = Customer.objects.create(
            contractor=self.contractor,
            portal_user=self.customer_user,
            name="Ramesh Nair",
            mobile="9100001003",
        )
        self.connection = ContractorCustomerConnection.objects.create(
            contractor=self.contractor,
            customer=self.customer,
            status=ContractorCustomerConnection.Status.CONNECTED,
        )
        self.prop_a = Property.objects.create(
            customer=self.customer,
            contractor=self.contractor,
            connection=self.connection,
            name="Prestige Lakeside Habitat",
            flat_number="A-402",
            city="Bengaluru",
            pincode="560066",
            property_type="2BHK",
        )
        self.prop_b = Property.objects.create(
            customer=self.customer,
            contractor=self.contractor,
            connection=self.connection,
            name="Prestige Lakeside Habitat",
            flat_number="B-901",
            city="Bengaluru",
            pincode="560066",
            property_type="2BHK",
        )
        self.painting_cat = ServiceCategory.objects.get(name="Painting")
        self.plumbing_cat = ServiceCategory.objects.get(name="Plumbing")
        self.client = APIClient()
        self.client.force_authenticate(user=self.contractor)

    def test_pricing_supports_optional_items_credit_and_cost_split(self):
        items = [
            {"amount": "4000.00", "is_optional": False, "paid_by": "OWNER", "discount_type": "FIXED", "discount_value": "0"},
            {"amount": "2000.00", "is_optional": False, "paid_by": "TENANT", "discount_type": "FIXED", "discount_value": "0"},
            {"amount": "1000.00", "is_optional": True, "customer_selected": False, "paid_by": "SHARED", "discount_type": "FIXED", "discount_value": "0"},
        ]
        settings_obj = {
            "discount_mode": "OVERALL",
            "discount_type": "FIXED",
            "discount_value": "0",
            "inspection_fee_credit": "500.00",
            "gst_mode": "GST_EXTRA",
            "gst_percentage": "18",
        }
        totals = calculate_pricing(items, settings_obj)
        # Subtotal excludes unselected optional item: 4000 + 2000 = 6000
        # Credit applied: 500 -> taxable 5500, GST 18% = 990, Grand total = 6490.00
        self.assertEqual(totals["subtotal"], Decimal("6000.00"))
        self.assertEqual(totals["gst_amount"], Decimal("990.00"))
        self.assertEqual(totals["grand_total"], Decimal("6490.00"))

        split = cost_split_breakdown(items, settings_obj)
        self.assertEqual(split["inspection_credit_applied"], "500.00")
        self.assertEqual(Decimal(split["owner_total"]) + Decimal(split["tenant_total"]), Decimal("6490.00"))
        self.assertEqual(split["optional_available_total"], "1000.00")
        self.assertEqual(split["optional_selected_total"], "0.00")

    def test_create_quote_customer_optional_approval_and_rate_memory(self):
        # Historical accepted quote on prop_b in same community
        old_quote = Quotation.objects.create(
            contractor=self.contractor,
            customer=self.customer,
            connection=self.connection,
            property=self.prop_b,
            quotation_number="QT-HIST-1",
            status=Quotation.Status.ACCEPTED,
            quotation_type=Quotation.QuotationType.MANUAL_LUMPSUM,
            subtotal=Decimal("3000.00"),
            grand_total=Decimal("3000.00"),
        )
        QuotationItem.objects.create(
            quotation=old_quote,
            service_category=self.plumbing_cat,
            description="Tap / Faucet Replacement",
            area_tag="Kitchen",
            calculation_method=QuotationItem.CalculationMethod.MANUAL,
            quantity=Decimal("2.00"),
            rate=Decimal("475.00"),
            amount=Decimal("950.00"),
        )

        # Check rate memory for prop_a returns community rate from prop_b
        mem_resp = self.client.get(f"/api/quotations/rate-memory/?property_id={self.prop_a.id}")
        self.assertEqual(mem_resp.status_code, 200)
        self.assertEqual(mem_resp.data["community_label"], "Prestige Lakeside Habitat")
        self.assertTrue(any(r["label"] == "Tap / Faucet Replacement" and r["rate"] == "475.00" for r in mem_resp.data["community_rates"]))

        # Create quote on prop_a with optional item, area_tag, paid_by, and inspection credit
        create_resp = self.client.post(
            "/api/quotations/create/",
            {
                "customer": self.customer.id,
                "property": self.prop_a.id,
                "quotation_type": "MANUAL_LUMPSUM",
                "group_by_mode": "AREA",
                "inspection_fee_credit": "500.00",
                "gst_mode": "GST_EXTRA",
                "gst_percentage": "18",
                "items": [
                    {
                        "description": "Interior Emulsion Coat",
                        "calculation_method": "MANUAL",
                        "quantity": "1",
                        "rate": "4000",
                        "area_tag": "Living Room",
                        "paid_by": "OWNER",
                        "is_optional": False,
                    },
                    {
                        "description": "Bathroom Deep Cleaning",
                        "calculation_method": "MANUAL",
                        "quantity": "1",
                        "rate": "1500",
                        "area_tag": "Master Bath",
                        "paid_by": "TENANT",
                        "is_optional": True,
                        "customer_selected": False,
                    },
                ],
            },
            format="json",
        )
        self.assertEqual(create_resp.status_code, 201, create_resp.content)
        quote_id = create_resp.data["id"]
        self.assertEqual(create_resp.data["grand_total"], "4130.00")

        # Submit quote then approve as customer WITH optional item selected
        submit_resp = self.client.post(f"/api/quotations/{quote_id}/submit/")
        self.assertEqual(submit_resp.status_code, 200)

        optional_item_id = [i["id"] for i in create_resp.data["items"] if i["is_optional"]][0]
        customer_client = APIClient()
        customer_client.force_authenticate(user=self.customer_user)
        approve_resp = customer_client.post(
            f"/api/quotations/customer-portal/quotations/{quote_id}/action/",
            {"action": "APPROVE", "selected_optional_item_ids": [optional_item_id]},
            format="json",
        )
        self.assertEqual(approve_resp.status_code, 200, approve_resp.content)
        # Active subtotal becomes 4000 + 1500 = 5500 - 500 credit = 5000 + 18% GST = 5900.00
        self.assertEqual(str(approve_resp.data["grand_total"]), "5900.00")
        self.assertEqual(approve_resp.data["cost_split"]["has_cost_split"], True)

        quote_obj = Quotation.objects.get(pk=quote_id)
        pdf_trade = build_quotation_pdf(quote_obj, group_by="TRADE")
        pdf_area = build_quotation_pdf(quote_obj, group_by="AREA")
        self.assertTrue(pdf_trade.startswith(b"%PDF-1."))
        self.assertTrue(pdf_area.startswith(b"%PDF-1."))

        # Outsourcing 1-click trade slice works for approved quote items
        partner = self.other_contractor
        ContractorConnection.objects.create(
            requester=self.contractor,
            recipient=partner,
            status=ContractorConnection.Status.CONNECTED,
        )
        plumbing_item_id = quote_obj.items.first().id
        wo_resp = self.client.post(
            "/api/outsourcing/work-orders/",
            {
                "quotation": quote_obj.id,
                "receiving_contractor": partner.id,
                "project_title": "Living Room Painting Dispatch",
                "quotation_item_ids": [plumbing_item_id],
            },
            format="json",
        )
        self.assertEqual(wo_resp.status_code, 201, wo_resp.content)
