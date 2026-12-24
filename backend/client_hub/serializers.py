import json
from urllib.parse import urlsplit
from django.conf import settings
from rest_framework import serializers
from quotations.lead_access import active_employees
from quotations.models import ContractorCustomerConnection
from .checks import webhook_url_error
from .models import (
    ClientApiKey,
    ClientAuditLog,
    ClientDirectoryUser,
    ClientInquiry,
    ClientListing,
    ClientMembership,
    ClientPricingCatalog,
    ClientWebhookEndpoint,
    ClientWorkspace,
)

MAX_LISTING_MEDIA_ITEMS = 50
MAX_LISTING_ATTRIBUTES_BYTES = 32768


class ClientWorkspaceSerializer(serializers.ModelSerializer):
    owner_contractor_name = serializers.SerializerMethodField()
    counts = serializers.SerializerMethodField()

    class Meta:
        model = ClientWorkspace
        fields = (
            "id", "slug", "name", "status",
            "owner_contractor", "owner_contractor_name", "default_assignee",
            "public_domain", "contact_email", "whatsapp_number",
            "default_city", "currency", "enabled_modules", "settings_json",
            "auto_promote_leads", "counts", "created_at", "updated_at",
        )
        read_only_fields = ("id", "owner_contractor_name", "counts", "created_at", "updated_at")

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

    def get_counts(self, obj):
        if not self.context.get("include_counts"):
            return None
        return {
            "inquiries": obj.inquiries.count(),
            "staged_inquiries": obj.inquiries.filter(promotion_status=ClientInquiry.PromotionStatus.STAGED).count(),
            "users": obj.directory_users.count(),
            "listings": obj.listings.count(),
            "published_listings": obj.listings.filter(status=ClientListing.Status.PUBLISHED).count(),
            "api_keys": obj.api_keys.filter(revoked_at__isnull=True).count(),
        }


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
