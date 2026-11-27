"""Seed workflow examples only in the disposable browser database."""
import json
from datetime import timedelta
from pathlib import Path
from uuid import uuid4
from django.conf import settings
from django.utils import timezone
from accounts.models import BharathUser
from quotations.models import Customer, CustomerFollowUp, Invoice, Lead, Property, Quotation
from jobs.models import WorkSchedule
from quotations.payments import create_invoice_payment

assert Path(settings.DATABASES["default"]["NAME"]).resolve() == (settings.BASE_DIR / ".qa-temp/customer-save-browser.sqlite3").resolve()
fixture = json.loads((settings.BASE_DIR / ".qa-temp/direct-customer-browser-fixtures.json").read_text())
owner, other = [BharathUser.objects.get(mobile=account["identifier"]) for account in fixture["accounts"][:2]]
customer = Customer.objects.get(pk=fixture["customer_pk"])
property_obj = Property.objects.filter(contractor=owner, customer=customer).first()
run = uuid4().hex[:6]
leads = {}
for label, stage in (("Needs action", "NEW"), ("Overdue", "CONTACTED"), ("Today", "CONTACTED"), ("Draft", "QUOTATION"), ("Awaiting", "QUOTATION"), ("In progress", "IN_PROGRESS"), ("Payment pending", "COMPLETED"), ("Closed", "COMPLETED")):
    lead = Lead.objects.create(contractor=owner, customer=customer, property=property_obj, title=f"QA {run} {label}",
        description="Interior painting for a 2BHK. Walls and ceiling, light colours.", stage=stage, source="REFERRAL", source_detail="Referred by a neighbour")
    leads[label] = lead.pk
    if label in {"Overdue", "Today"}:
        due = timezone.now()-timedelta(days=1) if label == "Overdue" else timezone.now()+timedelta(minutes=10)
        CustomerFollowUp.objects.create(opportunity=lead, created_by=owner, customer=customer, follow_up_type="CALL", next_follow_up=due, next_action="Call to discuss painting")
    quote_status = {"Draft": "DRAFT", "Awaiting": "SENT", "In progress": "IN_PROGRESS", "Payment pending": "COMPLETED", "Closed": "COMPLETED"}.get(label)
    if quote_status:
        quote = Quotation.objects.create(contractor=owner, customer=customer, property=property_obj, lead=lead,
            quotation_number=f"QA-LW-{run}-{lead.pk}", status=quote_status, grand_total="5000")
        if quote_status in {"IN_PROGRESS", "COMPLETED"}:
            WorkSchedule.objects.create(quotation=quote, proposed_by=owner, proposed_start_date=timezone.localdate(), proposed_end_date=timezone.localdate()+timedelta(days=3), status=quote_status)
        if quote_status == "COMPLETED":
            invoice = Invoice.objects.create(contractor=owner, customer=customer, quotation=quote, invoice_number=f"QA-INV-{run}-{lead.pk}", customer_name="QA Direct Contact A", subtotal="5000", grand_total="5000", base_items=[{"description": "Interior painting", "quantity": "1", "rate": "5000", "amount": "5000"}])
            create_invoice_payment(owner, invoice, {"amount": "5000" if label == "Closed" else "1000", "payment_mode": "CASH", "idempotency_key": f"QA-INITIAL-{run}-{lead.pk}"})
Lead.objects.create(contractor=other, customer=customer, title=f"PRIVATE OTHER CONTRACTOR {run}", notes="Must never appear in contractor A's workspace")
fixture.update(run=run, leads=leads, property_pk=property_obj.pk)
(settings.BASE_DIR / ".qa-temp/lead-workspace-fixtures.json").write_text(json.dumps(fixture), encoding="utf-8")
print("Prepared lead journey examples in the disposable database")
