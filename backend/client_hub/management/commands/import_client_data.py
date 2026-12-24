"""Idempotent importer for client forms, calculator pricing, users, and listings."""

import json
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from client_hub.lead_service import ingest_client_inquiry
from client_hub.models import (
    ClientAuditLog,
    ClientDirectoryUser,
    ClientListing,
    ClientPricingCatalog,
    ClientWorkspace,
)
from client_hub.views import upsert_directory_user


class Command(BaseCommand):
    help = "Import JSON export data into a client_hub workspace safely (idempotent, supports --dry-run)."

    def add_arguments(self, parser):
        parser.add_argument("--client", required=True, help="Target ClientWorkspace slug (e.g. homerefix)")
        parser.add_argument(
            "--kind",
            required=True,
            choices=("enquiries", "pricing", "users", "tolet", "gallery"),
            help="Type of records in the JSON file",
        )
        parser.add_argument("--file", required=True, help="Path to JSON file")
        parser.add_argument("--dry-run", action="store_true", help="Validate without persisting changes")

    def handle(self, *args, **options):
        slug = options["client"]
        kind = options["kind"]
        dry_run = options["dry_run"]
        file_path = Path(options["file"])
        if not file_path.is_file():
            raise CommandError(f"File not found: {file_path}")
        workspace = ClientWorkspace.objects.select_related("owner_contractor").filter(slug=slug).first()
        if not workspace:
            raise CommandError(f"ClientWorkspace '{slug}' does not exist.")
        try:
            payload = json.loads(file_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CommandError(f"Unable to parse JSON: {exc}")

        stats = {"created": 0, "updated": 0, "skipped": 0, "errors": 0}
        with transaction.atomic():
            if kind == "pricing":
                catalog = payload.get("catalog") if isinstance(payload, dict) and "catalog" in payload else payload
                if not isinstance(catalog, dict):
                    raise CommandError("Pricing JSON must be an object or contain a 'catalog' object.")
                raw_rev = payload.get("revision") if isinstance(payload, dict) else None
                parsed_rev = None
                if raw_rev is not None:
                    try:
                        parsed_rev = int(raw_rev)
                    except (TypeError, ValueError):
                        raise CommandError("Pricing JSON 'revision' must be an integer.")
                    if parsed_rev < 1:
                        raise CommandError("Pricing JSON 'revision' must be >= 1.")
                existing_catalog = ClientPricingCatalog.objects.select_for_update().filter(client=workspace).first()
                if existing_catalog is None:
                    ClientPricingCatalog.objects.create(
                        client=workspace,
                        catalog=catalog,
                        revision=parsed_rev or 1,
                    )
                    stats["created"] += 1
                else:
                    next_rev = max(existing_catalog.revision + 1, parsed_rev or 0)
                    existing_catalog.catalog = catalog
                    existing_catalog.revision = next_rev
                    existing_catalog.save(update_fields=("catalog", "revision", "updated_at"))
                    stats["updated"] += 1
            else:
                rows = payload if isinstance(payload, list) else payload.get("items") or payload.get(kind) or []
                if not isinstance(rows, list):
                    raise CommandError(f"Expected a JSON array of {kind} records.")
                for row in rows:
                    if not isinstance(row, dict):
                        stats["errors"] += 1
                        continue
                    try:
                        if kind == "enquiries":
                            _, created = ingest_client_inquiry(
                                workspace,
                                row,
                                idempotency_key=str(row.get("id") or row.get("idempotency_key") or ""),
                            )
                            stats["created" if created else "skipped"] += 1
                        elif kind == "users":
                            _, created = upsert_directory_user(workspace, row)
                            stats["created" if created else "updated"] += 1
                        elif kind in ("tolet", "gallery"):
                            listing_type = (
                                ClientListing.ListingType.PROPERTY_LISTING
                                if kind == "tolet"
                                else ClientListing.ListingType.GALLERY_ITEM
                            )
                            ext_id = str(row.get("id") or row.get("external_id") or "").strip()[:120]
                            if not ext_id:
                                stats["errors"] += 1
                                continue
                            owner_ref = None
                            if kind == "tolet" and row.get("memberId"):
                                owner_ref = ClientDirectoryUser.objects.filter(
                                    client=workspace, external_id=str(row["memberId"])
                                ).first()
                            status_val = str(row.get("status") or ("published" if kind == "gallery" else "pending_review"))
                            if status_val not in {c[0] for c in ClientListing.Status.choices}:
                                status_val = ClientListing.Status.DRAFT
                            evidence = str(row.get("evidence") or "")
                            media = row.get("photos") or row.get("images") or ([row["image"]] if row.get("image") else [])
                            if not isinstance(media, list):
                                media = []
                            media = [u.strip() for u in media if isinstance(u, str) and u.strip()]
                            reserved = {"id", "external_id", "title", "status", "slug", "locality", "category", "evidence", "photos", "images", "image"}
                            attrs = {k: v for k, v in row.items() if k not in reserved}
                            _, created = ClientListing.objects.update_or_create(
                                client=workspace,
                                listing_type=listing_type,
                                external_id=ext_id,
                                defaults={
                                    "slug": str(row.get("slug") or "")[:180],
                                    "title": str(row.get("title") or ext_id)[:220],
                                    "status": status_val,
                                    "locality": str(row.get("locality") or "")[:150],
                                    "category": str(row.get("category") or row.get("propertyType") or "")[:100],
                                    "owner_user": owner_ref,
                                    "attributes": attrs,
                                    "media_urls": media,
                                    "internal_evidence": evidence,
                                    "published_at": timezone.now() if status_val == ClientListing.Status.PUBLISHED else None,
                                },
                            )
                            stats["created" if created else "updated"] += 1
                    except Exception as exc:
                        stats["errors"] += 1
                        self.stderr.write(f"Row error ({kind}): {exc}")

            if dry_run:
                transaction.set_rollback(True)
            else:
                ClientAuditLog.objects.create(
                    client=workspace,
                    action=f"IMPORT_{kind.upper()}",
                    target_type="Import",
                    summary=f"created={stats['created']} updated={stats['updated']} skipped={stats['skipped']} errors={stats['errors']}",
                    metadata=stats,
                )

        prefix = "[DRY RUN] " if dry_run else ""
        self.stdout.write(self.style.SUCCESS(f"{prefix}{slug} {kind}: {json.dumps(stats)}"))
