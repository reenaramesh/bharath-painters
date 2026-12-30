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
from .domain_verification import generate_verification_token, verify_domain_ownership
from .lead_service import ingest_client_inquiry, promote_staged_inquiry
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
    ClientQuotationSerializer,
    ClientWebhookEndpointSerializer,
    ClientWorkspaceSerializer,
    PublicClientListingSerializer,
    WorkspaceConnectionRequestSerializer,
    _check_domain_conflict,
    compute_client_quotation_totals,
)
from .webhooks import schedule_client_webhooks

WRITE_ROLES = (ClientMembership.Role.OWNER, ClientMembership.Role.MANAGER)
MAX_PENDING_REQUESTS_PER_CONTRACTOR = 5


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

class WorkspaceConnectionRequestView(APIView):
    """Allow an active Contractor or Admin to request approval to connect a website."""

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        if not request.user.is_active or (
            request.user.role != BharathUser.Roles.CONTRACTOR and not is_platform_admin(request.user)
        ):
            raise PermissionDenied("Only contractor or administrator accounts can request website connections.")
        if not is_platform_admin(request.user):
            pending_count = ClientWorkspace.objects.filter(
                owner_contractor=request.user,
                status=ClientWorkspace.Status.PENDING_APPROVAL,
            ).count()
            if pending_count >= MAX_PENDING_REQUESTS_PER_CONTRACTOR:
                raise ValidationError({
                    "detail": f"You already have {MAX_PENDING_REQUESTS_PER_CONTRACTOR} requests awaiting review.",
                })
        serializer = WorkspaceConnectionRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        vd = serializer.validated_data
        workspace = ClientWorkspace.objects.create(
            slug=vd["slug"],
            name=vd["name"],
            status=ClientWorkspace.Status.PENDING_APPROVAL,
            owner_contractor=request.user,
            public_domain=vd["public_domain"],
            contact_email=vd.get("contact_email", ""),
            whatsapp_number=vd.get("whatsapp_number", ""),
            default_city=vd.get("default_city", "Bangalore") or "Bangalore",
            request_notes=vd.get("request_notes", ""),
            verification_token=generate_verification_token(),
        )
        ClientAuditLog.objects.create(
            client=workspace,
            actor=request.user,
            action="CONNECTION_REQUESTED",
            target_type="ClientWorkspace",
            target_id=str(workspace.pk),
            summary=f"Requested connection for {workspace.public_domain}",
            metadata={"public_domain": workspace.public_domain},
        )
        out = ClientWorkspaceSerializer(
            workspace,
            context={"include_counts": True, "include_verification_token": True},
        ).data
        out["can_manage"] = True
        out["is_owner"] = True
        return _no_store(Response(out, status=status.HTTP_201_CREATED))


class WorkspaceListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = accessible_workspaces_qs(request.user).order_by("name", "slug")
        status_filter = str(request.query_params.get("status") or "").strip().upper()
        if status_filter and status_filter in ClientWorkspace.Status.values:
            rows = rows.filter(status=status_filter)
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
        if not workspace.verification_token:
            workspace.verification_token = generate_verification_token()
            workspace.save(update_fields=("verification_token",))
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
        is_owner = workspace.owner_contractor_id == request.user.pk
        can_see_token = is_platform_admin(request.user) or is_owner
        data = ClientWorkspaceSerializer(
            workspace,
            context={"include_counts": True, "include_verification_token": can_see_token},
        ).data
        data["can_manage"] = can_see_token
        data["is_owner"] = is_owner
        return _no_store(Response(data))

    @transaction.atomic
    def patch(self, request, slug):
        workspace = get_authorized_workspace(request.user, slug, required_roles=(ClientMembership.Role.OWNER,))
        if not is_platform_admin(request.user):
            if "owner_contractor" in request.data and str(request.data.get("owner_contractor")) != str(workspace.owner_contractor_id):
                raise PermissionDenied("Only a platform administrator can change workspace ownership.")
            if "slug" in request.data and str(request.data.get("slug") or "").strip() != workspace.slug:
                raise PermissionDenied("Only a platform administrator can change workspace slug.")
            if "status" in request.data and str(request.data.get("status") or "").strip() != workspace.status:
                raise PermissionDenied("Only a platform administrator can change workspace status.")
            if "public_domain" in request.data and str(request.data.get("public_domain") or "").strip().lower() != workspace.public_domain.lower():
                raise PermissionDenied("Use resubmit after review to change a connected domain.")
        serializer = ClientWorkspaceSerializer(
            workspace,
            data=request.data,
            partial=True,
            context={
                "include_counts": True,
                "include_verification_token": is_platform_admin(request.user) or workspace.owner_contractor_id == request.user.pk,
            },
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


class WorkspaceVerifyDomainView(APIView):
    """Run an SSRF-safe ownership check against the workspace's public domain."""

    permission_classes = [IsAuthenticated]

    def post(self, request, slug):
        workspace = get_authorized_workspace(request.user, slug)
        if not (is_platform_admin(request.user) or workspace.owner_contractor_id == request.user.pk):
            raise PermissionDenied("Only the workspace owner or an administrator can verify the domain.")
        if not workspace.public_domain:
            raise ValidationError({"public_domain": "No domain is configured for this workspace."})
        method = str(request.data.get("method") or "WELL_KNOWN").strip().upper()
        if method not in ("WELL_KNOWN", "META_TAG"):
            raise ValidationError({"method": "Choose WELL_KNOWN or META_TAG."})
        if not workspace.verification_token:
            workspace.verification_token = generate_verification_token()
            workspace.save(update_fields=("verification_token",))
        verified, detail = verify_domain_ownership(
            workspace.public_domain, workspace.verification_token, method=method
        )
        if verified:
            workspace.domain_verified_at = timezone.now()
            workspace.domain_verification_method = method
            workspace.save(update_fields=("domain_verified_at", "domain_verification_method", "updated_at"))
            ClientAuditLog.objects.create(
                client=workspace,
                actor=request.user,
                action="DOMAIN_VERIFIED",
                target_type="ClientWorkspace",
                target_id=str(workspace.pk),
                summary=f"Verified {workspace.public_domain} via {method}",
            )
        else:
            ClientAuditLog.objects.create(
                client=workspace,
                actor=request.user,
                action="DOMAIN_VERIFY_FAILED",
                target_type="ClientWorkspace",
                target_id=str(workspace.pk),
                summary=f"Failed {method} check for {workspace.public_domain}",
            )
        out = ClientWorkspaceSerializer(
            workspace,
            context={"include_counts": True, "include_verification_token": True},
        ).data
        out["can_manage"] = True
        out["is_owner"] = workspace.owner_contractor_id == request.user.pk
        return _no_store(Response({"verified": verified, "detail": detail, "workspace": out}))


class WorkspaceResubmitView(APIView):
    """Allow owner contractor or admin to update and resubmit a rejected request."""

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, slug):
        workspace = get_authorized_workspace(request.user, slug)
        if not (is_platform_admin(request.user) or workspace.owner_contractor_id == request.user.pk):
            raise PermissionDenied("Only the workspace owner or an administrator can resubmit this request.")
        if workspace.status != ClientWorkspace.Status.REJECTED:
            raise ValidationError({"detail": "Only rejected connection requests can be resubmitted."})
        payload = {
            "name": request.data.get("name", workspace.name),
            "public_domain": request.data.get("public_domain", workspace.public_domain),
            "contact_email": request.data.get("contact_email", workspace.contact_email),
            "whatsapp_number": request.data.get("whatsapp_number", workspace.whatsapp_number),
            "default_city": request.data.get("default_city", workspace.default_city),
            "request_notes": request.data.get("request_notes", workspace.request_notes),
        }
        serializer = WorkspaceConnectionRequestSerializer(
            data=payload,
            context={"exclude_workspace_pk": workspace.pk},
        )
        serializer.is_valid(raise_exception=True)
        vd = serializer.validated_data
        domain_changed = vd["public_domain"].lower() != workspace.public_domain.lower()
        workspace.name = vd["name"]
        workspace.public_domain = vd["public_domain"]
        workspace.contact_email = vd.get("contact_email", "")
        workspace.whatsapp_number = vd.get("whatsapp_number", "")
        workspace.default_city = vd.get("default_city", "Bangalore") or "Bangalore"
        workspace.request_notes = vd.get("request_notes", "")
        workspace.status = ClientWorkspace.Status.PENDING_APPROVAL
        workspace.rejection_reason = ""
        if domain_changed or not workspace.verification_token:
            workspace.verification_token = generate_verification_token()
            workspace.domain_verified_at = None
            workspace.domain_verification_method = ""
        workspace.save()
        ClientAuditLog.objects.create(
            client=workspace,
            actor=request.user,
            action="WORKSPACE_RESUBMITTED",
            target_type="ClientWorkspace",
            target_id=str(workspace.pk),
            summary=f"Resubmitted {workspace.public_domain} for approval",
            metadata={"domain_changed": domain_changed},
        )
        out = ClientWorkspaceSerializer(
            workspace,
            context={"include_counts": True, "include_verification_token": True},
        ).data
        out["can_manage"] = True
        out["is_owner"] = workspace.owner_contractor_id == request.user.pk
        return _no_store(Response(out))


