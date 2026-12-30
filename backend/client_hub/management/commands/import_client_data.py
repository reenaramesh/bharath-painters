"""Idempotent importer for client forms, calculator pricing, users, and listings."""

import json
from pathlib import Path
from urllib.parse import urlsplit
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from accounts.mobile import normalize_mobile
from client_hub.crypto import find_forbidden_secret_keys
from client_hub.lead_service import ingest_client_inquiry
from client_hub.models import (
    ClientAuditLog,
    ClientDirectoryUser,
    ClientInquiry,
    ClientListing,
    ClientPricingCatalog,
    ClientQuotation,
    ClientWorkspace,
)
from client_hub.serializers import ClientQuotationSerializer
from client_hub.views import upsert_directory_user


def _normalize_media_url(url: str) -> str:
    """Rewrite connected-site /media/<file> paths into static /images/uploads/<file> to avoid colliding with Django guarded /media/."""
    cleaned = url.strip()
    if cleaned.startswith("/media/") and "/work_photos/" not in cleaned and ".." not in cleaned:
        return "/images/uploads/" + cleaned[len("/media/"):]
    return cleaned


def _filter_safe_media_urls(raw_media) -> tuple[list[str], int]:
    """Keep https://, http://, and single-slash relative paths; unpack {src} objects; count dropped items."""
    if not isinstance(raw_media, list):
        return [], 0
    safe = []
    dropped = 0
    for item in raw_media:
        if isinstance(item, dict):
            item = item.get("src") or item.get("url") or ""
        if not isinstance(item, str):
            dropped += 1
            continue
        url = _normalize_media_url(item)
        if not url:
            dropped += 1
            continue
        if url.startswith("/") and not url.startswith("//"):
            safe.append(url)
            continue
        parts = urlsplit(url)
        if parts.scheme in ("https", "http") and parts.netloc:
            safe.append(url)
        else:
            dropped += 1
    return safe, dropped


def _extract_raw_media(row: dict):
    if row.get("photos") is not None:
        return row.get("photos")
    if row.get("images") is not None:
        return row.get("images")
    single = row.get("image") or row.get("src")
    return [single] if single else []


