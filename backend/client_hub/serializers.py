from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
from urllib.parse import urlsplit
from django.conf import settings
from rest_framework import serializers
from django.utils.text import slugify
from quotations.lead_access import active_employees
from quotations.models import ContractorCustomerConnection
from .checks import webhook_url_error
from .domain_verification import VERIFY_META_NAME, VERIFY_WELL_KNOWN_PATH, normalize_public_domain
from .models import (
    ClientApiKey,
    ClientAuditLog,
    ClientDirectoryUser,
    ClientInquiry,
    ClientListing,
    ClientMembership,
    ClientPricingCatalog,
    ClientQuotation,
    ClientWebhookEndpoint,
    ClientWorkspace,
)

MAX_LISTING_MEDIA_ITEMS = 50
MAX_LISTING_ATTRIBUTES_BYTES = 32768


class ClientWorkspaceSerializer(serializers.ModelSerializer):
    owner_contractor_name = serializers.SerializerMethodField()
    reviewed_by_name = serializers.SerializerMethodField()
    verification_token = serializers.SerializerMethodField()
    verification_instructions = serializers.SerializerMethodField()
    counts = serializers.SerializerMethodField()

    class Meta:
        model = ClientWorkspace
        fields = (
            "id", "slug", "name", "status",
            "owner_contractor", "owner_contractor_name", "default_assignee",
            "public_domain", "contact_email", "whatsapp_number",
            "default_city", "currency", "enabled_modules", "settings_json",
            "auto_promote_leads", "domain_verified_at", "domain_verification_method",
            "verification_token", "verification_instructions",
            "request_notes", "reviewed_by_name", "reviewed_at", "rejection_reason",
            "counts", "created_at", "updated_at",
        )
        read_only_fields = (
            "id", "owner_contractor_name", "domain_verified_at", "domain_verification_method",
            "verification_token", "verification_instructions", "request_notes",
            "reviewed_by_name", "reviewed_at", "rejection_reason",
            "counts", "created_at", "updated_at",
        )

    def validate(self, attrs):
        attrs = super().validate(attrs)
        owner = attrs.get("owner_contractor") or (self.instance.owner_contractor if self.instance else None)
        assignee = attrs.get("default_assignee") if "default_assignee" in attrs else None
        if assignee is not None and owner is not None and assignee.pk != owner.pk:
            if not active_employees(owner).filter(painter=assignee).exists():
                raise serializers.ValidationError({
                    "default_assignee": "Default assignee must be the owner contractor or an active in-house team member.",
                })
        return attrs

    def get_owner_contractor_name(self, obj):
        profile = getattr(obj.owner_contractor, "contractor_profile", None)
        return (profile.company_name if profile and profile.company_name else "") or obj.owner_contractor.get_full_name() or obj.owner_contractor.mobile

    def get_reviewed_by_name(self, obj):
        if not obj.reviewed_by_id:
            return ""
        return obj.reviewed_by.get_full_name() or obj.reviewed_by.mobile

    def get_verification_token(self, obj):
        if not self.context.get("include_verification_token"):
            return ""
        return obj.verification_token or ""

    def get_verification_instructions(self, obj):
        if not self.context.get("include_verification_token") or not obj.public_domain or not obj.verification_token:
            return None
        return {
            "well_known_url": f"https://{obj.public_domain}{VERIFY_WELL_KNOWN_PATH}",
            "well_known_content": obj.verification_token,
            "meta_tag": f'<meta name="{VERIFY_META_NAME}" content="{obj.verification_token}" />',
        }

    def get_counts(self, obj):
        if not self.context.get("include_counts"):
            return None
        return {
            "inquiries": obj.inquiries.count(),
            "staged_inquiries": obj.inquiries.filter(promotion_status=ClientInquiry.PromotionStatus.STAGED).count(),
            "users": obj.directory_users.count(),
            "listings": obj.listings.count(),
            "property_listings": obj.listings.filter(listing_type=ClientListing.ListingType.PROPERTY_LISTING).count(),
            "gallery_items": obj.listings.filter(listing_type=ClientListing.ListingType.GALLERY_ITEM).count(),
            "community_posts": obj.listings.filter(listing_type=ClientListing.ListingType.COMMUNITY_POST).count(),
            "published_listings": obj.listings.filter(status=ClientListing.Status.PUBLISHED).count(),
            "quotations": obj.quotations.count(),
            "api_keys": obj.api_keys.filter(revoked_at__isnull=True).count(),
            "last_synced_at": max(
                filter(None, [
                    obj.inquiries.order_by("-updated_at").values_list("updated_at", flat=True).first(),
                    obj.quotations.order_by("-updated_at").values_list("updated_at", flat=True).first(),
                    obj.listings.order_by("-updated_at").values_list("updated_at", flat=True).first(),
                ]),
                default=None,
            ),
        }