class WorkspaceApproveView(APIView):
    """Approve a pending/rejected/paused website request and optionally issue its API key once."""

    permission_classes = [IsAuthenticated, PlatformAdminOnly]

    @transaction.atomic
    def post(self, request, slug):
        workspace = get_object_or_404(ClientWorkspace, slug=slug)
        if workspace.status == ClientWorkspace.Status.ACTIVE:
            raise ValidationError({"detail": "This website workspace is already active."})
        if workspace.public_domain:
            _check_domain_conflict(workspace.public_domain, exclude_pk=workspace.pk)
        mark_verified = bool(request.data.get("mark_domain_verified", False))
        issue_key = bool(request.data.get("issue_key", False))
        key_name = str(request.data.get("key_name") or "Primary website server").strip()[:100]

        workspace.status = ClientWorkspace.Status.ACTIVE
        workspace.reviewed_by = request.user
        workspace.reviewed_at = timezone.now()
        workspace.rejection_reason = ""
        if mark_verified and not workspace.domain_verified_at:
            workspace.domain_verified_at = timezone.now()
            workspace.domain_verification_method = ClientWorkspace.VerificationMethod.ADMIN_MANUAL
        workspace.save()
        ClientAuditLog.objects.create(
            client=workspace,
            actor=request.user,
            action="WORKSPACE_APPROVED",
            target_type="ClientWorkspace",
            target_id=str(workspace.pk),
            summary=f"Approved {workspace.public_domain or workspace.slug}",
            metadata={"mark_domain_verified": mark_verified, "issue_key": issue_key},
        )
        issued_credentials = None
        if issue_key:
            raw_key, prefix, key_hash = generate_api_key()
            hmac_secret = generate_hmac_secret()
            key_obj = ClientApiKey.objects.create(
                client=workspace,
                name=key_name or "Primary website server",
                key_prefix=prefix,
                key_hash=key_hash,
                hmac_ciphertext=encrypt_secret(hmac_secret),
                hmac_hint=hmac_secret[-4:],
                require_hmac=True,
                scopes=list(ClientApiKey.VALID_SCOPES),
                created_by=request.user,
            )
            ClientAuditLog.objects.create(
                client=workspace,
                actor=request.user,
                action="API_KEY_CREATED",
                target_type="ClientApiKey",
                target_id=str(key_obj.pk),
                summary=f"Issued key {prefix} on approval",
            )
            issued_credentials = {
                "key_prefix": prefix,
                "api_key": raw_key,
                "hmac_secret": hmac_secret,
            }
        out = ClientWorkspaceSerializer(
            workspace,
            context={"include_counts": True, "include_verification_token": True},
        ).data
        out["can_manage"] = True
        out["is_owner"] = workspace.owner_contractor_id == request.user.pk
        if issued_credentials:
            out["issued_credentials"] = issued_credentials
        return _no_store(Response(out))


