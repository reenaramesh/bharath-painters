from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models
from django.utils import timezone


DEFAULT_ENABLED_MODULES = {
    "forms": True,
    "calculator": True,
    "directory_users": True,
    "listings": True,
    "quotations": True,
    "community": True,
}


class ClientWorkspace(models.Model):
    """Reusable registry for connected external brand websites (e.g. HomeRefix)."""

    class Status(models.TextChoices):
        PENDING_APPROVAL = "PENDING_APPROVAL", "Pending Approval"
        ACTIVE = "ACTIVE", "Active"
        REJECTED = "REJECTED", "Rejected"
        PAUSED = "PAUSED", "Paused"
        ARCHIVED = "ARCHIVED", "Archived"

    class VerificationMethod(models.TextChoices):
        WELL_KNOWN = "WELL_KNOWN", "Well-known file"
        META_TAG = "META_TAG", "HTML meta tag"
        ADMIN_MANUAL = "ADMIN_MANUAL", "Admin verified"

    slug = models.SlugField(max_length=60, unique=True)
    name = models.CharField(max_length=150)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)

    # Reuses Bharath's existing multi-contractor CRM isolation boundary.
    owner_contractor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="owned_client_workspaces",
    )
    default_assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="default_assigned_clients",
    )

    public_domain = models.CharField(max_length=253, blank=True)
    contact_email = models.EmailField(blank=True)
    whatsapp_number = models.CharField(max_length=25, blank=True)
    default_city = models.CharField(max_length=100, default="Bangalore")
    currency = models.CharField(max_length=8, default="INR")
    enabled_modules = models.JSONField(default=dict, blank=True, encoder=DjangoJSONEncoder)
    settings_json = models.JSONField(default=dict, blank=True, encoder=DjangoJSONEncoder)
    auto_promote_leads = models.BooleanField(default=True)

    # Self-service connection request & domain ownership verification fields
    verification_token = models.CharField(max_length=64, blank=True)
    domain_verified_at = models.DateTimeField(null=True, blank=True)
    domain_verification_method = models.CharField(
        max_length=20,
        choices=VerificationMethod.choices,
        blank=True,
    )
    request_notes = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_client_workspaces",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.CharField(max_length=240, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("name", "slug")

    def __str__(self):
        return f"{self.name} ({self.slug})"

    def module_enabled(self, module_name: str) -> bool:
        modules = {**DEFAULT_ENABLED_MODULES, **(self.enabled_modules or {})}
        return bool(modules.get(module_name, False))


class ClientMembership(models.Model):
    class Role(models.TextChoices):
        OWNER = "OWNER", "Owner"
        MANAGER = "MANAGER", "Manager"
        VIEWER = "VIEWER", "Viewer"

    client = models.ForeignKey(ClientWorkspace, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="client_memberships",
    )
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.VIEWER)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("client", "user_id")
        constraints = [
            models.UniqueConstraint(fields=("client", "user"), name="client_hub_unique_membership"),
        ]

    def __str__(self):
        return f"{self.client.slug} · {self.user_id} ({self.role})"


class ClientApiKey(models.Model):
    """Scoped, hashed server-to-server credential with optional encrypted HMAC secret."""

    VALID_SCOPES = (
        "intake:write",
        "users:write",
        "pricing:read",
        "pricing:write",
        "listings:read",
        "listings:write",
        "quotations:read",
        "quotations:write",
    )

    client = models.ForeignKey(ClientWorkspace, on_delete=models.CASCADE, related_name="api_keys")
    name = models.CharField(max_length=100)
    key_prefix = models.CharField(max_length=16, db_index=True)
    key_hash = models.CharField(max_length=64, unique=True)
    hmac_ciphertext = models.TextField(blank=True, editable=False)
    hmac_hint = models.CharField(max_length=4, blank=True)
    require_hmac = models.BooleanField(default=True)
    scopes = models.JSONField(default=list, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_client_api_keys",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")

    def __str__(self):
        return f"{self.client.slug} · {self.name} ({self.key_prefix}…)"

    def is_usable(self) -> bool:
        if self.revoked_at is not None:
            return False
        if self.expires_at is not None and self.expires_at <= timezone.now():
            return False
        return self.client.status == ClientWorkspace.Status.ACTIVE

    def has_scope(self, scope: str) -> bool:
        return scope in (self.scopes or [])


