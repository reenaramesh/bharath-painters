"""Idempotent provisioning command for a client_hub workspace and optional API key."""

from datetime import timedelta
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from accounts.mobile import matching_mobile_users, normalize_mobile
from accounts.models import BharathUser
from client_hub.crypto import encrypt_secret, generate_api_key, generate_hmac_secret
from client_hub.models import ClientApiKey, ClientAuditLog, ClientWorkspace


class Command(BaseCommand):
    help = "Create or update a ClientWorkspace idempotently, optionally issuing a one-time API key + HMAC secret."

    def add_arguments(self, parser):
        parser.add_argument("--slug", required=True, help="Workspace slug (e.g. homerefix)")
        parser.add_argument("--name", required=True, help="Display name (e.g. HomeRefix)")
        parser.add_argument("--owner-mobile", required=True, help="Mobile of active CONTRACTOR or ADMIN owner")
        parser.add_argument("--domain", default="", help="Public domain (e.g. homerefix.in)")
        parser.add_argument("--email", default="", help="Contact email")
        parser.add_argument("--whatsapp", default="", help="WhatsApp number")
        parser.add_argument("--city", default="Bangalore", help="Default city")
        parser.add_argument("--issue-key", action="store_true", help="Issue a new scoped API key + HMAC secret (shown once)")
        parser.add_argument("--key-name", default="Primary website server", help="Label for the issued API key")
        parser.add_argument("--expires-in-days", type=int, default=None, help="Optional expiry in days (1..3650)")
        parser.add_argument("--dry-run", action="store_true", help="Validate and roll back without persisting")

    def handle(self, *args, **options):
        slug = str(options["slug"] or "").strip().lower()
        name = str(options["name"] or "").strip()
        if not slug or not name:
            raise CommandError("Both --slug and --name are required.")

        raw_mobile = str(options["owner_mobile"] or "").strip()
        normalized = normalize_mobile(raw_mobile)
        matches = [
            user for user in matching_mobile_users(normalized or raw_mobile)
            if user.is_active and user.role in (BharathUser.Roles.CONTRACTOR, BharathUser.Roles.ADMIN)
        ]
        # Prefer CONTRACTOR if both a contractor/admin exist, or exact mobile match first.
        exact = [user for user in matches if user.mobile == raw_mobile]
        candidates = exact or matches
        owner = candidates[0] if candidates else None
        if owner is None:
            raise CommandError(
                f"No active CONTRACTOR or ADMIN account found for owner mobile '{raw_mobile}'."
            )

        expires_days = options.get("expires_in_days")
        expires_at = None
        if expires_days is not None:
            if not 1 <= expires_days <= 3650:
                raise CommandError("--expires-in-days must be between 1 and 3650.")
            expires_at = timezone.now() + timedelta(days=expires_days)

        dry_run = bool(options["dry_run"])
        issue_key = bool(options["issue_key"])
        issued_raw_key = ""
        issued_hmac = ""
        key_prefix = ""

        with transaction.atomic():
            workspace, created = ClientWorkspace.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name[:150],
                    "status": ClientWorkspace.Status.ACTIVE,
                    "owner_contractor": owner,
                    "public_domain": str(options["domain"] or "").strip()[:253],
                    "contact_email": str(options["email"] or "").strip()[:254],
                    "whatsapp_number": str(options["whatsapp"] or "").strip()[:25],
                    "default_city": str(options["city"] or "Bangalore").strip()[:100] or "Bangalore",
                },
            )
            action = "WORKSPACE_CREATED" if created else "WORKSPACE_BOOTSTRAPPED"
            ClientAuditLog.objects.create(
                client=workspace,
                actor=owner,
                action=action,
                target_type="ClientWorkspace",
                target_id=str(workspace.pk),
                summary=f"Bootstrapped workspace {workspace.slug}",
                metadata={"dry_run": dry_run, "owner_id": owner.pk},
            )

            if issue_key and not dry_run:
                raw_key, prefix, key_hash = generate_api_key()
                hmac_secret = generate_hmac_secret()
                key_obj = ClientApiKey.objects.create(
                    client=workspace,
                    name=str(options["key_name"] or "Primary website server").strip()[:100],
                    key_prefix=prefix,
                    key_hash=key_hash,
                    hmac_ciphertext=encrypt_secret(hmac_secret),
                    hmac_hint=hmac_secret[-4:],
                    require_hmac=True,
                    scopes=list(ClientApiKey.VALID_SCOPES),
                    expires_at=expires_at,
                    created_by=owner,
                )
                ClientAuditLog.objects.create(
                    client=workspace,
                    actor=owner,
                    action="API_KEY_CREATED",
                    target_type="ClientApiKey",
                    target_id=str(key_obj.pk),
                    summary=f"Issued key {prefix} ({len(ClientApiKey.VALID_SCOPES)} scopes)",
                    metadata={"key_prefix": prefix, "scopes": list(ClientApiKey.VALID_SCOPES)},
                )
                issued_raw_key = raw_key
                issued_hmac = hmac_secret
                key_prefix = prefix

            if dry_run:
                transaction.set_rollback(True)

        prefix_label = "[DRY RUN] " if dry_run else ""
        verb = "would create" if dry_run and created else ("created" if created else "updated")
        self.stdout.write(
            self.style.SUCCESS(f"{prefix_label}ClientWorkspace '{slug}' {verb} (owner_id={owner.pk}).")
        )
        if issue_key and dry_run:
            self.stdout.write("Dry run: skipped issuing API key and HMAC secret.")
        elif issued_raw_key:
            self.stdout.write(
                f"API Key issued (prefix={key_prefix}) — store in server env only, never commit:"
            )
            self.stdout.write(f"BHARATH_CLIENT_KEY={issued_raw_key}")
            self.stdout.write(f"BHARATH_CLIENT_HMAC_SECRET={issued_hmac}")