class WorkspaceRejectView(APIView):
    """Reject a pending website connection request with an explanation for the contractor."""

    permission_classes = [IsAuthenticated, PlatformAdminOnly]

    @transaction.atomic
    def post(self, request, slug):
        workspace = get_object_or_404(ClientWorkspace, slug=slug)
        if workspace.status != ClientWorkspace.Status.PENDING_APPROVAL:
            raise ValidationError({"detail": "Only pending approval requests can be rejected."})
        reason = str(request.data.get("reason") or "").strip()[:240]
        if not reason:
            raise ValidationError({"reason": "Provide a short reason so the contractor knows what to fix."})
        workspace.status = ClientWorkspace.Status.REJECTED
        workspace.reviewed_by = request.user
        workspace.reviewed_at = timezone.now()
        workspace.rejection_reason = reason
        workspace.save(update_fields=("status", "reviewed_by", "reviewed_at", "rejection_reason", "updated_at"))
        ClientAuditLog.objects.create(
            client=workspace,
            actor=request.user,
            action="WORKSPACE_REJECTED",
            target_type="ClientWorkspace",
            target_id=str(workspace.pk),
            summary=f"Rejected {workspace.public_domain or workspace.slug}: {reason[:120]}",
        )
        out = ClientWorkspaceSerializer(
            workspace,
            context={"include_counts": True, "include_verification_token": True},
        ).data
        out["can_manage"] = True
        out["is_owner"] = workspace.owner_contractor_id == request.user.pk
        return _no_store(Response(out))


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
    """Server-to-server endpoint for website form & calculator submissions (create + live status updates)."""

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

    @transaction.atomic
    def patch(self, request, slug):
        workspace, _ = authenticate_client_api_key(request, slug, "intake:write")
        if not workspace.module_enabled("forms"):
            return Response({"detail": "Forms module is disabled for this workspace."}, status=status.HTTP_403_FORBIDDEN)
        if not isinstance(request.data, dict):
            raise ValidationError({"detail": "Send a JSON object payload."})
        ext_id = str(request.data.get("id") or request.data.get("external_id") or "").strip()[:120]
        if not ext_id:
            raise ValidationError({"external_id": "Provide the enquiry external id to update."})
        inquiry = ClientInquiry.objects.filter(client=workspace).filter(
            Q(external_id=ext_id) | Q(idempotency_key=ext_id)
        ).first()
        if not inquiry:
            inquiry, created = ingest_client_inquiry(
                workspace,
                request.data,
                idempotency_key=ext_id,
                ip_address=_client_ip(request),
                user_agent=str(request.META.get("HTTP_USER_AGENT") or "")[:255],
            )
            return _no_store(Response(
                {"id": inquiry.pk, "external_id": inquiry.external_id, "created": created, "updated": False},
                status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
            ))
        update_fields = ["updated_at"]
        for req_key, model_field, max_len in (
            ("status", "status", 40),
            ("notes", "notes", 4000),
            ("assignedTo", "assigned_to_external", 120),
            ("assigned_to", "assigned_to_external", 120),
            ("locality", "locality", 150),
            ("service", "service", 150),
            ("estimatedBudget", "estimated_budget", 100),
            ("preferredDate", "preferred_date", 40),
            ("timeWindow", "time_window", 60),
        ):
            if req_key in request.data and request.data[req_key] is not None:
                setattr(inquiry, model_field, str(request.data[req_key]).strip()[:max_len])
                if model_field not in update_fields:
                    update_fields.append(model_field)
        if "followUpAt" in request.data or "follow_up_at" in request.data:
            raw_fu = request.data.get("followUpAt") if "followUpAt" in request.data else request.data.get("follow_up_at")
            if raw_fu:
                parsed_fu = parse_datetime(str(raw_fu))
                if parsed_fu and timezone.is_naive(parsed_fu):
                    parsed_fu = timezone.make_aware(parsed_fu)
                inquiry.follow_up_at = parsed_fu
            else:
                inquiry.follow_up_at = None
            update_fields.append("follow_up_at")
        inquiry.save(update_fields=update_fields)
        ClientAuditLog.objects.create(
            client=workspace,
            action="INQUIRY_SYNC_UPDATED",
            target_type="ClientInquiry",
            target_id=str(inquiry.pk),
            summary=f"Synced update ({inquiry.status}) from website",
        )
        return _no_store(Response({"id": inquiry.pk, "external_id": inquiry.external_id, "updated": True}))


