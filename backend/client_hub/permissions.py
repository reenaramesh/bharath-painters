from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, AuthenticationFailed
from rest_framework.permissions import BasePermission
from accounts.models import BharathUser
from .crypto import decrypt_secret, hash_api_key, verify_hmac_signature
from .models import ClientApiKey, ClientMembership, ClientWorkspace


def is_platform_admin(user) -> bool:
    return bool(
        user
        and user.is_authenticated
        and user.is_active
        and (user.is_superuser or user.role == BharathUser.Roles.ADMIN)
    )


def get_authorized_workspace(user, slug: str, *, required_roles=None) -> ClientWorkspace:
    """Resolve a ClientWorkspace and enforce admin or active membership/owner access."""
    if not user or not user.is_authenticated or not user.is_active:
        raise PermissionDenied("Authentication required.")
    workspace = ClientWorkspace.objects.select_related("owner_contractor", "default_assignee").filter(slug=slug).first()
    if not workspace:
        raise PermissionDenied("Workspace not found or access denied.")
    if is_platform_admin(user):
        return workspace
    if workspace.owner_contractor_id == user.pk:
        return workspace
    membership = ClientMembership.objects.filter(
        client=workspace,
        user=user,
        is_active=True,
    ).first()
    if not membership:
        raise PermissionDenied("You do not have access to this client workspace.")
    if required_roles and membership.role not in required_roles:
        raise PermissionDenied("Insufficient role for this workspace action.")
    return workspace


def accessible_workspaces_qs(user):
    from django.db.models import Q
    if is_platform_admin(user):
        return ClientWorkspace.objects.select_related("owner_contractor", "default_assignee")
    member_ids = ClientMembership.objects.filter(
        user=user,
        is_active=True,
    ).values_list("client_id", flat=True)
    return ClientWorkspace.objects.select_related("owner_contractor", "default_assignee").filter(
        Q(id__in=member_ids) | Q(owner_contractor=user)
    ).distinct()


def authenticate_client_api_key(request, slug: str, required_scope: str) -> tuple[ClientWorkspace, ClientApiKey]:
    """Authenticate a server-to-server call using X-Client-Key and optional HMAC-SHA256."""
    raw_key = str(request.headers.get("X-Client-Key") or "").strip()
    if not raw_key or not raw_key.startswith("bhc_"):
        raise AuthenticationFailed("Missing or invalid client API key.")
    prefix = raw_key[:12]
    digest = hash_api_key(raw_key)
    key_obj = (
        ClientApiKey.objects.select_related("client", "client__owner_contractor", "client__default_assignee")
        .filter(key_prefix=prefix, key_hash=digest, client__slug=slug)
        .first()
    )
    if not key_obj or not key_obj.is_usable():
        raise AuthenticationFailed("Client API key is invalid, expired, revoked, or workspace is paused.")
    if not key_obj.has_scope(required_scope):
        raise PermissionDenied(f"API key lacks required scope: {required_scope}.")
    if key_obj.require_hmac:
        secret = decrypt_secret(key_obj.hmac_ciphertext)
        if not secret:
            raise AuthenticationFailed("HMAC verification secret is unavailable.")
        ok, reason = verify_hmac_signature(
            secret,
            request.headers.get("X-Client-Timestamp", ""),
            request.headers.get("X-Client-Signature", ""),
            request.body,
        )
        if not ok:
            raise AuthenticationFailed(f"Invalid request signature ({reason}).")
    ClientApiKey.objects.filter(pk=key_obj.pk).update(last_used_at=timezone.now())
    return key_obj.client, key_obj


class PlatformAdminOnly(BasePermission):
    def has_permission(self, request, view):
        return is_platform_admin(request.user)