def _check_domain_conflict(domain: str, exclude_pk=None):
    qs = ClientWorkspace.objects.filter(
        public_domain__iexact=domain,
        status__in=(ClientWorkspace.Status.PENDING_APPROVAL, ClientWorkspace.Status.ACTIVE),
    )
    if exclude_pk is not None:
        qs = qs.exclude(pk=exclude_pk)
    if qs.exists():
        raise serializers.ValidationError({
            "public_domain": "This domain is already connected or awaiting approval on another workspace.",
        })


class WorkspaceConnectionRequestSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150, min_length=2)
    slug = serializers.SlugField(max_length=60, required=False, allow_blank=True)
    public_domain = serializers.CharField(max_length=253)
    contact_email = serializers.EmailField(required=False, allow_blank=True)
    whatsapp_number = serializers.CharField(max_length=25, required=False, allow_blank=True)
    default_city = serializers.CharField(max_length=100, required=False, allow_blank=True, default="Bangalore")
    request_notes = serializers.CharField(max_length=1000, required=False, allow_blank=True)

    def validate_name(self, value):
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError("Enter a website or brand name (at least 2 characters).")
        return cleaned

    def validate_public_domain(self, value):
        host, err = normalize_public_domain(value)
        if err:
            raise serializers.ValidationError(err)
        exclude_pk = self.context.get("exclude_workspace_pk")
        _check_domain_conflict(host, exclude_pk=exclude_pk)
        return host

    def validate_slug(self, value):
        return value.strip().lower()

    def validate(self, attrs):
        attrs = super().validate(attrs)
        exclude_pk = self.context.get("exclude_workspace_pk")
        if exclude_pk is None:
            raw_slug = attrs.get("slug") or slugify(attrs.get("name", ""))[:50]
            if not raw_slug or len(raw_slug) < 2:
                raise serializers.ValidationError({"slug": "Enter a valid URL slug (letters, numbers, hyphens)."})
            if ClientWorkspace.objects.filter(slug=raw_slug).exists():
                raise serializers.ValidationError({"slug": f"The workspace slug '{raw_slug}' is already taken. Choose a different slug."})
            attrs["slug"] = raw_slug
        return attrs


class ClientApiKeySerializer(serializers.ModelSerializer):
    class Meta:
        model = ClientApiKey
        fields = (
            "id", "name", "key_prefix", "hmac_hint", "require_hmac",
            "scopes", "expires_at", "last_used_at", "revoked_at", "created_at",
        )
        read_only_fields = fields


class ClientMembershipSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()
    user_mobile = serializers.CharField(source="user.mobile", read_only=True)

    class Meta:
        model = ClientMembership
        fields = ("id", "user", "user_name", "user_mobile", "role", "is_active", "created_at", "updated_at")
        read_only_fields = ("id", "user_name", "user_mobile", "created_at", "updated_at")

    def get_user_name(self, obj):
        return obj.user.get_full_name() or obj.user.mobile


class ClientAuditLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()

    class Meta:
        model = ClientAuditLog
        fields = ("id", "action", "target_type", "target_id", "summary", "metadata", "actor_name", "created_at")

    def get_actor_name(self, obj):
        if not obj.actor_id:
            return "System"
        return obj.actor.get_full_name() or obj.actor.mobile


class ClientInquirySerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.name", read_only=True, default="")
    lead_reference = serializers.CharField(source="lead.reference_no", read_only=True, default="")
    lead_stage = serializers.CharField(source="lead.stage", read_only=True, default="")

    class Meta:
        model = ClientInquiry
        fields = (
            "id", "external_id", "idempotency_key", "name", "phone", "normalized_phone",
            "email", "service", "property_type", "carpet_area", "locality", "source",
            "status", "estimated_budget", "preferred_date", "time_window", "notes",
            "calculator_scope", "selected_shades", "attribution", "extra_fields",
            "promotion_status", "promotion_error", "customer", "customer_name",
            "lead", "lead_reference", "lead_stage", "assigned_to_external",
            "follow_up_at", "submitted_at", "created_at", "updated_at",
        )
        read_only_fields = fields


class ClientPricingCatalogSerializer(serializers.ModelSerializer):
    updated_by_name = serializers.SerializerMethodField()

    class Meta:
        model = ClientPricingCatalog
        fields = ("catalog", "revision", "updated_by_name", "updated_at")
        read_only_fields = ("updated_by_name", "updated_at")

    def get_updated_by_name(self, obj):
        if not obj.updated_by_id:
            return ""
        return obj.updated_by.get_full_name() or obj.updated_by.mobile