class ClientAuditLog(models.Model):
    client = models.ForeignKey(ClientWorkspace, on_delete=models.CASCADE, related_name="audit_logs")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="client_hub_audits",
    )
    action = models.CharField(max_length=64)
    target_type = models.CharField(max_length=40, blank=True)
    target_id = models.CharField(max_length=80, blank=True)
    summary = models.CharField(max_length=240, blank=True)
    metadata = models.JSONField(default=dict, blank=True, encoder=DjangoJSONEncoder)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ("-created_at", "-id")
        indexes = [
            models.Index(fields=("client", "created_at"), name="client_hub_audit_client_dt"),
        ]


class ClientInquiry(models.Model):
    """Stores every external website form & calculator submission before/alongside CRM promotion."""

    class PromotionStatus(models.TextChoices):
        STAGED = "STAGED", "Staged"
        PROMOTED = "PROMOTED", "Promoted to CRM"
        DUPLICATE = "DUPLICATE", "Duplicate"
        SPAM = "SPAM", "Spam"
        ERROR = "ERROR", "Needs Review"

    client = models.ForeignKey(ClientWorkspace, on_delete=models.CASCADE, related_name="inquiries")
    external_id = models.CharField(max_length=120, blank=True)
    idempotency_key = models.CharField(max_length=120)

    name = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=32, blank=True)
    normalized_phone = models.CharField(max_length=20, blank=True, db_index=True)
    email = models.EmailField(blank=True)

    service = models.CharField(max_length=150, blank=True)
    property_type = models.CharField(max_length=100, blank=True)
    carpet_area = models.CharField(max_length=80, blank=True)
    locality = models.CharField(max_length=150, blank=True)
    source = models.CharField(max_length=60, default="website")
    status = models.CharField(max_length=40, default="new")
    estimated_budget = models.CharField(max_length=100, blank=True)
    preferred_date = models.CharField(max_length=40, blank=True)
    time_window = models.CharField(max_length=60, blank=True)
    notes = models.TextField(blank=True)

    # Calculator & shade selections from quote/calculator funnels
    calculator_scope = models.JSONField(default=dict, blank=True, encoder=DjangoJSONEncoder)
    selected_shades = models.JSONField(default=dict, blank=True, encoder=DjangoJSONEncoder)
    # Pass-through attribution values supplied with the form payload (no website tracker edits)
    attribution = models.JSONField(default=dict, blank=True, encoder=DjangoJSONEncoder)
    extra_fields = models.JSONField(default=dict, blank=True, encoder=DjangoJSONEncoder)

    promotion_status = models.CharField(
        max_length=20,
        choices=PromotionStatus.choices,
        default=PromotionStatus.STAGED,
    )
    promotion_error = models.CharField(max_length=240, blank=True)
    customer = models.ForeignKey(
        "quotations.Customer",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="client_inquiries",
    )
    lead = models.ForeignKey(
        "quotations.Lead",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_inquiries",
    )
    assigned_to_external = models.CharField(max_length=120, blank=True)
    follow_up_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-submitted_at", "-id")
        constraints = [
            models.UniqueConstraint(
                fields=("client", "idempotency_key"),
                name="client_hub_unique_inquiry_key",
            ),
        ]
        indexes = [
            models.Index(fields=("client", "promotion_status", "submitted_at"), name="client_hub_inq_status_dt"),
            models.Index(fields=("client", "normalized_phone", "submitted_at"), name="client_hub_inq_phone_dt"),
        ]

    def __str__(self):
        return f"{self.client.slug} · {self.name or self.email or self.phone} ({self.promotion_status})"


