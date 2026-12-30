from django.contrib import admin
from .models import (
    ClientApiKey,
    ClientAuditLog,
    ClientDirectoryUser,
    ClientInquiry,
    ClientLeadAttribution,
    ClientListing,
    ClientMembership,
    ClientPricingCatalog,
    ClientQuotation,
    ClientWebhookEndpoint,
    ClientWorkspace,
)


@admin.register(ClientWorkspace)
class ClientWorkspaceAdmin(admin.ModelAdmin):
    list_display = (
        "slug", "name", "status", "owner_contractor", "public_domain",
        "domain_verified_at", "reviewed_at", "updated_at",
    )
    list_filter = ("status", "domain_verification_method")
    search_fields = ("slug", "name", "public_domain")
    readonly_fields = ("verification_token", "domain_verified_at", "reviewed_by", "reviewed_at")


@admin.register(ClientMembership)
class ClientMembershipAdmin(admin.ModelAdmin):
    list_display = ("client", "user", "role", "is_active", "created_at")
    list_filter = ("role", "is_active", "client")


@admin.register(ClientApiKey)
class ClientApiKeyAdmin(admin.ModelAdmin):
    list_display = ("client", "name", "key_prefix", "require_hmac", "last_used_at", "revoked_at", "expires_at")
    list_filter = ("require_hmac", "client")
    readonly_fields = ("key_prefix", "key_hash", "hmac_hint", "last_used_at", "created_at")
    exclude = ("hmac_ciphertext",)


@admin.register(ClientAuditLog)
class ClientAuditLogAdmin(admin.ModelAdmin):
    list_display = ("client", "action", "target_type", "target_id", "actor", "created_at")
    list_filter = ("client", "action")
    readonly_fields = ("client", "actor", "action", "target_type", "target_id", "summary", "metadata", "created_at")


@admin.register(ClientInquiry)
class ClientInquiryAdmin(admin.ModelAdmin):
    list_display = ("client", "name", "phone", "service", "locality", "source", "promotion_status", "submitted_at")
    list_filter = ("client", "promotion_status", "source")
    search_fields = ("name", "phone", "email", "locality", "service", "idempotency_key")


@admin.register(ClientLeadAttribution)
class ClientLeadAttributionAdmin(admin.ModelAdmin):
    list_display = ("client", "lead", "source_channel", "locality", "utm_source", "created_at")
    list_filter = ("client", "source_channel")


@admin.register(ClientPricingCatalog)
class ClientPricingCatalogAdmin(admin.ModelAdmin):
    list_display = ("client", "revision", "updated_by", "updated_at")


@admin.register(ClientDirectoryUser)
class ClientDirectoryUserAdmin(admin.ModelAdmin):
    list_display = ("client", "external_id", "name", "email", "phone", "role", "status", "updated_at")
    list_filter = ("client", "role", "status")
    search_fields = ("name", "email", "phone", "external_id")


@admin.register(ClientListing)
class ClientListingAdmin(admin.ModelAdmin):
    list_display = ("client", "listing_type", "title", "status", "locality", "sort_order", "updated_at")
    list_filter = ("client", "listing_type", "status")
    search_fields = ("title", "slug", "locality", "external_id")


@admin.register(ClientWebhookEndpoint)
class ClientWebhookEndpointAdmin(admin.ModelAdmin):
    list_display = ("client", "url", "is_active", "last_status_code", "last_delivered_at")
    list_filter = ("client", "is_active")
    exclude = ("secret_ciphertext",)


@admin.register(ClientQuotation)
class ClientQuotationAdmin(admin.ModelAdmin):
    list_display = ("client", "quote_number", "customer_name", "status", "total", "include_gst", "updated_at")
    list_filter = ("client", "status", "include_gst")
    search_fields = ("quote_number", "quote_name", "customer_name", "customer_phone", "external_id")
