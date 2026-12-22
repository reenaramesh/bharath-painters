from decimal import Decimal
from django.db import migrations


EXTRA_HEADINGS = (
    ("Electrical", "ELECTRICAL", 35),
    ("Waterproofing & Civil", "WATERPROOFING", 45),
)

EXTRA_SERVICES = (
    ("Electrical", "Switch / Socket Replacement", "Nos", Decimal("300.00")),
    ("Electrical", "Ceiling Fan Installation / Repair", "Nos", Decimal("450.00")),
    ("Electrical", "MCB / Distribution Box Repair", "Job", Decimal("850.00")),
    ("Electrical", "Light / Tube Fixture Installation", "Nos", Decimal("350.00")),
    ("Electrical", "Geyser / AC Power Point Wiring", "Point", Decimal("650.00")),
    ("Waterproofing & Civil", "Bathroom Tile Grouting & Epoxy Seal", "Job", Decimal("1200.00")),
    ("Waterproofing & Civil", "Wall Dampness & Seepage Treatment", "Sq ft", Decimal("45.00")),
)


def seed_electrical_and_waterproofing(apps, schema_editor):
    ServiceCategory = apps.get_model("quotations", "ServiceCategory")
    Unit = apps.get_model("quotations", "Unit")
    PaintType = apps.get_model("quotations", "PaintType")

    categories = {}
    for name, icon, sort_weight in EXTRA_HEADINGS:
        existing = ServiceCategory.objects.filter(name__iexact=name, created_by__isnull=True).first()
        if existing:
            changed = []
            if not existing.is_active:
                existing.is_active = True
                changed.append("is_active")
            if existing.sort_weight == 0:
                existing.sort_weight = sort_weight
                changed.append("sort_weight")
            if changed:
                existing.save(update_fields=changed)
            categories[name] = existing
        else:
            categories[name] = ServiceCategory.objects.create(
                name=name,
                created_by=None,
                is_active=True,
                icon=icon,
                sort_weight=sort_weight,
            )

    units = {
        u.name.casefold(): u
        for u in Unit.objects.filter(created_by__isnull=True)
    }
    for category_name, service_name, unit_name, default_price in EXTRA_SERVICES:
        category = categories.get(category_name)
        unit = units.get(unit_name.casefold())
        existing_product = PaintType.objects.filter(name__iexact=service_name, created_by__isnull=True).first()
        if existing_product:
            changed = []
            if existing_product.service_category_id is None and category:
                existing_product.service_category = category
                changed.append("service_category")
            if existing_product.default_unit_id is None and unit:
                existing_product.default_unit = unit
                changed.append("default_unit")
            if existing_product.default_price is None:
                existing_product.default_price = default_price
                changed.append("default_price")
            if changed:
                existing_product.save(update_fields=changed)
        else:
            PaintType.objects.create(
                name=service_name,
                created_by=None,
                is_active=True,
                service_category=category,
                default_unit=unit,
                default_price=default_price,
            )


class Migration(migrations.Migration):
    dependencies = [
        ("quotations", "0137_property_management_inspection_images"),
    ]

    operations = [
        migrations.RunPython(seed_electrical_and_waterproofing, migrations.RunPython.noop),
    ]