class ClientLeadIntakeDetailView(ClientHubServerView):
    """Server-to-server archive/delete hook when a lead is deleted on the connected site."""

    throttle_scope = "client_intake"

    @transaction.atomic
    def delete(self, request, slug, external_id):
        workspace, _ = authenticate_client_api_key(request, slug, "intake:write")
        inquiry = ClientInquiry.objects.filter(client=workspace).filter(
            Q(external_id=external_id) | Q(idempotency_key=external_id)
        ).first()
        if not inquiry:
            return _no_store(Response({"deleted": False}, status=status.HTTP_200_OK))
        inquiry.status = "archived"
        inquiry.save(update_fields=("status", "updated_at"))
        ClientAuditLog.objects.create(
            client=workspace,
            action="INQUIRY_SYNC_ARCHIVED",
            target_type="ClientInquiry",
            target_id=str(inquiry.pk),
            summary=f"Archived {external_id} after website deletion",
        )
        return _no_store(Response({"deleted": True, "archived": True, "id": inquiry.pk}))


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


class ClientPricingIntakeView(ClientHubServerView):
    """Server-to-server pricing catalog upsert when pricing changes on the connected site."""

    throttle_scope = "client_intake"

    @transaction.atomic
    def put(self, request, slug):
        workspace, _ = authenticate_client_api_key(request, slug, "pricing:write")
        if not workspace.module_enabled("calculator"):
            return Response({"detail": "Calculator module is disabled for this workspace."}, status=status.HTTP_403_FORBIDDEN)
        if not isinstance(request.data, dict):
            raise ValidationError({"detail": "Send a JSON object payload."})
        catalog = request.data.get("catalog") if "catalog" in request.data else request.data
        if not isinstance(catalog, dict):
            raise ValidationError({"catalog": "Provide a valid pricing catalog JSON object."})
        raw_rev = request.data.get("revision")
        parsed_rev = None
        if raw_rev is not None:
            try:
                parsed_rev = int(raw_rev)
                if parsed_rev < 1:
                    parsed_rev = None
            except (TypeError, ValueError):
                parsed_rev = None
        obj = ClientPricingCatalog.objects.select_for_update().filter(client=workspace).first()
        if obj is None:
            obj = ClientPricingCatalog.objects.create(
                client=workspace,
                catalog=catalog,
                revision=parsed_rev or 1,
            )
            created = True
        else:
            obj.catalog = catalog
            obj.revision = max(obj.revision + 1, parsed_rev or 0)
            obj.save(update_fields=("catalog", "revision", "updated_at"))
            created = False
        ClientAuditLog.objects.create(
            client=workspace,
            action="PRICING_SYNC_UPDATED",
            target_type="ClientPricingCatalog",
            target_id=str(obj.pk),
            summary=f"Synced pricing catalog v{obj.revision} from website",
        )
        return _no_store(Response(
            {"revision": obj.revision, "created": created, "updated_at": obj.updated_at.isoformat()},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        ))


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


def _extract_intake_media(payload: dict) -> list[str]:
    """Unpack string URLs or {src, alt} objects; rewrite /media/<file> safely to /images/uploads/<file>."""
    raw = payload.get("media_urls")
    if raw is None:
        raw = payload.get("images") if payload.get("images") is not None else payload.get("photos")
    if not isinstance(raw, list):
        single = payload.get("image") or payload.get("src")
        raw = [single] if single else []
    safe = []
    for item in raw[:50]:
        if isinstance(item, dict):
            item = item.get("src") or item.get("url") or ""
        if not isinstance(item, str):
            continue
        url = item.strip()
        if not url or "/work_photos/" in url or ".." in url:
            continue
        if url.startswith("/media/"):
            safe.append("/images/uploads/" + url[len("/media/"):])
        elif url.startswith("/") and not url.startswith("//"):
            safe.append(url)
        else:
            from urllib.parse import urlsplit
            parts = urlsplit(url)
            if parts.scheme in ("https", "http") and parts.netloc:
                safe.append(url)
    return safe