class Command(BaseCommand):
    help = "Import JSON export data into a client_hub workspace safely (idempotent, supports --validate-only and --dry-run)."

    def add_arguments(self, parser):
        parser.add_argument("--client", required=True, help="Target ClientWorkspace slug (e.g. homerefix)")
        parser.add_argument(
            "--kind",
            required=True,
            choices=("enquiries", "pricing", "users", "tolet", "gallery", "community", "quotations"),
            help="Type of records in the JSON file",
        )
        parser.add_argument("--file", required=True, help="Path to JSON file")
        parser.add_argument("--dry-run", action="store_true", help="Run import inside transaction and roll back")
        parser.add_argument("--validate-only", action="store_true", help="Run preflight checks without writing any data")
        parser.add_argument("--report-file", default="", help="Optional path to write non-PII summary report JSON")

    def _write_report(self, report_path: str, report: dict):
        if not report_path:
            return
        target = Path(report_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, indent=2), encoding="utf-8")

    def _preflight(self, workspace: ClientWorkspace, kind: str, payload) -> tuple[dict, list[str]]:
        summary = {
            "client": workspace.slug,
            "kind": kind,
            "total_rows": 0,
            "missing_ids": 0,
            "duplicate_keys_in_file": 0,
            "will_promote": 0,
            "will_stage_email_only": 0,
            "spam_honeypot": 0,
            "dropped_media_urls": 0,
            "missing_member_refs": 0,
            "forbidden_secret_rows": 0,
            "sample_errors": [],
        }
        fatal_errors: list[str] = []

        if kind == "pricing":
            catalog = payload.get("catalog") if isinstance(payload, dict) and "catalog" in payload else payload
            if not isinstance(catalog, dict):
                fatal_errors.append("Pricing JSON must be an object or contain a 'catalog' object.")
                return summary, fatal_errors
            raw_rev = payload.get("revision") if isinstance(payload, dict) else None
            if raw_rev is not None:
                try:
                    rev_int = int(raw_rev)
                    if rev_int < 1:
                        fatal_errors.append("Pricing JSON 'revision' must be >= 1.")
                except (TypeError, ValueError):
                    fatal_errors.append("Pricing JSON 'revision' must be an integer.")
            summary["total_rows"] = 1
            return summary, fatal_errors

        rows = payload if isinstance(payload, list) else payload.get("items") or payload.get(kind) or []
        if not isinstance(rows, list):
            fatal_errors.append(f"Expected a JSON array of {kind} records.")
            return summary, fatal_errors

        summary["total_rows"] = len(rows)
        seen_keys: set[str] = set()
        known_members = (
            set(ClientDirectoryUser.objects.filter(client=workspace).values_list("external_id", flat=True))
            if kind == "tolet"
            else set()
        )

        for idx, row in enumerate(rows):
            if not isinstance(row, dict):
                if len(summary["sample_errors"]) < 10:
                    summary["sample_errors"].append(f"row[{idx}]: expected JSON object")
                continue

            if kind == "enquiries":
                key = str(row.get("idempotency_key") or row.get("idempotencyKey") or row.get("id") or row.get("external_id") or "").strip()
                if not key:
                    summary["missing_ids"] += 1
                    continue
                if key in seen_keys:
                    summary["duplicate_keys_in_file"] += 1
                seen_keys.add(key)
                hp = str(row.get("_hp") or row.get("website_url_hp") or row.get("honeypot") or "").strip()
                if hp:
                    summary["spam_honeypot"] += 1
                elif normalize_mobile(str(row.get("phone") or row.get("mobile") or "")):
                    summary["will_promote"] += 1
                else:
                    summary["will_stage_email_only"] += 1
            elif kind == "users":
                forbidden = find_forbidden_secret_keys(row)
                if forbidden:
                    summary["forbidden_secret_rows"] += 1
                    msg = f"row[{idx}]: forbidden credential keys ({', '.join(forbidden[:5])})"
                    if len(summary["sample_errors"]) < 10:
                        summary["sample_errors"].append(msg)
                    fatal_errors.append(msg)
                ext_id = str(row.get("external_id") or row.get("externalId") or row.get("id") or "").strip()
                if not ext_id:
                    summary["missing_ids"] += 1
            elif kind in ("tolet", "gallery", "community"):
                ext_id = str(row.get("id") or row.get("external_id") or "").strip()
                if not ext_id:
                    summary["missing_ids"] += 1
                    continue
                if ext_id in seen_keys:
                    summary["duplicate_keys_in_file"] += 1
                seen_keys.add(ext_id)
                _, dropped = _filter_safe_media_urls(_extract_raw_media(row))
                summary["dropped_media_urls"] += dropped
                if kind == "tolet" and row.get("memberId") and str(row["memberId"]) not in known_members:
                    summary["missing_member_refs"] += 1
            elif kind == "quotations":
                ext_id = str(row.get("id") or row.get("external_id") or "").strip()
                if not ext_id:
                    summary["missing_ids"] += 1
                    continue
                if ext_id in seen_keys:
                    summary["duplicate_keys_in_file"] += 1
                seen_keys.add(ext_id)

        return summary, fatal_errors

    def handle(self, *args, **options):
        slug = options["client"]
        kind = options["kind"]
        dry_run = bool(options["dry_run"])
        validate_only = bool(options["validate_only"])
        report_file = str(options.get("report_file") or "").strip()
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

        preflight, fatal_errors = self._preflight(workspace, kind, payload)
        if validate_only:
            report = {"mode": "validate_only", "preflight": preflight, "ok": not fatal_errors}
            self._write_report(report_file, report)
            self.stdout.write(json.dumps(report, indent=2))
            if fatal_errors:
                raise CommandError(f"Preflight validation failed: {fatal_errors[0]}")
            return

        if fatal_errors:
            report = {"mode": "aborted", "preflight": preflight, "ok": False}
            self._write_report(report_file, report)
            raise CommandError(f"Import aborted due to validation errors: {fatal_errors[0]}")

        stats = {"created": 0, "updated": 0, "skipped": 0, "errors": 0, "dropped_media_urls": 0}
        with transaction.atomic():
            if kind == "pricing":
                catalog = payload.get("catalog") if isinstance(payload, dict) and "catalog" in payload else payload
                raw_rev = payload.get("revision") if isinstance(payload, dict) else None
                parsed_rev = int(raw_rev) if raw_rev is not None else None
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
                        elif kind == "quotations":
                            ext_id = str(row.get("id") or row.get("external_id") or "").strip()[:120]
                            if not ext_id:
                                stats["errors"] += 1
                                continue
                            existing = ClientQuotation.objects.filter(client=workspace, external_id=ext_id).first()
                            enq_ext = str(row.get("enquiryId") or row.get("enquiry_external_id") or "").strip()[:120]
                            inq = ClientInquiry.objects.filter(client=workspace, external_id=enq_ext).first() if enq_ext else None
                            promo = row.get("promoDiscount") if row.get("promoDiscount") is not None else row.get("promo_discount")
                            addl = row.get("additionalDiscount") if row.get("additionalDiscount") is not None else row.get("additional_discount", 0)
                            if promo is None:
                                promo = row.get("discountAmount") or 0
                            raw_date = str(row.get("quoteDate") or row.get("quote_date") or row.get("createdAt") or "")[:10] or None
                            raw_valid = str(row.get("validUntil") or row.get("valid_until") or "")[:10] or None
                            scope = row.get("scopeSummary") or row.get("scope_summary") or {}
                            payload_q = {
                                "external_id": ext_id,
                                "quote_number": str(row.get("quoteNumber") or row.get("quote_number") or ext_id[:16])[:64],
                                "quote_name": str(row.get("quoteName") or row.get("quote_name") or "")[:220],
                                "quote_date": raw_date,
                                "valid_until": raw_valid,
                                "status": str(row.get("status") or ClientQuotation.Status.SENT).lower(),
                                "enquiry_external_id": enq_ext,
                                "inquiry": inq.pk if inq else None,
                                "customer_name": str(row.get("clientName") or row.get("customer_name") or (inq.name if inq else ""))[:150],
                                "customer_phone": str(row.get("clientPhone") or row.get("customer_phone") or (inq.phone if inq else ""))[:32],
                                "customer_email": str(row.get("clientEmail") or row.get("customer_email") or (inq.email if inq else ""))[:254],
                                "locality": str(row.get("clientLocality") or row.get("locality") or (inq.locality if inq else ""))[:150],
                                "service": str(row.get("service") or scope.get("service") or (inq.service if inq else "House Painting"))[:150],
                                "property_type": str(row.get("propertyType") or scope.get("propertyType") or (inq.property_type if inq else ""))[:100],
                                "items": row.get("items") or [],
                                "scope_summary": scope if isinstance(scope, dict) else {},
                                "include_gst": bool(row.get("includeGst", row.get("include_gst", False))),
                                "promo_discount": promo or 0,
                                "additional_discount": addl or 0,
                                "promo_label": str(row.get("promoLabel") or row.get("promo_label") or "")[:120],
                                "additional_discount_label": str(row.get("additionalDiscountLabel") or row.get("additional_discount_label") or "")[:120],
                                "revision_note": str(row.get("revisionNote") or row.get("revision_note") or "")[:240],
                                "created_by_external": str(row.get("createdBy") or row.get("created_by_external") or "")[:120],
                            }
                            if payload_q["status"] not in {c[0] for c in ClientQuotation.Status.choices}:
                                payload_q["status"] = ClientQuotation.Status.SENT
                            serializer = ClientQuotationSerializer(
                                instance=existing,
                                data=payload_q,
                                partial=False,
                                context={"workspace": workspace},
                            )
                            serializer.is_valid(raise_exception=True)
                            serializer.save(client=workspace)
                            stats["created" if existing is None else "updated"] += 1
                        elif kind in ("tolet", "gallery", "community"):
                            listing_type = (
                                ClientListing.ListingType.PROPERTY_LISTING
                                if kind == "tolet"
                                else ClientListing.ListingType.COMMUNITY_POST
                                if kind == "community"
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
                            status_val = str(row.get("status") or ("published" if kind in ("gallery", "community") else "pending_review"))
                            if status_val not in {c[0] for c in ClientListing.Status.choices}:
                                status_val = ClientListing.Status.DRAFT
                            evidence = str(row.get("evidence") or "")
                            media, dropped = _filter_safe_media_urls(_extract_raw_media(row))
                            stats["dropped_media_urls"] += dropped
                            reserved = {
                                "id", "external_id", "title", "status", "slug",
                                "locality", "category", "evidence", "photos", "images", "image", "src",
                            }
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
                                    "category": str(row.get("category") or row.get("topic") or row.get("propertyType") or "")[:100],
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

        report = {"mode": "dry_run" if dry_run else "applied", "preflight": preflight, "stats": stats, "ok": True}
        self._write_report(report_file, report)
        prefix = "[DRY RUN] " if dry_run else ""
        self.stdout.write(self.style.SUCCESS(f"{prefix}{slug} {kind}: {json.dumps(stats)}"))
