"""API views for multi-client forms, calculator pricing, user directory, and listings."""

from datetime import timedelta
import hashlib
import json
from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from accounts.mobile import normalize_mobile
from accounts.models import BharathUser
from quotations.models import ContractorCustomerConnection, Customer
from .checks import webhook_url_error
from .crypto import (
    encrypt_secret,
    find_forbidden_secret_keys,
    generate_api_key,
    generate_hmac_secret,
)
from .lead_service import ingest_client_inquiry, promote_staged_inquiry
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
from .permissions import (
    PlatformAdminOnly,
    accessible_workspaces_qs,
    authenticate_client_api_key,
    get_authorized_workspace,
    is_platform_admin,
)
from .serializers import (
    ClientApiKeySerializer,
    ClientAuditLogSerializer,
    ClientDirectoryUserSerializer,
    ClientInquirySerializer,
    ClientListingSerializer,
    ClientMembershipSerializer,
    ClientPricingCatalogSerializer,
    ClientWebhookEndpointSerializer,
    ClientWorkspaceSerializer,
    PublicClientListingSerializer,
)
from .webhooks import schedule_client_webhooks

WRITE_ROLES = (ClientMembership.Role.OWNER, ClientMembership.Role.MANAGER)


class HubPagination(PageNumberPagination):
    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 100