class ClientListingIntakeView(ClientHubServerView):
    """Server-to-server upsert for To-Let / Property Listings, Gallery Items, and Community Q&A."""

    throttle_scope = "client_intake"

    @transaction.atomic
    def post(self, request, slug):
        workspace, _ = authenticate_client_api_key(request, slug, "listings:write")
        if not workspace.module_enabled("listings"):
            return Response({"detail": "Listings module is disabled for this workspace."}, status=status.HTTP_403_FORBIDDEN)
        if not isinstance(request.data, dict):
            raise ValidationError({"detail": "Send a JSON object payload."})
        row = request.data
        ext_id = str(row.get("external_id") or row.get("id") or "").strip()[:120]
        if not ext_id:
            raise ValidationError({"external_id": "Listing external ID is required."})
        raw_type = str(row.get("listing_type") or "PROPERTY_LISTING").strip().upper()
        if raw_type not in {c[0] for c in ClientListing.ListingType.choices}:
            raise ValidationError({"listing_type": "Invalid listing_type."})
        status_val = str(row.get("status") or ClientListing.Status.PENDING_REVIEW).strip().lower()
        if status_val not in {c[0] for c in ClientListing.Status.choices}:
            status_val = ClientListing.Status.DRAFT
        owner_ref = None
        member_ext = str(row.get("ownerMemberId") or row.get("memberId") or "").strip()
        if member_ext:
            owner_ref = ClientDirectoryUser.objects.filter(client=workspace, external_id=member_ext).first()
        reserved = {
            "id", "external_id", "listing_type", "title", "status", "slug",
            "locality", "category", "evidence", "media_urls", "photos", "images", "image", "src",
        }
        attrs = row.get("attributes") if isinstance(row.get("attributes"), dict) else {
            k: v for k, v in row.items() if k not in reserved
        }
        media = _extract_intake_media(row)
        existing = ClientListing.objects.filter(client=workspace, listing_type=raw_type, external_id=ext_id).first()
        published_at = (
            (existing.published_at if existing else None) or timezone.now()
            if status_val == ClientListing.Status.PUBLISHED
            else (existing.published_at if existing else None)
        )
        listing, created = ClientListing.objects.update_or_create(
            client=workspace,
            listing_type=raw_type,
            external_id=ext_id,
            defaults={
                "slug": str(row.get("slug") or "")[:180],
                "title": str(row.get("title") or ext_id)[:220],
                "status": status_val,
                "locality": str(row.get("locality") or "")[:150],
                "category": str(row.get("category") or row.get("topic") or row.get("propertyType") or "")[:100],
                "owner_user": owner_ref,
                "attributes": attrs,
                "media_urls": media,
                "internal_evidence": str(row.get("evidence") or row.get("internal_evidence") or (existing.internal_evidence if existing else "")),
                "published_at": published_at,
            },
        )
        ClientAuditLog.objects.create(
            client=workspace,
            action="LISTING_SYNC_UPSERTED",
            target_type="ClientListing",
            target_id=str(listing.pk),
            summary=f"Synced {raw_type}: {listing.title[:80]} ({status_val})",
        )
        return _no_store(Response(
            {
                "id": listing.pk,
                "external_id": listing.external_id,
                "listing_type": listing.listing_type,
                "status": listing.status,
                "created": created,
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        ))


class ClientListingIntakeDetailView(ClientHubServerView):
    """Server-to-server delete hook when a listing is removed on the connected site."""

    throttle_scope = "client_intake"

    @transaction.atomic
    def delete(self, request, slug, external_id):
        workspace, _ = authenticate_client_api_key(request, slug, "listings:write")
        listing_type = str(request.query_params.get("listing_type") or "").strip().upper()
        qs = ClientListing.objects.filter(client=workspace, external_id=external_id)
        if listing_type:
            qs = qs.filter(listing_type=listing_type)
        deleted_count, _ = qs.delete()
        if deleted_count:
            ClientAuditLog.objects.create(
                client=workspace,
                action="LISTING_SYNC_DELETED",
                target_type="ClientListing",
                target_id=external_id[:80],
                summary=f"Deleted listing {external_id} after website removal",
            )
        return _no_store(Response({"deleted": deleted_count > 0, "count": deleted_count}))


# ---------------------------------------------------------------------------
# Quotations (Portal CRUD + Server-to-Server Intake)
# ---------------------------------------------------------------------------

class WorkspaceQuotationListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug):
        workspace = get_authorized_workspace(request.user, slug)
        qs = workspace.quotations.select_related("inquiry", "bharath_quotation")
        status_filter = str(request.query_params.get("status") or "").strip().lower()
        if status_filter:
            qs = qs.filter(status=status_filter)
        inquiry_filter = str(request.query_params.get("inquiry") or "").strip()
        if inquiry_filter.isdigit():
            qs = qs.filter(inquiry_id=int(inquiry_filter))
        search = str(request.query_params.get("q") or "").strip()
        if search:
            qs = qs.filter(
                Q(quote_number__icontains=search)
                | Q(quote_name__icontains=search)
                | Q(customer_name__icontains=search)
                | Q(customer_phone__icontains=search)
                | Q(locality__icontains=search)
                | Q(service__icontains=search)
            )
        paginator = HubPagination()
        page = paginator.paginate_queryset(qs, request)
        return _no_store(paginator.get_paginated_response(ClientQuotationSerializer(page, many=True).data))

    @transaction.atomic
    def post(self, request, slug):
        workspace = get_authorized_workspace(request.user, slug, required_roles=WRITE_ROLES)
        data = request.data.copy()
        if not str(data.get("external_id") or "").strip():
            import uuid
            data["external_id"] = f"bp-{uuid.uuid4().hex[:16]}"
        serializer = ClientQuotationSerializer(data=data, context={"workspace": workspace})
        serializer.is_valid(raise_exception=True)
        quote = serializer.save(client=workspace)
        ClientAuditLog.objects.create(
            client=workspace,
            actor=request.user,
            action="QUOTATION_CREATED",
            target_type="ClientQuotation",
            target_id=str(quote.pk),
            summary=f"{quote.quote_number or quote.external_id} · INR {quote.total}",
        )
        return _no_store(Response(ClientQuotationSerializer(quote).data, status=status.HTTP_201_CREATED))


class WorkspaceQuotationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug, pk):
        workspace = get_authorized_workspace(request.user, slug)
        quote = get_object_or_404(
            ClientQuotation.objects.select_related("inquiry", "bharath_quotation"),
            pk=pk,
            client=workspace,
        )
        return _no_store(Response(ClientQuotationSerializer(quote).data))

    @transaction.atomic
    def patch(self, request, slug, pk):
        workspace = get_authorized_workspace(request.user, slug, required_roles=WRITE_ROLES)
        quote = get_object_or_404(ClientQuotation, pk=pk, client=workspace)
        serializer = ClientQuotationSerializer(quote, data=request.data, partial=True, context={"workspace": workspace})
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        ClientAuditLog.objects.create(
            client=workspace,
            actor=request.user,
            action="QUOTATION_UPDATED",
            target_type="ClientQuotation",
            target_id=str(updated.pk),
            summary=f"{updated.quote_number or updated.external_id} ({updated.status}) · INR {updated.total}",
        )
        return _no_store(Response(ClientQuotationSerializer(updated).data))

    @transaction.atomic
    def delete(self, request, slug, pk):
        workspace = get_authorized_workspace(request.user, slug, required_roles=WRITE_ROLES)
        quote = get_object_or_404(ClientQuotation, pk=pk, client=workspace)
        ref = quote.quote_number or quote.external_id
        quote.delete()
        ClientAuditLog.objects.create(
            client=workspace,
            actor=request.user,
            action="QUOTATION_DELETED",
            target_type="ClientQuotation",
            target_id=str(pk),
            summary=f"Deleted quotation {ref}",
        )
        return _no_store(Response(status=status.HTTP_204_NO_CONTENT))


