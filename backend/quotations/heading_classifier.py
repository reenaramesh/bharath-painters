"""Deterministic single-line service/product to trade-heading resolution."""
import re
from django.db import models

from .models import PaintType, ServiceCategory, ServiceType, WorkDescription

CORE_PROPERTY_HEADINGS = (
    "Painting",
    "Cleaning",
    "Carpentry",
    "Plumbing",
    "Electrical",
    "Waterproofing & Civil",
    "Basic Repair",
)

HEADING_SORT_ORDER = {name.casefold(): index for index, name in enumerate(CORE_PROPERTY_HEADINGS)}

HEADING_KEYWORDS = (
    (
        "Electrical",
        (
            "electric", "switch", "socket", "holder", "fan", "regulator",
            "bulb", "light", "tube", "led", "chandelier", "mcb", "rccb",
            "breaker", "wiring", "wire", "inverter", "ups", "doorbell",
            "exhaust", "geyser point", "ac point", "power point", "plug",
        ),
    ),
    (
        "Waterproofing & Civil",
        (
            "waterproof", "damp proof", "dampness", "seepage", "terrace leak",
            "roof leak", "epoxy grout", "masonry", "plaster",
        ),
    ),
    (
        "Plumbing",
        (
            "plumb", "pipe", "tap", "faucet", "sink", "basin", "drain", "flush",
            "toilet", "commode", "cistern", "valve", "bibcock", "angle cock",
            "shower", "geyser", "water tank", "leak", "leakage", "pvc", "cpvc",
            "upvc", "trap", "jet spray", "health faucet", "mixer",
        ),
    ),
    (
        "Carpentry",
        (
            "carpent", "wood", "timber", "plywood", "mdf", "laminate", "veneer",
            "door", "hinge", "lock", "handle", "latch", "almirah", "wardrobe",
            "cabinet", "cupboard", "drawer", "channel", "shelf", "shelves",
            "modular kitchen", "bed", "furniture", "polish", "varnish", "bead",
            "frame", "chaukhat", "stopper", "tower bolt",
        ),
    ),
    (
        "Cleaning",
        (
            "clean", "wash", "scrub", "sanitiz", "disinfect", "deep clean",
            "housekeeping", "mop", "sweep", "vacuum", "dust", "degrease",
            "chimney clean", "sofa", "carpet", "mattress", "glass clean",
            "window clean", "bathroom clean", "kitchen clean", "balcony clean",
            "tank clean", "pressure wash", "acid wash",
        ),
    ),
    (
        "Painting",
        (
            "paint", "primer", "putty", "emulsion", "enamel", "distemper",
            "texture", "stucco", "royal", "royale", "apex", "ultima", "tractor",
            "ace", "luster", "lustre", "velvet", "acrylic", "coat", "repaint",
            "whitewash", "lime wash", "wall care", "stencil", "wallpaper", "wall paper",
        ),
    ),
    (
        "Basic Repair",
        (
            "repair", "fix", "patch", "crack", "grout", "seal", "silicone",
            "caulk", "handyman", "maintenance", "minor", "bell", "curtain rod",
            "drill", "mount", "bracket", "screw", "tile fix", "cement", "mesh", "mosquito net",
        ),
    ),
)

_KEYWORD_PATTERNS = tuple(
    (
        heading,
        tuple(re.compile(rf"\b{re.escape(keyword)}", re.IGNORECASE) for keyword in keywords),
    )
    for heading, keywords in HEADING_KEYWORDS
)


def heading_sort_key(name):
    """Sort core property-management headings first in canonical order."""
    normalized = (name or "").strip()
    lower = normalized.casefold()
    if lower in HEADING_SORT_ORDER:
        return (0, HEADING_SORT_ORDER[lower], lower)
    if "paint" in lower or "texture" in lower or "wallpaper" in lower:
        return (0, 0, lower)
    if "clean" in lower:
        return (0, 1, lower)
    if "carpent" in lower or "wood" in lower:
        return (0, 2, lower)
    if "plumb" in lower:
        return (0, 3, lower)
    if "electr" in lower:
        return (0, 4, lower)
    if "waterproof" in lower or "civil" in lower:
        return (0, 5, lower)
    if "repair" in lower or "handyman" in lower:
        return (0, 6, lower)
    return (1, 0, lower)


def infer_heading_name(text):
    """Infer one of the 5 core trade headings from single-line service/product text."""
    candidate = (text or "").strip()
    if not candidate:
        return "Basic Repair"
    for heading, patterns in _KEYWORD_PATTERNS:
        if any(pattern.search(candidate) for pattern in patterns):
            return heading
    return "Basic Repair"


def _visible_master_qs(model, owner):
    qs = model.objects.filter(is_active=True)
    if owner is not None and getattr(owner, "is_authenticated", False):
        return qs.filter(models.Q(created_by=owner) | models.Q(created_by__isnull=True))
    return qs.filter(created_by__isnull=True)


def _find_category_by_name(name, owner=None):
    target = (name or "").strip()
    if not target:
        return None
    qs = _visible_master_qs(ServiceCategory, owner)
    # Prefer caller-owned over global if both exist.
    if owner is not None and getattr(owner, "is_authenticated", False):
        owned = qs.filter(created_by=owner, name__iexact=target).first()
        if owned:
            return owned
    return qs.filter(name__iexact=target).first()


def resolve_heading_for_item(item_data, owner=None):
    """Resolve (ServiceCategory | None, custom_service_category) for a quotation item.

    Explicitly chosen service_category or custom_service_category is preserved.
    Otherwise, lookup linked master records first and fall back to keyword
    matching into Painting, Cleaning, Carpentry, Plumbing, or Basic Repair.
    """
    explicit_category = item_data.get("service_category")
    explicit_custom = (item_data.get("custom_service_category") or "").strip()
    if explicit_category or explicit_custom:
        return explicit_category, explicit_custom

    paint_type = item_data.get("paint_type")
    if paint_type and getattr(paint_type, "service_category", None):
        return paint_type.service_category, ""

    service_type = item_data.get("service_type")
    if service_type:
        if getattr(service_type, "category_master", None):
            return service_type.category_master, ""
        if getattr(service_type, "category", ""):
            matched = _find_category_by_name(service_type.category, owner=owner)
            if matched:
                return matched, ""
            return None, service_type.category.strip()

    custom_product = (item_data.get("custom_product_type") or "").strip()
    custom_service = (item_data.get("custom_service_type") or "").strip()
    description = (item_data.get("description") or "").strip()

    # Exact master name match across PaintType -> ServiceType -> WorkDescription
    for lookup_text in (custom_product, custom_service, description):
        if not lookup_text:
            continue
        product = _visible_master_qs(PaintType, owner).select_related("service_category").filter(name__iexact=lookup_text).first()
        if product and product.service_category:
            return product.service_category, ""
        service = _visible_master_qs(ServiceType, owner).select_related("category_master").filter(name__iexact=lookup_text).first()
        if service:
            if service.category_master:
                return service.category_master, ""
            if service.category:
                matched = _find_category_by_name(service.category, owner=owner)
                if matched:
                    return matched, ""
        work_desc = _visible_master_qs(WorkDescription, owner).select_related("service_category").filter(name__iexact=lookup_text).first()
        if work_desc and work_desc.service_category:
            return work_desc.service_category, ""

    combined = " ".join(part for part in (custom_product, custom_service, description) if part)
    heading_name = infer_heading_name(combined)
    matched = _find_category_by_name(heading_name, owner=owner)
    if matched:
        return matched, ""
    return None, heading_name