class ClientLeadAttribution(models.Model):
    """Side-table linking a Bharath Lead to its originating client workspace & form metadata."""

    lead = models.OneToOneField(
        "quotations.Lead",
        on_delete=models.CASCADE,
        related_name="client_attribution",
    )
    client = models.ForeignKey(ClientWorkspace, on_delete=models.CASCADE, related_name="lead_attributions")
    inquiry = models.ForeignKey(
        ClientInquiry,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="lead_attributions",
    )
    external_ref = models.CharField(max_length=120, blank=True)
    source_channel = models.CharField(max_length=60, blank=True)
    locality = models.CharField(max_length=150, blank=True)
    utm_source = models.CharField(max_length=120, blank=True)
    utm_medium = models.CharField(max_length=120, blank=True)
    utm_campaign = models.CharField(max_length=160, blank=True)
    utm_term = models.CharField(max_length=160, blank=True)
    landing_path = models.CharField(max_length=255, blank=True)
    gclid = models.CharField(max_length=160, blank=True)
    fbclid = models.CharField(max_length=160, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=("client", "created_at"), name="client_hub_attr_client_dt"),
        ]


class ClientPricingCatalog(models.Model):
    """Stores calculator pricing catalog JSON per client with optimistic revision locking."""

    client = models.OneToOneField(
        ClientWorkspace,
        on_delete=models.CASCADE,
        related_name="pricing_catalog",
    )
    catalog = models.JSONField(default=dict, encoder=DjangoJSONEncoder)
    revision = models.PositiveIntegerField(default=1)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_client_pricing_catalogs",
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.client.slug} pricing v{self.revision}"


class ClientDirectoryUser(models.Model):
    """Non-credential contact directory of external website users (e.g. community members).

    Passwords, hashes, OTPs, and session tokens are deliberately forbidden here.
    """

    client = models.ForeignKey(ClientWorkspace, on_delete=models.CASCADE, related_name="directory_users")
    external_id = models.CharField(max_length=120)
    name = models.CharField(max_length=150)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=32, blank=True)
    normalized_phone = models.CharField(max_length=20, blank=True, db_index=True)
    role = models.CharField(max_length=40, default="member")
    status = models.CharField(max_length=24, default="active")
    email_verified = models.BooleanField(default=False)
    customer = models.ForeignKey(
        "quotations.Customer",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="client_directory_profiles",
    )
    profile_data = models.JSONField(default=dict, blank=True, encoder=DjangoJSONEncoder)
    registered_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-updated_at", "-id")
        constraints = [
            models.UniqueConstraint(
                fields=("client", "external_id"),
                name="client_hub_unique_dir_user",
            ),
        ]
        indexes = [
            models.Index(fields=("client", "status"), name="client_hub_dir_status"),
        ]

    def __str__(self):
        return f"{self.client.slug} · {self.name} ({self.external_id})"