class ClientDirectoryUserSerializer(serializers.ModelSerializer):
    customer_name = serializers.SerializerMethodField()

    class Meta:
        model = ClientDirectoryUser
        fields = (
            "id", "external_id", "name", "email", "phone", "role", "status",
            "email_verified", "customer", "customer_name", "profile_data",
            "registered_at", "created_at", "updated_at",
        )
        read_only_fields = fields

    def get_customer_name(self, obj):
        if not obj.customer_id:
            return ""
        owner_id = obj.client.owner_contractor_id
        if obj.customer.contractor_id == owner_id:
            return obj.customer.name
        is_connected = ContractorCustomerConnection.objects.filter(
            customer_id=obj.customer_id,
            contractor_id=owner_id,
            status=ContractorCustomerConnection.Status.CONNECTED,
        ).exists()
        return obj.customer.name if is_connected else ""


class ClientListingSerializer(serializers.ModelSerializer):
    owner_user_name = serializers.CharField(source="owner_user.name", read_only=True, default="")

    class Meta:
        model = ClientListing
        fields = (
            "id", "listing_type", "external_id", "slug", "title", "status",
            "locality", "category", "owner_user", "owner_user_name",
            "attributes", "media_urls", "internal_evidence", "sort_order",
            "published_at", "created_at", "updated_at",
        )
        read_only_fields = ("id", "owner_user_name", "created_at", "updated_at")

    def validate_owner_user(self, value):
        workspace = self.context.get("workspace")
        if value is not None and workspace is not None and value.client_id != workspace.pk:
            raise serializers.ValidationError("Listing owner must belong to this client workspace.")
        return value

    def validate_media_urls(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Media URLs must be a list.")
        if len(value) > MAX_LISTING_MEDIA_ITEMS:
            raise serializers.ValidationError(f"Provide at most {MAX_LISTING_MEDIA_ITEMS} media URLs.")
        cleaned = []
        for item in value:
            if not isinstance(item, str):
                raise serializers.ValidationError("Each media URL must be a string.")
            url = item.strip()
            if not url:
                continue
            if url.startswith("/") and not url.startswith("//"):
                cleaned.append(url)
                continue
            parts = urlsplit(url)
            if parts.scheme not in ("https", "http") or not parts.netloc:
                raise serializers.ValidationError("Media URLs must use https://, http://, or a relative path.")
            cleaned.append(url)
        return cleaned

    def validate_attributes(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Attributes must be a JSON object.")
        encoded = json.dumps(value, default=str).encode("utf-8")
        if len(encoded) > MAX_LISTING_ATTRIBUTES_BYTES:
            raise serializers.ValidationError(f"Attributes JSON must not exceed {MAX_LISTING_ATTRIBUTES_BYTES} bytes.")
        return value


class PublicClientListingSerializer(serializers.ModelSerializer):
    """Visitor-safe projection returned to connected websites. Excludes internal_evidence."""

    class Meta:
        model = ClientListing
        fields = (
            "external_id", "listing_type", "slug", "title", "status",
            "locality", "category", "attributes", "media_urls",
            "sort_order", "published_at", "updated_at",
        )


class ClientWebhookEndpointSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClientWebhookEndpoint
        fields = ("id", "url", "events", "is_active", "last_status_code", "last_delivered_at", "created_at")
        read_only_fields = ("id", "last_status_code", "last_delivered_at", "created_at")

    def validate_url(self, value):
        err = webhook_url_error(value, allow_http=settings.DEBUG)
        if err:
            raise serializers.ValidationError(err)
        return str(value).strip()


def _to_money(value, field_label: str, *, allow_zero: bool = True, max_value: Decimal = Decimal("99999999.99")) -> Decimal:
    try:
        dec = Decimal(str(value if value not in (None, "") else "0"))
    except (InvalidOperation, ValueError, TypeError):
        raise serializers.ValidationError({field_label: f"{field_label} must be a valid number."})
    if dec < Decimal("0") or (not allow_zero and dec == Decimal("0")):
        raise serializers.ValidationError({field_label: f"{field_label} must be non-negative."})
    if dec > max_value:
        raise serializers.ValidationError({field_label: f"{field_label} exceeds the maximum allowed value."})
    return dec.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def compute_client_quotation_totals(
    items: list,
    *,
    promo_discount: Decimal = Decimal("0.00"),
    additional_discount: Decimal = Decimal("0.00"),
    include_gst: bool = False,
    gst_rate: Decimal = Decimal("18.00"),
) -> dict:
    """Server-side authoritative calculation for connected-site quotations."""
    subtotal = Decimal("0.00")
    normalized_items = []
    for raw in items:
        qty = Decimal(str(raw.get("quantity", 0)))
        rate = Decimal(str(raw.get("rate", 0)))
        line_total = (qty * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        subtotal += line_total
        normalized_items.append({
            "id": str(raw.get("id") or "")[:80],
            "description": str(raw.get("description") or "").strip()[:300],
            "specification": str(raw.get("specification") or "").strip()[:1200],
            "unit": str(raw.get("unit") or "sq.ft").strip()[:30],
            "quantity": float(qty),
            "rate": float(rate),
            "amount": float(line_total),
        })
    subtotal = subtotal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    discount_amount = (promo_discount + additional_discount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if discount_amount > subtotal:
        discount_amount = subtotal
    taxable = max(Decimal("0.00"), subtotal - discount_amount)
    gst_amount = (
        (taxable * gst_rate / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if include_gst
        else Decimal("0.00")
    )
    total = (taxable + gst_amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {
        "items": normalized_items,
        "subtotal": subtotal,
        "discount_amount": discount_amount,
        "gst_amount": gst_amount,
        "total": total,
    }


class ClientQuotationSerializer(serializers.ModelSerializer):
    inquiry_name = serializers.CharField(source="inquiry.name", read_only=True, default="")
    inquiry_lead_id = serializers.IntegerField(source="inquiry.lead_id", read_only=True, default=None)
    inquiry_customer_id = serializers.IntegerField(source="inquiry.customer_id", read_only=True, default=None)
    bharath_quotation_number = serializers.CharField(source="bharath_quotation.quotation_number", read_only=True, default="")

    class Meta:
        model = ClientQuotation
        fields = (
            "id", "external_id", "quote_number", "quote_name", "quote_date", "valid_until",
            "status", "enquiry_external_id", "inquiry", "inquiry_name", "inquiry_lead_id", "inquiry_customer_id",
            "bharath_quotation", "bharath_quotation_number",
            "customer_name", "customer_phone", "customer_email", "locality", "service", "property_type",
            "items", "scope_summary", "include_gst", "gst_rate",
            "subtotal", "promo_discount", "additional_discount", "discount_amount", "gst_amount", "total",
            "promo_label", "additional_discount_label", "revision_note", "created_by_external",
            "created_at", "updated_at",
        )
        read_only_fields = (
            "id", "inquiry_name", "inquiry_lead_id", "inquiry_customer_id", "bharath_quotation_number",
            "subtotal", "discount_amount", "gst_amount", "total", "created_at", "updated_at",
        )

    def validate_inquiry(self, value):
        workspace = self.context.get("workspace")
        if value is not None and workspace is not None and value.client_id != workspace.pk:
            raise serializers.ValidationError("Inquiry must belong to this client workspace.")
        return value

    def validate_bharath_quotation(self, value):
        workspace = self.context.get("workspace")
        if value is not None and workspace is not None and value.contractor_id != workspace.owner_contractor_id:
            raise serializers.ValidationError("Linked Bharath quotation must belong to this workspace owner.")
        return value

    def validate_items(self, value):
        if not isinstance(value, list) or len(value) == 0 or len(value) > 50:
            raise serializers.ValidationError("Provide between 1 and 50 quotation line items.")
        cleaned = []
        for idx, item in enumerate(value):
            if not isinstance(item, dict):
                raise serializers.ValidationError(f"Line item {idx + 1} must be an object.")
            desc = str(item.get("description") or "").strip()
            if not desc:
                raise serializers.ValidationError(f"Line item {idx + 1} needs a description.")
            qty = _to_money(item.get("quantity"), f"items[{idx}].quantity", max_value=Decimal("10000000"))
            rate = _to_money(item.get("rate"), f"items[{idx}].rate", max_value=Decimal("10000000"))
            cleaned.append({
                "id": str(item.get("id") or f"item-{idx + 1}")[:80],
                "description": desc[:300],
                "specification": str(item.get("specification") or "").strip()[:1200],
                "unit": str(item.get("unit") or "sq.ft").strip()[:30] or "sq.ft",
                "quantity": float(qty),
                "rate": float(rate),
            })
        return cleaned

    def validate(self, attrs):
        attrs = super().validate(attrs)
        items = attrs.get("items") if "items" in attrs else (self.instance.items if self.instance else [])
        promo = attrs.get("promo_discount", self.instance.promo_discount if self.instance else Decimal("0.00"))
        addl = attrs.get("additional_discount", self.instance.additional_discount if self.instance else Decimal("0.00"))
        if promo < Decimal("0") or addl < Decimal("0"):
            raise serializers.ValidationError({"discount": "Discounts cannot be negative."})
        include_gst = attrs.get("include_gst", self.instance.include_gst if self.instance else False)
        gst_rate = attrs.get("gst_rate", self.instance.gst_rate if self.instance else Decimal("18.00"))
        if gst_rate < Decimal("0") or gst_rate > Decimal("28"):
            raise serializers.ValidationError({"gst_rate": "GST rate must be between 0% and 28%."})
        totals = compute_client_quotation_totals(
            items,
            promo_discount=promo,
            additional_discount=addl,
            include_gst=bool(include_gst),
            gst_rate=gst_rate,
        )
        attrs.update(totals)
        return attrs
