"""Seed the isolated browser-check database, never the working database."""
import json
from pathlib import Path
from secrets import randbelow

from django.conf import settings
from accounts.models import BharathUser, ContractorProfile
from quotations.models import Customer

expected = (settings.BASE_DIR / ".qa-temp/customer-save-browser.sqlite3").resolve()
assert Path(settings.DATABASES["default"]["NAME"]).resolve() == expected, "Disposable browser database required"
password = "QaCustomerSave123!"
accounts = []
for label, role in (("A", "CONTRACTOR"), ("B", "CONTRACTOR"), ("Portal", "CUSTOMER")):
    mobile = f"9{randbelow(10**9):09d}"
    while BharathUser.objects.filter(mobile="+91" + mobile).exists():
        mobile = f"9{randbelow(10**9):09d}"
    user = BharathUser.objects.create_user(
        mobile=mobile, password=password, role=role, first_name=f"QA Direct {label}",
        is_verified=True, verification_status="VERIFIED",
    )
    if role == "CONTRACTOR":
        profile, _ = ContractorProfile.objects.get_or_create(user=user)
        profile.company_name = f"QA Contractor {label}"
        profile.owner_name = f"QA Owner {label}"
        profile.save()
    accounts.append({"identifier": user.mobile, "password": password, "label": label})
customer = Customer.objects.create(
    name="QA Portal Private Identity", mobile=accounts[-1]["identifier"],
    portal_user=user, email="qa-private@example.invalid", notes="Portal private notes",
)
fixture = {"accounts": accounts, "customer_mobile": customer.mobile, "customer_pk": customer.pk}
path = settings.BASE_DIR / ".qa-temp/direct-customer-browser-fixtures.json"
path.write_text(json.dumps(fixture), encoding="utf-8")
print("Created isolated browser fixtures for two contractors and one customer")
