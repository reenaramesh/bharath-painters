"""Tenant-isolated Property Management Inspection & Data Handling Dashboard APIs."""

import csv
from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import io

from django.db.models import Prefetch, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import BharathUser

from .inspection_views import serialize_item_image
from .models import (
    ContractorCustomerConnection,
    Property,
    PropertyMeasurement,
    Quotation,
    QuotationItem,
    SiteInspectionImage,
    SiteInspectionItem,
    SiteVisit,
)

ZERO = Decimal("0.00")
Q2 = Decimal("0.01")
VALID_SEVERITIES = {c[0] for c in SiteInspectionItem.Severity.choices}
VALID_PAID_BY = {c[0] for c in QuotationItem.PaidBy.choices}


def _d(value) -> Decimal:
    return (value if isinstance(value, Decimal) else Decimal(str(value or 0))).quantize(Q2, rounding=ROUND_HALF_UP)


def _csv_safe(value) -> str:
    text = "" if value is None else str(value)
    text = text.replace("\r\n", " ").replace("\r", " ").replace("\n", " ")
    if text and text[0] in ("=", "+", "-", "@", "\t"):
        return "'" + text
    return text


def _ensure_dashboard_role(user):
    if not user or not user.is_authenticated or not user.is_active:
        raise PermissionDenied("Authentication required.")
    if user.role not in (BharathUser.Roles.CONTRACTOR, BharathUser.Roles.ADMIN) and not user.is_superuser:
        raise PermissionDenied("Property management dashboard is available to contractors and administrators only.")


def _is_admin(user) -> bool:
    return bool(user.is_superuser or user.role == BharathUser.Roles.ADMIN)


def _scoped_properties(user):
    if _is_admin(user):
        return Property.objects.select_related("customer", "contractor")
    return (
        Property.objects.select_related("customer", "contractor")
        .filter(
            Q(contractor=user)
            | Q(
                connection__contractor=user,
                connection__status=ContractorCustomerConnection.Status.CONNECTED,
            )
            | Q(
                contractor__isnull=True,
                customer__contractor=user,
            )
        )
        .distinct()
    )


def _scoped_visits(user):
    qs = SiteVisit.objects.select_related("property", "customer", "contractor")
    if _is_admin(user):
        return qs
    return qs.filter(contractor=user)


def _item_trade(item: SiteInspectionItem) -> str:
    return (
        item.custom_service_category
        or (item.service_category.name if item.service_category_id else "")
        or "Basic Repair"
    )


def _item_unit(item: SiteInspectionItem) -> str:
    return item.custom_unit or (item.unit.name if item.unit_id else "") or "Job"


def _item_estimated_amount(item: SiteInspectionItem) -> Decimal:
    if item.estimated_rate is None:
        return ZERO
    return _d(item.quantity * item.estimated_rate)


def _linked_quotations_by_item(user, item_ids: list[int]) -> dict[int, tuple[int, str]]:
    if not item_ids:
        return {}
    id_set = set(item_ids)
    q_items = QuotationItem.objects.select_related("quotation").filter(
        specification_details__has_key="source_inspection_item_id"
    )
    if not _is_admin(user):
        q_items = q_items.filter(quotation__contractor=user)
    mapping: dict[int, tuple[int, str]] = {}
    for q_item in q_items.order_by("id"):
        raw_src = (q_item.specification_details or {}).get("source_inspection_item_id")
        try:
            src_id = int(raw_src)
        except (TypeError, ValueError):
            continue
        if src_id in id_set and src_id not in mapping:
            mapping[src_id] = (q_item.quotation_id, q_item.quotation.quotation_number)
    return mapping


def _parse_iso_date_param(raw: str, name: str) -> date | None:
    cleaned = str(raw or "").strip()
    if not cleaned:
        return None
    parsed = parse_date(cleaned)
    if parsed is None:
        raise ValidationError({name: f"Enter a valid YYYY-MM-DD date for {name}."})
    return parsed


class PropertyManagementDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        _ensure_dashboard_role(request.user)
        q = str(request.query_params.get("q") or "").strip()
        severity = str(request.query_params.get("severity") or "").strip().upper()
        paid_by = str(request.query_params.get("paid_by") or "").strip().upper()
        trade_filter = str(request.query_params.get("trade") or "").strip()
        date_from = _parse_iso_date_param(request.query_params.get("date_from"), "date_from")
        date_to = _parse_iso_date_param(request.query_params.get("date_to"), "date_to")

        if severity and severity not in VALID_SEVERITIES:
            raise ValidationError({"severity": "Choose ROUTINE, URGENT, or SAFETY."})
        if paid_by and paid_by not in VALID_PAID_BY:
            raise ValidationError({"paid_by": "Choose OWNER, TENANT, or SHARED."})

        properties_qs = _scoped_properties(request.user)
        visits_qs = _scoped_visits(request.user)
        today = timezone.localdate()

        items_qs = (
            SiteInspectionItem.objects.select_related(
                "site_visit",
                "site_visit__property",
                "site_visit__customer",
                "service_category",
                "unit",
            )
            .prefetch_related(
                Prefetch("images", queryset=SiteInspectionImage.objects.order_by("sort_order", "id"))
            )
            .filter(site_visit__in=visits_qs)
            .order_by("-site_visit__scheduled_date", "-id")
        )
        if severity:
            items_qs = items_qs.filter(severity=severity)
        if paid_by:
            items_qs = items_qs.filter(paid_by=paid_by)
        if date_from:
            items_qs = items_qs.filter(site_visit__scheduled_date__gte=date_from)
        if date_to:
            items_qs = items_qs.filter(site_visit__scheduled_date__lte=date_to)
        if trade_filter:
            items_qs = items_qs.filter(
                Q(custom_service_category__iexact=trade_filter)
                | Q(service_category__name__iexact=trade_filter)
            )
        if q:
            items_qs = items_qs.filter(
                Q(description__icontains=q)
                | Q(area_tag__icontains=q)
                | Q(custom_service_category__icontains=q)
                | Q(service_category__name__iexact=q)
                | Q(site_visit__property__name__icontains=q)
                | Q(site_visit__property__address__icontains=q)
                | Q(site_visit__customer__name__icontains=q)
                | Q(site_visit__reference_no__icontains=q)
            )

        items = list(items_qs)
        linked_quotes = _linked_quotations_by_item(request.user, [it.id for it in items])

        if request.query_params.get("export") == "csv":
            buffer = io.StringIO()
            writer = csv.writer(buffer)
            writer.writerow([
                "Visit Ref",
                "Visit Date",
                "Visit Status",
                "Property",
                "Customer",
                "Area",
                "Trade",
                "Finding",
                "Severity",
                "Quantity",
                "Unit",
                "Estimated Rate",
                "Estimated Amount",
                "Paid By",
                "Optional",
                "Photo Count",
                "Linked Quotation",
            ])
            for it in items:
                quote_ref = linked_quotes.get(it.id, (None, ""))[1]
                writer.writerow([
                    _csv_safe(it.site_visit.reference_no),
                    _csv_safe(it.site_visit.scheduled_date.isoformat()),
                    _csv_safe(it.site_visit.status),
                    _csv_safe(it.site_visit.property.name if it.site_visit.property_id else ""),
                    _csv_safe(it.site_visit.customer.name),
                    _csv_safe(it.area_tag or "General"),
                    _csv_safe(_item_trade(it)),
                    _csv_safe(it.description),
                    _csv_safe(it.severity),
                    _csv_safe(it.quantity),
                    _csv_safe(_item_unit(it)),
                    _csv_safe(it.estimated_rate if it.estimated_rate is not None else ""),
                    _csv_safe(_item_estimated_amount(it)),
                    _csv_safe(it.paid_by),
                    _csv_safe("Yes" if it.is_optional else "No"),
                    len(it.images.all()),
                    _csv_safe(quote_ref),
                ])
            response = HttpResponse(buffer.getvalue(), content_type="text/csv; charset=utf-8")
            response["Content-Disposition"] = (
                f'attachment; filename="property-inspections-{today.isoformat()}.csv"'
            )
            response["Cache-Control"] = "private, no-store"
            return response

        total_properties = properties_qs.count()
        inspected_property_ids = set(
            visits_qs.filter(inspection_items__isnull=False, property_id__isnull=False)
            .values_list("property_id", flat=True)
            .distinct()
        )
        scheduled_visits = visits_qs.filter(status__in=(SiteVisit.Status.SCHEDULED, SiteVisit.Status.RESCHEDULED)).count()
        overdue_visits = visits_qs.filter(
            status=SiteVisit.Status.SCHEDULED,
            scheduled_date__lt=today,
        ).count()

        estimated_total = ZERO
        owner_total = ZERO
        tenant_total = ZERO
        shared_total = ZERO
        urgent_count = 0
        safety_count = 0
        photo_count = 0
        trade_buckets: dict[str, dict] = defaultdict(lambda: {"count": 0, "estimated_total": ZERO})
        resp_buckets: dict[str, dict] = {
            "OWNER": {"count": 0, "estimated_total": ZERO},
            "TENANT": {"count": 0, "estimated_total": ZERO},
            "SHARED": {"count": 0, "estimated_total": ZERO},
        }
        visit_buckets: dict[int, dict] = {}
        recent_findings = []
        unique_quote_ids = {pair[0] for pair in linked_quotes.values()}

        for it in items:
            amount = _item_estimated_amount(it)
            trade = _item_trade(it)
            p_count = len(it.images.all())
            estimated_total += amount
            photo_count += p_count
            if it.severity == SiteInspectionItem.Severity.URGENT:
                urgent_count += 1
            elif it.severity == SiteInspectionItem.Severity.SAFETY:
                safety_count += 1

            if it.paid_by == QuotationItem.PaidBy.OWNER:
                owner_total += amount
            elif it.paid_by == QuotationItem.PaidBy.TENANT:
                tenant_total += amount
            elif it.paid_by == QuotationItem.PaidBy.SHARED:
                shared_total += amount

            trade_buckets[trade]["count"] += 1
            trade_buckets[trade]["estimated_total"] += amount
            if it.paid_by in resp_buckets:
                resp_buckets[it.paid_by]["count"] += 1
                resp_buckets[it.paid_by]["estimated_total"] += amount

            v = it.site_visit
            if v.id not in visit_buckets:
                visit_buckets[v.id] = {
                    "site_visit_id": v.id,
                    "reference_no": v.reference_no,
                    "scheduled_date": v.scheduled_date.isoformat(),
                    "status": v.status,
                    "property_id": v.property_id,
                    "property_name": v.property.name if v.property_id else "",
                    "customer_name": v.customer.name,
                    "finding_count": 0,
                    "photo_count": 0,
                    "urgent_count": 0,
                    "safety_count": 0,
                }
            visit_buckets[v.id]["finding_count"] += 1
            visit_buckets[v.id]["photo_count"] += p_count
            if it.severity == SiteInspectionItem.Severity.URGENT:
                visit_buckets[v.id]["urgent_count"] += 1
            elif it.severity == SiteInspectionItem.Severity.SAFETY:
                visit_buckets[v.id]["safety_count"] += 1

            if len(recent_findings) < 100:
                q_id, q_num = linked_quotes.get(it.id, (None, ""))
                recent_findings.append({
                    "id": it.id,
                    "site_visit_id": v.id,
                    "visit_reference": v.reference_no,
                    "scheduled_date": v.scheduled_date.isoformat(),
                    "visit_status": v.status,
                    "property_id": v.property_id,
                    "property_name": v.property.name if v.property_id else "",
                    "customer_name": v.customer.name,
                    "area_tag": it.area_tag or "General",
                    "trade": trade,
                    "description": it.description,
                    "severity": it.severity,
                    "quantity": str(it.quantity),
                    "unit_name": _item_unit(it),
                    "estimated_rate": str(it.estimated_rate) if it.estimated_rate is not None else "",
                    "estimated_amount": str(amount),
                    "paid_by": it.paid_by,
                    "is_optional": it.is_optional,
                    "photo_count": p_count,
                    "linked_quotation_id": q_id,
                    "linked_quotation_number": q_num,
                })

        trade_breakdown = sorted(
            [
                {
                    "trade": name,
                    "count": stats["count"],
                    "estimated_total": str(_d(stats["estimated_total"])),
                }
                for name, stats in trade_buckets.items()
            ],
            key=lambda row: (-row["count"], row["trade"]),
        )
        responsibility_breakdown = [
            {
                "paid_by": key,
                "count": resp_buckets[key]["count"],
                "estimated_total": str(_d(resp_buckets[key]["estimated_total"])),
            }
            for key in ("OWNER", "TENANT", "SHARED")
        ]
        recent_inspections = sorted(
            visit_buckets.values(),
            key=lambda row: (row["scheduled_date"], row["site_visit_id"]),
            reverse=True,
        )[:12]

        response = Response({
            "summary": {
                "total_properties": total_properties,
                "inspected_properties": len(inspected_property_ids),
                "scheduled_visits": scheduled_visits,
                "overdue_visits": overdue_visits,
                "open_findings": len(items),
                "urgent_findings": urgent_count,
                "safety_findings": safety_count,
                "evidence_photos": photo_count,
                "quotes_from_inspections": len(unique_quote_ids),
                "estimated_total": str(_d(estimated_total)),
                "owner_total": str(_d(owner_total)),
                "tenant_total": str(_d(tenant_total)),
                "shared_total": str(_d(shared_total)),
            },
            "trade_breakdown": trade_breakdown,
            "responsibility_breakdown": responsibility_breakdown,
            "recent_findings": recent_findings,
            "recent_inspections": recent_inspections,
        })
        response["Cache-Control"] = "private, no-store"
        return response


class PropertyInspectionSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, property_id):
        _ensure_dashboard_role(request.user)
        prop = get_object_or_404(_scoped_properties(request.user), pk=property_id)
        visits_qs = _scoped_visits(request.user).filter(property=prop).prefetch_related(
            Prefetch(
                "inspection_items",
                queryset=SiteInspectionItem.objects.select_related("service_category", "unit").prefetch_related(
                    Prefetch("images", queryset=SiteInspectionImage.objects.order_by("sort_order", "id"))
                ),
            )
        ).order_by("-scheduled_date", "-id")
        visits = list(visits_qs)
        all_items = [it for v in visits for it in v.inspection_items.all()]
        linked_quotes = _linked_quotations_by_item(request.user, [it.id for it in all_items])

        totals = {"OWNER": ZERO, "TENANT": ZERO, "SHARED": ZERO}
        severity_counts = {"ROUTINE": 0, "URGENT": 0, "SAFETY": 0}
        evidence_photos = []
        visit_timeline = []

        for v in visits:
            v_items = list(v.inspection_items.all())
            v_photos = 0
            v_urgent = 0
            v_safety = 0
            for it in v_items:
                amt = _item_estimated_amount(it)
                if it.paid_by in totals:
                    totals[it.paid_by] += amt
                if it.severity in severity_counts:
                    severity_counts[it.severity] += 1
                if it.severity == SiteInspectionItem.Severity.URGENT:
                    v_urgent += 1
                elif it.severity == SiteInspectionItem.Severity.SAFETY:
                    v_safety += 1
                imgs = list(it.images.all())
                v_photos += len(imgs)
                for img in imgs:
                    if len(evidence_photos) < 24:
                        data = serialize_item_image(img, request)
                        data["site_visit_id"] = v.id
                        data["area_tag"] = it.area_tag or "General"
                        data["trade"] = _item_trade(it)
                        evidence_photos.append(data)
            visit_timeline.append({
                "id": v.id,
                "reference_no": v.reference_no,
                "scheduled_date": v.scheduled_date.isoformat(),
                "status": v.status,
                "finding_count": len(v_items),
                "photo_count": v_photos,
                "urgent_count": v_urgent,
                "safety_count": v_safety,
            })

        quote_ids = sorted({pair[0] for pair in linked_quotes.values()})
        quotes_qs = Quotation.objects.filter(pk__in=quote_ids).only(
            "id", "quotation_number", "status", "grand_total", "quotation_date"
        )
        if not _is_admin(request.user):
            quotes_qs = quotes_qs.filter(contractor=request.user)
        linked_quote_rows = [
            {
                "id": q.id,
                "quotation_number": q.quotation_number,
                "status": q.status,
                "grand_total": str(_d(q.grand_total)),
                "quotation_date": q.quotation_date.isoformat() if q.quotation_date else "",
            }
            for q in quotes_qs
        ]
        measurements_count = PropertyMeasurement.objects.filter(property=prop).count()

        response = Response({
            "property": {
                "id": prop.id,
                "name": prop.name,
                "customer_id": prop.customer_id,
                "customer_name": prop.customer.name if prop.customer_id else "",
                "city": prop.city,
                "address": prop.address,
                "property_type": prop.property_type,
            },
            "measurements_count": measurements_count,
            "summary": {
                "visits_count": len(visits),
                "findings_count": len(all_items),
                "routine_findings": severity_counts["ROUTINE"],
                "urgent_findings": severity_counts["URGENT"],
                "safety_findings": severity_counts["SAFETY"],
                "photo_count": sum(row["photo_count"] for row in visit_timeline),
                "owner_total": str(_d(totals["OWNER"])),
                "tenant_total": str(_d(totals["TENANT"])),
                "shared_total": str(_d(totals["SHARED"])),
                "estimated_total": str(_d(totals["OWNER"] + totals["TENANT"] + totals["SHARED"])),
            },
            "visits": visit_timeline,
            "evidence_photos": evidence_photos,
            "linked_quotations": linked_quote_rows,
        })
        response["Cache-Control"] = "private, no-store"
        return response