class ClientListing(models.Model):
    """Reusable store for property/to-let listings and gallery item metadata."""

    class ListingType(models.TextChoices):
        PROPERTY_LISTING = "PROPERTY_LISTING", "Property / To-Let Listing"
        GALLERY_ITEM = "GALLERY_ITEM", "Gallery Item"
        COMMUNITY_POST = "COMMUNITY_POST", "Community Q&A"

    class Status(models.TextChoices):
        PENDING_REVIEW = "pending_review", "Pending Review"
        PUBLISHED = "published", "Published"
        DRAFT = "draft", "Draft"
        CLOSED = "closed", "Closed"

    client = models.ForeignKey(ClientWorkspace, on_delete=models.CASCADE, related_name="listings")
    listing_type = models.CharField(max_length=32, choices=ListingType.choices)
    external_id = models.CharField(max_length=120)
    slug = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=220)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.PENDING_REVIEW)
    locality = models.CharField(max_length=150, blank=True)
    category = models.CharField(max_length=100, blank=True)
    owner_user = models.ForeignKey(
        ClientDirectoryUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="listings",
    )
    attributes = models.JSONField(default=dict, blank=True, encoder=DjangoJSONEncoder)
    media_urls = models.JSONField(default=list, blank=True, encoder=DjangoJSONEncoder)
    # Kept strictly private inside admin; stripped from /sync/ responses.
    internal_evidence = models.TextField(blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("sort_order", "-updated_at", "-id")
        constraints = [
            models.UniqueConstraint(
                fields=("client", "listing_type", "external_id"),
                name="client_hub_unique_listing",
            ),
        ]
        indexes = [
            models.Index(fields=("client", "listing_type", "status", "updated_at"), name="client_hub_listing_lookup"),
        ]

    def __str__(self):
        return f"{self.client.slug} · {self.listing_type} · {self.title}"


class ClientWebhookEndpoint(models.Model):
    """Optional HTTPS webhook endpoint notified on pricing or listing changes."""

    client = models.ForeignKey(ClientWorkspace, on_delete=models.CASCADE, related_name="webhooks")
    url = models.URLField(max_length=300)
    events = models.JSONField(default=list, blank=True)
    secret_ciphertext = models.TextField(blank=True, editable=False)
    is_active = models.BooleanField(default=True)
    last_status_code = models.PositiveSmallIntegerField(null=True, blank=True)
    last_delivered_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")

    def clean(self):
        from .checks import webhook_url_error
        err = webhook_url_error(self.url, allow_http=settings.DEBUG)
        if err:
            raise ValidationError({"url": err})


class ClientQuotation(models.Model):
    """Stores quotations synced from or created inside a connected website workspace."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SENT = "sent", "Sent"
        ACCEPTED = "accepted", "Accepted"
        REVISED = "revised", "Revised"
        ARCHIVED = "archived", "Archived"

    client = models.ForeignKey(ClientWorkspace, on_delete=models.CASCADE, related_name="quotations")
    external_id = models.CharField(max_length=120)
    quote_number = models.CharField(max_length=64, blank=True)
    quote_name = models.CharField(max_length=220, blank=True)
    quote_date = models.DateField(null=True, blank=True)
    valid_until = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.DRAFT)

    enquiry_external_id = models.CharField(max_length=120, blank=True)
    inquiry = models.ForeignKey(
        ClientInquiry,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="client_quotations",
    )
    bharath_quotation = models.ForeignKey(
        "quotations.Quotation",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="client_quotations",
    )

    customer_name = models.CharField(max_length=150, blank=True)
    customer_phone = models.CharField(max_length=32, blank=True)
    customer_email = models.EmailField(blank=True)
    locality = models.CharField(max_length=150, blank=True)
    service = models.CharField(max_length=150, blank=True)
    property_type = models.CharField(max_length=100, blank=True)

    items = models.JSONField(default=list, encoder=DjangoJSONEncoder)
    scope_summary = models.JSONField(default=dict, blank=True, encoder=DjangoJSONEncoder)
    include_gst = models.BooleanField(default=False)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("18.00"))
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    promo_discount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    additional_discount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    gst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    promo_label = models.CharField(max_length=120, blank=True)
    additional_discount_label = models.CharField(max_length=120, blank=True)
    revision_note = models.CharField(max_length=240, blank=True)
    created_by_external = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-quote_date", "-updated_at", "-id")
        constraints = [
            models.UniqueConstraint(
                fields=("client", "external_id"),
                name="client_hub_unique_quotation",
            ),
        ]
        indexes = [
            models.Index(fields=("client", "status", "updated_at"), name="client_hub_quote_lookup"),
        ]

    def __str__(self):
        return f"{self.client.slug} · {self.quote_number or self.external_id} (INR {self.total})"
