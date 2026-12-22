from decimal import Decimal
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import BharathUser
from .heading_classifier import CORE_PROPERTY_HEADINGS, heading_sort_key, infer_heading_name, resolve_heading_for_item
from .indic_pdf import quotation_pdf as indic_quotation_pdf
from .models import ContractorCustomerConnection, Customer, PaintType, Property, Quotation, ServiceCategory, Unit
from .professional_pdf import build_quotation_pdf


class SingleLineHeadingTests(TestCase):
    def setUp(self):
        self.contractor = BharathUser.objects.create_user(
            mobile="9888000901",
            password="test-pass",
            role="CONTRACTOR",
            is_verified=True,
            verification_status="VERIFIED",
        )
        self.customer = Customer.objects.create(
            contractor=self.contractor,
            name="Single Line Customer",
            mobile="9888000902",
        )
        self.connection = ContractorCustomerConnection.objects.create(
            customer=self.customer,
            contractor=self.contractor,
            status="CONNECTED",
        )
        self.property = Property.objects.create(
            customer=self.customer,
            contractor=self.contractor,
            connection=self.connection,
            name="Villa 12",
        )
        self.unit_job = Unit.objects.filter(name__iexact="Job").first() or Unit.objects.create(name="Job")
        self.unit_nos = Unit.objects.filter(name__iexact="Nos").first() or Unit.objects.create(name="Nos")
        self.client = APIClient()
        self.client.force_authenticate(self.contractor)

    def test_seeded_core_headings_exist_and_sort_canonically(self):
        names = list(ServiceCategory.objects.filter(is_active=True).values_list("name", flat=True))
        for heading in CORE_PROPERTY_HEADINGS:
            self.assertTrue(any(n.lower() == heading.lower() for n in names), f"Missing seeded heading: {heading}")
        shuffled = ["Basic Repair", "Electrical", "Plumbing", "Painting", "Waterproofing & Civil", "Carpentry", "Cleaning"]
        self.assertEqual(sorted(shuffled, key=heading_sort_key), list(CORE_PROPERTY_HEADINGS))

    def test_keyword_inference_and_override_precedence(self):
        self.assertEqual(infer_heading_name("Asian Paints Royale Emulsion"), "Painting")
        self.assertEqual(infer_heading_name("Bathroom deep cleaning"), "Cleaning")
        self.assertEqual(infer_heading_name("Door hinge replacement"), "Carpentry")
        self.assertEqual(infer_heading_name("Sink pipe leakage repair"), "Plumbing")
        self.assertEqual(infer_heading_name("Ceiling fan & switch socket replacement"), "Electrical")
        self.assertEqual(infer_heading_name("Wall dampness seepage waterproofing"), "Waterproofing & Civil")
        self.assertEqual(infer_heading_name("Bathroom tile grouting & silicone seal"), "Basic Repair")

        cleaning_cat = ServiceCategory.objects.filter(name__iexact="Cleaning").first()
        resolved_cat, custom = resolve_heading_for_item(
            {"service_category": cleaning_cat, "description": "Tap leakage repair"},
            owner=self.contractor,
        )
        self.assertEqual(resolved_cat.id, cleaning_cat.id)
        self.assertEqual(custom, "")

    def test_single_line_quotation_creation_settles_headings_and_saves_master_defaults(self):
        response = self.client.post(
            "/api/quotations/create/",
            {
                "customer": self.customer.id,
                "property": self.property.id,
                "quotation_type": "MANUAL_LUMPSUM",
                "rooms": [{"name": "General"}],
                "items": [
                    {
                        "room_index": 0,
                        "custom_product_type": "Kitchen sink tap replacement",
                        "description": "Kitchen sink tap replacement",
                        "quantity": "2.00",
                        "unit": self.unit_nos.id,
                        "rate": "450.00",
                        "calculation_method": "MANUAL",
                        "is_additional_service": True,
                        "save_product_type_to_master": True,
                    },
                    {
                        "room_index": 0,
                        "custom_product_type": "Wardrobe hinge adjustment",
                        "description": "Wardrobe hinge adjustment",
                        "quantity": "1.00",
                        "unit": self.unit_job.id,
                        "rate": "500.00",
                        "calculation_method": "MANUAL",
                        "is_additional_service": True,
                    },
                    {
                        "room_index": 0,
                        "custom_product_type": "Full home deep cleaning",
                        "description": "Full home deep cleaning",
                        "quantity": "1.00",
                        "unit": self.unit_job.id,
                        "rate": "3000.00",
                        "calculation_method": "MANUAL",
                        "is_additional_service": True,
                    },
                ],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        quotation = Quotation.objects.get(pk=response.data["id"])
        headings = [
            item.service_category.name if item.service_category else item.custom_service_category
            for item in quotation.items.order_by("id")
        ]
        self.assertEqual(headings, ["Plumbing", "Carpentry", "Cleaning"])

        saved_product = PaintType.objects.filter(
            name__iexact="Kitchen sink tap replacement",
            created_by=self.contractor,
        ).first()
        self.assertIsNotNone(saved_product)
        self.assertEqual(saved_product.service_category.name, "Plumbing")
        self.assertEqual(saved_product.default_unit_id, self.unit_nos.id)
        self.assertEqual(saved_product.default_price, Decimal("450.00"))

        pdf_result = build_quotation_pdf(quotation)
        pdf_bytes = pdf_result.getvalue() if hasattr(pdf_result, "getvalue") else pdf_result
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        self.assertGreater(len(pdf_bytes), 1500)

        from io import BytesIO
        from pypdf import PdfReader
        pdf_text = "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(pdf_bytes)).pages)
        self.assertIn("CLEANING", pdf_text.upper())
        self.assertIn("CARPENTRY", pdf_text.upper())
        self.assertIn("PLUMBING", pdf_text.upper())
        self.assertIn("SUBTOTAL", pdf_text.upper())

        indic_result = indic_quotation_pdf(quotation, "hi")
        indic_bytes = indic_result.getvalue() if hasattr(indic_result, "getvalue") else indic_result
        self.assertGreater(len(indic_bytes), 100)
