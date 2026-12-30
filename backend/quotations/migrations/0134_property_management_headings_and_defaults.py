from decimal import Decimal
from django.db import migrations, models
import django.db.models.deletion


CORE_HEADINGS = (
    ("Painting", "PAINT_ROLLER", 10),
    ("Cleaning", "GENERAL", 20),
    ("Carpentry", "CARPENTRY", 30),
    ("Plumbing", "PLUMBING", 40),
    ("Basic Repair", "GENERAL", 50),
)

CORE_UNITS = ("Sq ft", "Nos", "Job", "Point", "Rft", "Litres", "Kg")

STARTER_SERVICES = (
    ("Painting", "Interior Emulsion Painting", "Sq ft", Decimal("22.00")),
    ("Painting", "Exterior Weatherproof Painting", "Sq ft", Decimal("28.00")),
    ("Painting", "Wall Putty & Primer", "Sq ft", Decimal("16.00")),
    ("Cleaning", "Deep Home Cleaning", "Job", Decimal("3500.00")),
    ("Cleaning", "Bathroom Deep Cleaning", "Nos", Decimal("750.00")),
    ("Cleaning", "Kitchen Degreasing & Cleaning", "Job", Decimal("1500.00")),
    ("Carpentry", "Door Hinge & Alignment Repair", "Nos", Decimal("450.00")),
    ("Carpentry", "Door Lock / Handle Replacement", "Nos", Decimal("550.00")),
    ("Carpentry", "Cabinet / Wardrobe Channel Repair", "Nos", Decimal("650.00")),
    ("Plumbing", "Tap / Faucet Replacement", "Nos", Decimal("450.00")),
    ("Plumbing", "Sink / Drain Leakage Fix", "Job", Decimal("600.00")),
    ("Plumbing", "Flush Tank / Cistern Repair", "Nos", Decimal("700.00")),
    ("Basic Repair", "Wall Crack Patch & Touch-up", "Job", Decimal("800.00")),
    ("Basic Repair", "Tile Grouting & Silicone Sealing", "Job", Decimal("900.00")),
    ("Basic Repair", "Minor Switch / Hardware Fixing", "Point", Decimal("300.00")),
)


def seed_property_management_headings(apps, schema_editor):
    ServiceCategory = apps.get_model("quotations", "ServiceCategory")
    Unit = apps.get_model("quotations", "Unit")
    PaintType = apps.get_model("quotations", "PaintType")

    categories = {}
    for name, icon, sort_weight in CORE_HEADINGS:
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

    units = {}
    for unit_name in CORE_UNITS:
        existing_unit = Unit.objects.filter(name__iexact=unit_name, created_by__isnull=True).first()
        if existing_unit:
            if not existing_unit.is_active:
                existing_unit.is_active = True
                existing_unit.save(update_fields=["is_active"])
            units[unit_name] = existing_unit
        else:
            units[unit_name] = Unit.objects.create(name=unit_name, created_by=None, is_active=True)

    for category_name, service_name, unit_name, default_price in STARTER_SERVICES:
        category = categories.get(category_name)
        unit = units.get(unit_name)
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
    atomic = False

    dependencies = [
        ("quotations", "0133_private_catalogue_library"),
    ]

    operations = [
        migrations.AddField(
            model_name="painttype",
            name="default_unit",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="default_for_products",
                to="quotations.unit",
            ),
        ),
        migrations.RunPython(seed_property_management_headings, migrations.RunPython.noop),
    ]