class ClientHubServerView(APIView):
    """Base view for API-key/HMAC server-to-server endpoints (returns 401 with WWW-Authenticate)."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]

    def get_authenticate_header(self, request):
        return 'ClientKey realm="client-hub"'


def _no_store(response: Response) -> Response:
    response["Cache-Control"] = "private, no-store"
    return response


def _client_ip(request):
    return request.META.get("REMOTE_ADDR") or None


def _etag_matches(request, etag: str) -> bool:
    raw = str(request.headers.get("If-None-Match") or "").strip()
    return bool(raw) and (raw == etag or raw.strip('"') == etag.strip('"'))


# ---------------------------------------------------------------------------
# Workspace Registry & Settings (Authenticated Portal)
# ---------------------------------------------------------------------------

class WorkspaceListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = accessible_workspaces_qs(request.user).order_by("name", "slug")
        serializer = ClientWorkspaceSerializer(rows, many=True, context={"include_counts": True})
        return _no_store(Response(serializer.data))

    @transaction.atomic
    def post(self, request):
        if not is_platform_admin(request.user):
            raise PermissionDenied("Administrator access only.")
        data = request.data.copy()
        if not data.get("owner_contractor"):
            data["owner_contractor"] = request.user.pk
        serializer = ClientWorkspaceSerializer(data=data, context={"include_counts": True})
        serializer.is_valid(raise_exception=True)
        workspace = serializer.save()
        ClientAuditLog.objects.create(
            client=workspace,
            actor=request.user,
            action="WORKSPACE_CREATED",
            target_type="ClientWorkspace",
            target_id=str(workspace.pk),
            summary=f"Created workspace {workspace.slug}",
        )
        return _no_store(Response(serializer.data, status=status.HTTP_201_CREATED))


class WorkspaceDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug):
        workspace = get_authorized_workspace(request.user, slug)
        data = ClientWorkspaceSerializer(workspace, context={"include_counts": True}).data
        data["can_manage"] = is_platform_admin(request.user) or workspace.owner_contractor_id == request.user.pk
        return _no_store(Response(data))

    @transaction.atomic
    def patch(self, request, slug):
        workspace = get_authorized_workspace(request.user, slug, required_roles=(ClientMembership.Role.OWNER,))
        if not is_platform_admin(request.user):
            if "owner_contractor" in request.data and str(request.data.get("owner_contractor")) != str(workspace.owner_contractor_id):
                raise PermissionDenied("Only a platform administrator can change workspace ownership.")
            if "slug" in request.data and str(request.data.get("slug") or "").strip() != workspace.slug:
                raise PermissionDenied("Only a platform administrator can change workspace slug.")
        serializer = ClientWorkspaceSerializer(
            workspace, data=request.data, partial=True, context={"include_counts": True}
        )
        serializer.is_valid(raise_exception=True)
        workspace = serializer.save()
        ClientAuditLog.objects.create(
            client=workspace,
            actor=request.user,
            action="WORKSPACE_UPDATED",
            target_type="ClientWorkspace",
            target_id=str(workspace.pk),
            summary="Updated workspace configuration",
        )
        return _no_store(Response(serializer.data))


class WorkspaceApiKeyListCreateView(APIView):
    permission_classes = [IsAuthenticated, PlatformAdminOnly]

    def get(self, request, slug):
        workspace = get_object_or_404(ClientWorkspace, slug=slug)
        rows = workspace.api_keys.all()
        return _no_store(Response(ClientApiKeySerializer(rows, many=True).data))

    @transaction.atomic
    def post(self, request, slug):
        workspace = get_object_or_404(ClientWorkspace, slug=slug)
        name = str(request.data.get("name") or "").strip()[:100]
        if not name:
            raise ValidationError({"name": "Enter a label for this API key."})
        scopes = request.data.get("scopes") or list(ClientApiKey.VALID_SCOPES)
        if not isinstance(scopes, list) or not scopes or set(scopes) - set(ClientApiKey.VALID_SCOPES):
            raise ValidationError({"scopes": f"Choose valid scopes from: {', '.join(ClientApiKey.VALID_SCOPES)}."})
        require_hmac = bool(request.data.get("require_hmac", True))
        expires_days = request.data.get("expires_in_days")
        expires_at = None
        if expires_days not in (None, ""):
            try:
                days = int(expires_days)
            except (TypeError, ValueError):
                raise ValidationError({"expires_in_days": "Enter a positive integer number of days."})
            if not 1 <= days <= 3650:
                raise ValidationError({"expires_in_days": "Choose between 1 and 3650 days."})
            expires_at = timezone.now() + timedelta(days=days)

        raw_key, prefix, key_hash = generate_api_key()
        hmac_secret = generate_hmac_secret() if require_hmac else ""
        key_obj = ClientApiKey.objects.create(
            client=workspace,
            name=name,
            key_prefix=prefix,
            key_hash=key_hash,
            hmac_ciphertext=encrypt_secret(hmac_secret) if hmac_secret else "",
            hmac_hint=hmac_secret[-4:] if hmac_secret else "",
            require_hmac=require_hmac,
            scopes=scopes,
            expires_at=expires_at,
            created_by=request.user,
        )
        ClientAuditLog.objects.create(
            client=workspace,
            actor=request.user,
            action="API_KEY_CREATED",
            target_type="ClientApiKey",
            target_id=str(key_obj.pk),
            summary=f"Issued key {prefix} ({', '.join(scopes)})",
        )
        data = ClientApiKeySerializer(key_obj).data
        # Raw secrets are returned exactly once at creation and never retrievable again.
        data["api_key"] = raw_key
        data["hmac_secret"] = hmac_secret
        return _no_store(Response(data, status=status.HTTP_201_CREATED))


class WorkspaceApiKeyRevokeView(APIView):
    permission_classes = [IsAuthenticated, PlatformAdminOnly]

    @transaction.atomic
    def post(self, request, slug, pk):
        workspace = get_object_or_404(ClientWorkspace, slug=slug)
        key_obj = get_object_or_404(ClientApiKey, pk=pk, client=workspace)
        if not key_obj.revoked_at:
            key_obj.revoked_at = timezone.now()
            key_obj.save(update_fields=("revoked_at",))
            ClientAuditLog.objects.create(
                client=workspace,
                actor=request.user,
                action="API_KEY_REVOKED",
                target_type="ClientApiKey",
                target_id=str(key_obj.pk),
                summary=f"Revoked key {key_obj.key_prefix}",
            )
        return _no_store(Response(ClientApiKeySerializer(key_obj).data))


class WorkspaceMemberListCreateView(APIView):
    permission_classes = [IsAuthenticated, PlatformAdminOnly]

    def get(self, request, slug):
        workspace = get_object_or_404(ClientWorkspace, slug=slug)
        return _no_store(Response(ClientMembershipSerializer(workspace.memberships.select_related("user"), many=True).data))

    @transaction.atomic
    def post(self, request, slug):
        workspace = get_object_or_404(ClientWorkspace, slug=slug)
        user_id = request.data.get("user")
        role = str(request.data.get("role") or ClientMembership.Role.VIEWER).upper()
        if role not in {c[0] for c in ClientMembership.Role.choices}:
            raise ValidationError({"role": "Invalid role."})
        user = get_object_or_404(BharathUser, pk=user_id, is_active=True)
        member, _ = ClientMembership.objects.update_or_create(
            client=workspace,
            user=user,
            defaults={"role": role, "is_active": bool(request.data.get("is_active", True))},
        )
        ClientAuditLog.objects.create(
            client=workspace,
            actor=request.user,
            action="MEMBER_UPDATED",
            target_type="ClientMembership",
            target_id=str(member.pk),
            summary=f"Set member #{user.pk} to {role}",
        )
        return _no_store(Response(ClientMembershipSerializer(member).data, status=status.HTTP_201_CREATED))


class WorkspaceAuditLogView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug):
        workspace = get_authorized_workspace(request.user, slug)
        paginator = HubPagination()
        qs = workspace.audit_logs.select_related("actor")
        page = paginator.paginate_queryset(qs, request)
        return _no_store(paginator.get_paginated_response(ClientAuditLogSerializer(page, many=True).data))


class WorkspaceWebhookListCreateView(APIView):
    permission_classes = [IsAuthenticated, PlatformAdminOnly]

    def get(self, request, slug):
        workspace = get_object_or_404(ClientWorkspace, slug=slug)
        return _no_store(Response(ClientWebhookEndpointSerializer(workspace.webhooks.all(), many=True).data))

    @transaction.atomic
    def post(self, request, slug):
        workspace = get_object_or_404(ClientWorkspace, slug=slug)
        url = str(request.data.get("url") or "").strip()
        err = webhook_url_error(url, allow_http=settings.DEBUG)
        if err:
            raise ValidationError({"url": err})
        events = request.data.get("events") or ["pricing.updated", "listing.updated"]
        if not isinstance(events, list):
            raise ValidationError({"events": "Provide a list of event names."})
        secret = generate_hmac_secret()
        webhook = ClientWebhookEndpoint.objects.create(
            client=workspace,
            url=url,
            events=[str(e)[:60] for e in events[:20]],
            secret_ciphertext=encrypt_secret(secret),
            is_active=bool(request.data.get("is_active", True)),
        )
        data = ClientWebhookEndpointSerializer(webhook).data
        data["signing_secret"] = secret
        ClientAuditLog.objects.create(
            client=workspace,
            actor=request.user,
            action="WEBHOOK_CREATED",
            target_type="ClientWebhookEndpoint",
            target_id=str(webhook.pk),
            summary="Added outbound webhook endpoint",
        )
        return _no_store(Response(data, status=status.HTTP_201_CREATED))


class WorkspaceWebhookDeleteView(APIView):
    permission_classes = [IsAuthenticated, PlatformAdminOnly]

    @transaction.atomic
    def delete(self, request, slug, pk):
        workspace = get_object_or_404(ClientWorkspace, slug=slug)
        webhook = get_object_or_404(ClientWebhookEndpoint, pk=pk, client=workspace)
        webhook.delete()
        return _no_store(Response(status=status.HTTP_204_NO_CONTENT))


# ---------------------------------------------------------------------------
# Form Data & Calculator Inquiries (Intake + Portal)
# ---------------------------------------------------------------------------

class ClientLeadIntakeView(ClientHubServerView):
    """Server-to-server endpoint for website form & calculator submissions."""

    throttle_scope = "client_intake"

    def post(self, request, slug):
        workspace, _ = authenticate_client_api_key(request, slug, "intake:write")
        if not workspace.module_enabled("forms"):
            return Response({"detail": "Forms module is disabled for this workspace."}, status=status.HTTP_403_FORBIDDEN)
        if not isinstance(request.data, dict):
            raise ValidationError({"detail": "Send a JSON object payload."})
        idem_key = str(
            request.headers.get("Idempotency-Key")
            or request.data.get("idempotencyKey")
            or request.data.get("id")
            or ""
        ).strip()
        if not idem_key:
            raise ValidationError({"idempotency_key": "Provide an Idempotency-Key header or external id."})
        inquiry, created = ingest_client_inquiry(
            workspace,
            request.data,
            idempotency_key=idem_key,
            ip_address=_client_ip(request),
            user_agent=str(request.META.get("HTTP_USER_AGENT") or "")[:255],
        )
        return _no_store(Response(
            {
                "id": inquiry.pk,
                "external_id": inquiry.external_id,
                "created": created,
                "promotion_status": inquiry.promotion_status,
                "customer_id": inquiry.customer_id,
                "lead_id": inquiry.lead_id,
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        ))


class WorkspaceInquiryListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug):
        workspace = get_authorized_workspace(request.user, slug)
        qs = workspace.inquiries.select_related("customer", "lead")
        p_status = str(request.query_params.get("promotion_status") or "").strip().upper()
        if p_status:
            qs = qs.filter(promotion_status=p_status)
        source = str(request.query_params.get("source") or "").strip()
        if source:
            qs = qs.filter(source=source)
        search = str(request.query_params.get("q") or "").strip()
        if search:
            qs = qs.filter(
                Q(name__icontains=search)
                | Q(phone__icontains=search)
                | Q(email__icontains=search)
                | Q(locality__icontains=search)
                | Q(service__icontains=search)
                | Q(external_id__icontains=search)
            )
        paginator = HubPagination()
        page = paginator.paginate_queryset(qs, request)
        return _no_store(paginator.get_paginated_response(ClientInquirySerializer(page, many=True).data))


class WorkspaceInquiryPromoteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, slug, pk):
        workspace = get_authorized_workspace(request.user, slug, required_roles=WRITE_ROLES)
        mobile = str(request.data.get("mobile") or request.data.get("phone") or "").strip()
        try:
            inquiry = promote_staged_inquiry(pk, workspace, mobile=mobile, actor=request.user)
        except ClientInquiry.DoesNotExist:
            return Response({"detail": "Inquiry not found."}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as exc:
            raise ValidationError({"mobile": str(exc)})
        return _no_store(Response(ClientInquirySerializer(inquiry).data))


class WorkspaceInquirySpamView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, slug, pk):
        workspace = get_authorized_workspace(request.user, slug, required_roles=WRITE_ROLES)
        inquiry = get_object_or_404(ClientInquiry, pk=pk, client=workspace)
        inquiry.promotion_status = ClientInquiry.PromotionStatus.SPAM
        inquiry.save(update_fields=("promotion_status", "updated_at"))
        ClientAuditLog.objects.create(
            client=workspace,
            actor=request.user,
            action="INQUIRY_MARKED_SPAM",
            target_type="ClientInquiry",
            target_id=str(inquiry.pk),
        )
        return _no_store(Response(ClientInquirySerializer(inquiry).data))


# ---------------------------------------------------------------------------
# Calculator Pricing Catalog (Portal + Cached Server Sync)
# ---------------------------------------------------------------------------

def _catalog_etag(obj: ClientPricingCatalog | None, slug: str) -> str:
    if not obj:
        return f'"{slug}-pricing-empty"'
    raw = f"{slug}:{obj.revision}:{obj.updated_at.isoformat()}"
    return '"' + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20] + '"'


class WorkspacePricingCatalogView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug):
        workspace = get_authorized_workspace(request.user, slug)
        obj = ClientPricingCatalog.objects.filter(client=workspace).first()
        if not obj:
            return _no_store(Response({"catalog": {}, "revision": 0, "updated_by_name": "", "updated_at": None}))
        return _no_store(Response(ClientPricingCatalogSerializer(obj).data))

    @transaction.atomic
    def put(self, request, slug):
        workspace = get_authorized_workspace(request.user, slug, required_roles=WRITE_ROLES)
        catalog = request.data.get("catalog")
        if not isinstance(catalog, dict):
            raise ValidationError({"catalog": "Provide a valid pricing catalog JSON object."})
        expected_rev = request.data.get("revision")
        obj = ClientPricingCatalog.objects.select_for_update().filter(client=workspace).first()
        if obj is not None:
            if expected_rev is None:
                raise ValidationError({"revision": "Provide the current revision to update the pricing catalog."})
            try:
                expected_int = int(expected_rev)
            except (TypeError, ValueError):
                raise ValidationError({"revision": "Revision must be an integer."})
            if expected_int != obj.revision:
                return _no_store(Response(
                    {
                        "detail": "Pricing catalog was updated by another user. Reload and retry.",
                        "current_revision": obj.revision,
                    },
                    status=status.HTTP_409_CONFLICT,
                ))
        if obj is None:
            obj = ClientPricingCatalog.objects.create(
                client=workspace,
                catalog=catalog,
                revision=1,
                updated_by=request.user,
            )
        else:
            obj.catalog = catalog
            obj.revision += 1
            obj.updated_by = request.user
            obj.save(update_fields=("catalog", "revision", "updated_by", "updated_at"))
        ClientAuditLog.objects.create(
            client=workspace,
            actor=request.user,
            action="PRICING_UPDATED",
            target_type="ClientPricingCatalog",
            target_id=str(obj.pk),
            summary=f"Saved pricing catalog v{obj.revision}",
        )
        schedule_client_webhooks(workspace, "pricing.updated", {"client": workspace.slug, "revision": obj.revision})
        return _no_store(Response(ClientPricingCatalogSerializer(obj).data))


class ClientPricingSyncView(ClientHubServerView):
    """Server-to-server cached pricing catalog read with ETag/304 support."""

    throttle_scope = "client_public_read"

    def get(self, request, slug):
        workspace, _ = authenticate_client_api_key(request, slug, "pricing:read")
        if not workspace.module_enabled("calculator"):
            return Response({"detail": "Calculator module is disabled for this workspace."}, status=status.HTTP_403_FORBIDDEN)
        obj = ClientPricingCatalog.objects.filter(client=workspace).first()
        etag = _catalog_etag(obj, workspace.slug)
        if _etag_matches(request, etag):
            resp = Response(status=status.HTTP_304_NOT_MODIFIED)
            resp["ETag"] = etag
            resp["Cache-Control"] = "private, max-age=300"
            return resp
        payload = (
            {"catalog": obj.catalog, "revision": obj.revision, "updatedAt": obj.updated_at.isoformat()}
            if obj else {"catalog": None, "revision": 0, "updatedAt": None}
        )
        resp = Response(payload)
        resp["ETag"] = etag
        resp["Cache-Control"] = "private, max-age=300"
        return resp


# ---------------------------------------------------------------------------
# External Website Users Directory (NO passwords or tokens allowed!)
# ---------------------------------------------------------------------------

def upsert_directory_user(client: ClientWorkspace, payload: dict) -> tuple[ClientDirectoryUser, bool]:
    forbidden = find_forbidden_secret_keys(payload)
    if forbidden:
        raise ValidationError({"detail": f"Credential/token fields are forbidden on user sync: {', '.join(forbidden[:5])}."})
    external_id = str(payload.get("external_id") or payload.get("externalId") or payload.get("id") or "").strip()[:120]
    if not external_id:
        raise ValidationError({"external_id": "External user ID is required."})
    name = str(payload.get("name") or "").strip()[:150]
    if not name:
        raise ValidationError({"name": "Name is required."})
    raw_phone = str(payload.get("phone") or payload.get("mobile") or "").strip()[:32]
    normalized_phone = normalize_mobile(raw_phone) if raw_phone else ""
    email = str(payload.get("email") or "").strip()[:254]
    customer = None
    if normalized_phone:
        customer = (
            Customer.objects.exclude(status=Customer.Status.CANCELLED)
            .filter(normalized_mobile=normalized_phone)
            .filter(
                Q(contractor=client.owner_contractor)
                | Q(
                    contractor_connections__contractor=client.owner_contractor,
                    contractor_connections__status=ContractorCustomerConnection.Status.CONNECTED,
                )
            )
            .distinct()
            .first()
        )
    reg_raw = payload.get("registered_at") or payload.get("createdAt")
    registered_at = parse_datetime(str(reg_raw)) if reg_raw else None
    if registered_at and timezone.is_naive(registered_at):
        registered_at = timezone.make_aware(registered_at)

    allowed_profile = payload.get("profile_data") if isinstance(payload.get("profile_data"), dict) else {}
    obj, created = ClientDirectoryUser.objects.update_or_create(
        client=client,
        external_id=external_id,
        defaults={
            "name": name,
            "email": email,
            "phone": raw_phone,
            "normalized_phone": normalized_phone,
            "role": str(payload.get("role") or "member").strip()[:40],
            "status": str(payload.get("status") or "active").strip()[:24],
            "email_verified": bool(payload.get("email_verified") or payload.get("emailVerified") or False),
            "customer": customer,
            "profile_data": allowed_profile,
            "registered_at": registered_at,
        },
    )
    return obj, created


class ClientUserIntakeView(ClientHubServerView):
    """Server-to-server contact profile sync. Rejects passwords, hashes, and tokens."""

    throttle_scope = "client_intake"

    @transaction.atomic
    def post(self, request, slug):
        workspace, _ = authenticate_client_api_key(request, slug, "users:write")
        if not workspace.module_enabled("directory_users"):
            return Response({"detail": "Users module is disabled for this workspace."}, status=status.HTTP_403_FORBIDDEN)
        if not isinstance(request.data, dict):
            raise ValidationError({"detail": "Send a JSON object payload."})
        user_obj, created = upsert_directory_user(workspace, request.data)
        return _no_store(Response(
            {"id": user_obj.pk, "external_id": user_obj.external_id, "created": created},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        ))


class WorkspaceDirectoryUserListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug):
        workspace = get_authorized_workspace(request.user, slug)
        qs = workspace.directory_users.select_related("customer", "client")
        search = str(request.query_params.get("q") or "").strip()
        if search:
            qs = qs.filter(
                Q(name__icontains=search) | Q(email__icontains=search) | Q(phone__icontains=search) | Q(external_id__icontains=search)
            )
        status_filter = str(request.query_params.get("status") or "").strip()
        if status_filter:
            qs = qs.filter(status=status_filter)
        paginator = HubPagination()
        page = paginator.paginate_queryset(qs, request)
        return _no_store(paginator.get_paginated_response(ClientDirectoryUserSerializer(page, many=True).data))


# ---------------------------------------------------------------------------
# Listings (To-Let / Property Listings & Gallery Items)
# ---------------------------------------------------------------------------

class WorkspaceListingListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug):
        workspace = get_authorized_workspace(request.user, slug)
        qs = workspace.listings.select_related("owner_user")
        listing_type = str(request.query_params.get("listing_type") or "").strip().upper()
        if listing_type:
            qs = qs.filter(listing_type=listing_type)
        status_filter = str(request.query_params.get("status") or "").strip()
        if status_filter:
            qs = qs.filter(status=status_filter)
        search = str(request.query_params.get("q") or "").strip()
        if search:
            qs = qs.filter(Q(title__icontains=search) | Q(locality__icontains=search) | Q(slug__icontains=search) | Q(external_id__icontains=search))
        paginator = HubPagination()
        page = paginator.paginate_queryset(qs, request)
        return _no_store(paginator.get_paginated_response(ClientListingSerializer(page, many=True).data))

    @transaction.atomic
    def post(self, request, slug):
        workspace = get_authorized_workspace(request.user, slug, required_roles=WRITE_ROLES)
        serializer = ClientListingSerializer(data=request.data, context={"workspace": workspace})
        serializer.is_valid(raise_exception=True)
        published_at = timezone.now() if serializer.validated_data.get("status") == ClientListing.Status.PUBLISHED else None
        listing = serializer.save(client=workspace, published_at=published_at)
        ClientAuditLog.objects.create(
            client=workspace,
            actor=request.user,
            action="LISTING_CREATED",
            target_type="ClientListing",
            target_id=str(listing.pk),
            summary=f"{listing.listing_type}: {listing.title[:80]}",
        )
        schedule_client_webhooks(workspace, "listing.updated", {"client": workspace.slug, "listing_type": listing.listing_type, "id": listing.external_id})
        return _no_store(Response(ClientListingSerializer(listing).data, status=status.HTTP_201_CREATED))


class WorkspaceListingDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug, pk):
        workspace = get_authorized_workspace(request.user, slug)
        listing = get_object_or_404(ClientListing, pk=pk, client=workspace)
        return _no_store(Response(ClientListingSerializer(listing).data))

    @transaction.atomic
    def patch(self, request, slug, pk):
        workspace = get_authorized_workspace(request.user, slug, required_roles=WRITE_ROLES)
        listing = get_object_or_404(ClientListing, pk=pk, client=workspace)
        serializer = ClientListingSerializer(listing, data=request.data, partial=True, context={"workspace": workspace})
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        if updated.status == ClientListing.Status.PUBLISHED and not updated.published_at:
            updated.published_at = timezone.now()
            updated.save(update_fields=("published_at",))
        ClientAuditLog.objects.create(
            client=workspace,
            actor=request.user,
            action="LISTING_UPDATED",
            target_type="ClientListing",
            target_id=str(updated.pk),
            summary=f"{updated.listing_type}: {updated.title[:80]} ({updated.status})",
        )
        schedule_client_webhooks(workspace, "listing.updated", {"client": workspace.slug, "listing_type": updated.listing_type, "id": updated.external_id})
        return _no_store(Response(ClientListingSerializer(updated).data))

    @transaction.atomic
    def delete(self, request, slug, pk):
        workspace = get_authorized_workspace(request.user, slug, required_roles=WRITE_ROLES)
        listing = get_object_or_404(ClientListing, pk=pk, client=workspace)
        listing_type, ext_id = listing.listing_type, listing.external_id
        listing.delete()
        ClientAuditLog.objects.create(
            client=workspace,
            actor=request.user,
            action="LISTING_DELETED",
            target_type="ClientListing",
            target_id=str(pk),
            summary=f"Deleted {listing_type} ({ext_id})",
        )
        schedule_client_webhooks(workspace, "listing.updated", {"client": workspace.slug, "listing_type": listing_type, "id": ext_id})
        return _no_store(Response(status=status.HTTP_204_NO_CONTENT))


class ClientListingSyncView(ClientHubServerView):
    """Server-to-server cached listings sync (published only; strips internal_evidence)."""

    throttle_scope = "client_public_read"

    def get(self, request, slug):
        workspace, _ = authenticate_client_api_key(request, slug, "listings:read")
        if not workspace.module_enabled("listings"):
            return Response({"detail": "Listings module is disabled for this workspace."}, status=status.HTTP_403_FORBIDDEN)
        listing_type = str(request.query_params.get("type") or "").strip().upper()
        include_closed = request.query_params.get("include_closed") == "1"
        statuses = [ClientListing.Status.PUBLISHED]
        if include_closed:
            statuses.append(ClientListing.Status.CLOSED)
        qs = workspace.listings.filter(status__in=statuses)
        if listing_type:
            qs = qs.filter(listing_type=listing_type)
        items = list(qs.order_by("sort_order", "-updated_at")[:500])
        serialized = PublicClientListingSerializer(items, many=True).data
        digest = hashlib.sha256(json.dumps(serialized, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:20]
        etag = f'"{digest}"'
        if _etag_matches(request, etag):
            resp = Response(status=status.HTTP_304_NOT_MODIFIED)
            resp["ETag"] = etag
            resp["Cache-Control"] = "private, max-age=300"
            return resp
        resp = Response({"items": serialized})
        resp["ETag"] = etag
        resp["Cache-Control"] = "private, max-age=300"
        return resp