class ClientQuotationIntakeView(ClientHubServerView):
    """Server-to-server endpoint for pushing connected-site quotations idempotently."""

    throttle_scope = "client_intake"

    @transaction.atomic
    def post(self, request, slug):
        workspace, _ = authenticate_client_api_key(request, slug, "quotations:write")
        if not workspace.module_enabled("quotations"):
            return Response({"detail": "Quotations module is disabled for this workspace."}, status=status.HTTP_403_FORBIDDEN)
        if not isinstance(request.data, dict):
            raise ValidationError({"detail": "Send a JSON object payload."})
        ext_id = str(request.data.get("external_id") or request.data.get("id") or "").strip()[:120]
        if not ext_id:
            raise ValidationError({"external_id": "Quotation external ID is required."})
        existing = ClientQuotation.objects.filter(client=workspace, external_id=ext_id).first()
        enquiry_ext = str(request.data.get("enquiryId") or request.data.get("enquiry_external_id") or "").strip()[:120]
        inquiry = ClientInquiry.objects.filter(client=workspace, external_id=enquiry_ext).first() if enquiry_ext else None
        raw_items = request.data.get("items") or []
        promo = request.data.get("promoDiscount") if request.data.get("promoDiscount") is not None else request.data.get("promo_discount", 0)
        addl = request.data.get("additionalDiscount") if request.data.get("additionalDiscount") is not None else request.data.get("additional_discount", 0)
        if request.data.get("promoDiscount") is None and request.data.get("promo_discount") is None and request.data.get("discountAmount") is not None:
            promo = request.data.get("discountAmount")
        payload = {
            "external_id": ext_id,
            "quote_number": str(request.data.get("quoteNumber") or request.data.get("quote_number") or "")[:64],
            "quote_name": str(request.data.get("quoteName") or request.data.get("quote_name") or "")[:220],
            "quote_date": str(request.data.get("quoteDate") or request.data.get("quote_date") or "")[:10] or None,
            "valid_until": str(request.data.get("validUntil") or request.data.get("valid_until") or "")[:10] or None,
            "enquiry_external_id": enquiry_ext,
            "inquiry": inquiry.pk if inquiry else None,
            "customer_name": str(request.data.get("clientName") or request.data.get("customer_name") or (inquiry.name if inquiry else ""))[:150],
            "customer_phone": str(request.data.get("clientPhone") or request.data.get("customer_phone") or (inquiry.phone if inquiry else ""))[:32],
            "customer_email": str(request.data.get("clientEmail") or request.data.get("customer_email") or (inquiry.email if inquiry else ""))[:254],
            "locality": str(request.data.get("clientLocality") or request.data.get("locality") or (inquiry.locality if inquiry else ""))[:150],
            "service": str(request.data.get("service") or request.data.get("enquiryService") or (inquiry.service if inquiry else ""))[:150],
            "property_type": str(request.data.get("propertyType") or request.data.get("property_type") or (inquiry.property_type if inquiry else ""))[:100],
            "items": raw_items,
            "scope_summary": request.data.get("scopeSummary") or request.data.get("scope_summary") or {},
            "include_gst": bool(request.data.get("includeGst", request.data.get("include_gst", False))),
            "promo_discount": promo or 0,
            "additional_discount": addl or 0,
            "promo_label": str(request.data.get("promoLabel") or request.data.get("promo_label") or "")[:120],
            "additional_discount_label": str(request.data.get("additionalDiscountLabel") or request.data.get("additional_discount_label") or "")[:120],
            "revision_note": str(request.data.get("revisionNote") or request.data.get("revision_note") or "")[:240],
            "created_by_external": str(request.data.get("createdBy") or request.data.get("created_by_external") or "")[:120],
            "status": str(request.data.get("status") or ClientQuotation.Status.SENT).lower(),
        }
        serializer = ClientQuotationSerializer(
            instance=existing,
            data=payload,
            partial=existing is not None,
            context={"workspace": workspace},
        )
        serializer.is_valid(raise_exception=True)
        obj = serializer.save(client=workspace)
        return _no_store(Response(
            {"id": obj.pk, "external_id": obj.external_id, "created": existing is None, "total": str(obj.total)},
            status=status.HTTP_201_CREATED if existing is None else status.HTTP_200_OK,
        ))


class ClientQuotationIntakeDetailView(ClientHubServerView):
    """Server-to-server delete/archive hook when a quotation is deleted on the connected site."""

    throttle_scope = "client_intake"

    @transaction.atomic
    def delete(self, request, slug, external_id):
        workspace, _ = authenticate_client_api_key(request, slug, "quotations:write")
        quote = ClientQuotation.objects.filter(client=workspace, external_id=external_id).first()
        if not quote:
            return _no_store(Response({"deleted": False}, status=status.HTTP_200_OK))
        quote.delete()
        ClientAuditLog.objects.create(
            client=workspace,
            action="QUOTATION_SYNC_DELETED",
            target_type="ClientQuotation",
            target_id=external_id[:80],
            summary=f"Deleted quotation {external_id} after website removal",
        )
        return _no_store(Response({"deleted": True}))
