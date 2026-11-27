"""Shared Decimal discount/GST totals for quotation and agreed work pricing."""
from decimal import Decimal
from .discounts import discount_amount

CENT = Decimal("0.01")


def value(obj, name, default=None):
    return obj.get(name, default) if isinstance(obj, dict) else getattr(obj, name, default)


def is_item_included(item):
    """Return True for mandatory lines and customer-selected optional lines."""
    if not bool(value(item, "is_optional", False)):
        return True
    selected = value(item, "customer_selected", True)
    return True if selected is None else bool(selected)


def _line_net(item, discount_mode):
    amount = Decimal(value(item, "amount", 0) or 0)
    if discount_mode in ("LINE", "BOTH"):
        line_disc = discount_amount(
            amount,
            value(item, "discount_type", "FIXED"),
            value(item, "discount_value", 0),
        )
        return max(amount - line_disc, Decimal("0")).quantize(CENT)
    return amount.quantize(CENT)


def discount_breakdown(items, settings):
    active_items = [item for item in items if is_item_included(item)]
    subtotal = sum((Decimal(value(item, "amount", 0) or 0) for item in active_items), Decimal("0")).quantize(CENT)
    mode = value(settings, "discount_mode", "OVERALL")
    line_total = (
        sum((discount_amount(value(item, "amount", 0), value(item, "discount_type", "FIXED"), value(item, "discount_value", 0)) for item in active_items), Decimal("0"))
        if mode in ("LINE", "BOTH") else Decimal("0")
    )
    overall_total = discount_amount(subtotal - line_total, value(settings, "discount_type", "FIXED"), value(settings, "discount_value", 0)) if mode != "LINE" else Decimal("0")
    return subtotal, line_total.quantize(CENT), overall_total


def applied_inspection_credit(items, settings):
    subtotal, line_total, overall_total = discount_breakdown(items, settings)
    after_discount = max(subtotal - line_total - overall_total, Decimal("0")).quantize(CENT)
    if after_discount <= 0:
        return Decimal("0.00")
    credit = max(Decimal(value(settings, "inspection_fee_credit", 0) or 0), Decimal("0")).quantize(CENT)
    return min(credit, after_discount).quantize(CENT)


def calculate_pricing(items, settings):
    items_list = list(items)
    subtotal, line_total, overall_total = discount_breakdown(items_list, settings)
    discount = line_total + overall_total
    credit_applied = applied_inspection_credit(items_list, settings)
    taxable = max((subtotal - discount - credit_applied).quantize(CENT), Decimal("0.00"))
    percentage = max(Decimal(value(settings, "gst_percentage", 0) or 0), Decimal("0"))
    mode = value(settings, "gst_mode", "NO_GST")
    gst = Decimal("0.00")
    total = taxable
    if mode == "GST_EXTRA":
        gst = (taxable * percentage / Decimal("100")).quantize(CENT)
        total = taxable + gst
    elif mode == "GST_INCLUDED" and percentage > 0:
        gst = (taxable * percentage / (Decimal("100") + percentage)).quantize(CENT)
    return {
        "subtotal": subtotal,
        "discount": discount,
        "gst_amount": gst,
        "grand_total": total.quantize(CENT),
    }


def cost_split_breakdown(items, settings):
    """Return owner/tenant/optional server-computed totals aligned to grand_total."""
    items_list = list(items)
    mode = value(settings, "discount_mode", "OVERALL")
    totals = calculate_pricing(items_list, settings)
    grand_total = totals["grand_total"]
    credit_applied = applied_inspection_credit(items_list, settings)

    core_total = Decimal("0.00")
    optional_selected_total = Decimal("0.00")
    optional_available_total = Decimal("0.00")
    owner_raw = Decimal("0.00")
    tenant_raw = Decimal("0.00")

    for item in items_list:
        net = _line_net(item, mode)
        optional = bool(value(item, "is_optional", False))
        selected = is_item_included(item)
        if optional:
            optional_available_total += net
            if selected:
                optional_selected_total += net
        else:
            core_total += net

        if selected:
            paid_by = str(value(item, "paid_by", "OWNER") or "OWNER").upper()
            if paid_by == "TENANT":
                tenant_raw += net
            elif paid_by == "SHARED":
                half = (net / Decimal("2")).quantize(CENT)
                owner_raw += half
                tenant_raw += (net - half).quantize(CENT)
            else:
                owner_raw += net

    raw_total = owner_raw + tenant_raw
    if raw_total > 0 and grand_total > 0:
        owner_total = (grand_total * owner_raw / raw_total).quantize(CENT)
        tenant_total = (grand_total - owner_total).quantize(CENT)
    else:
        owner_total = Decimal("0.00")
        tenant_total = Decimal("0.00")

    return {
        "owner_total": str(owner_total),
        "tenant_total": str(tenant_total),
        "core_total": str(core_total.quantize(CENT)),
        "optional_selected_total": str(optional_selected_total.quantize(CENT)),
        "optional_available_total": str(optional_available_total.quantize(CENT)),
        "inspection_credit_applied": str(credit_applied),
        "has_cost_split": bool(tenant_raw > 0),
        "has_optional_items": bool(optional_available_total > 0 or any(bool(value(item, "is_optional", False)) for item in items_list)),
    }
