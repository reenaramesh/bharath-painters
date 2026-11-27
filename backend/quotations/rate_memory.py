"""Rate memory and property turnover history for multi-trade quotations."""
from django.db.models import Q
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import BharathUser

from .heading_classifier import infer_heading_name
from .models import Property, Quotation, QuotationItem


def _item_payload(item):
    details = item.specification_details or {}
    heading = (
        item.service_category_name_snapshot
        or item.custom_service_category
        or (item.service_category.name if item.service_category else "")
        or details.get("single_line_heading")
        or infer_heading_name(item.description or item.custom_product_type)
    )
    unit_name = (
        item.unit_name_snapshot
        or item.custom_unit
        or (item.unit.name if item.unit else "")
        or "Job"
    )
    label = (
        item.description
        or item.product_type_name_snapshot
        or item.custom_product_type
        or item.service_name_snapshot
        or "Service"
    ).strip()
    return {
        "id": item.id,
        "label": label,
        "heading": heading,
        "area_tag": item.area_tag or details.get("area_tag") or "",
        "quantity": str(item.quantity),
        "unit_id": item.unit_id,
        "unit_name": unit_name,
        "rate": str(item.rate),
        "paid_by": item.paid_by,
        "service_category": item.service_category_id,
        "paint_type": item.paint_type_id,
        "service_type": item.service_type_id,
        "quotation_id": item.quotation_id,
        "quotation_number": item.quotation.quotation_number,
        "quotation_date": item.quotation.quotation_date.isoformat() if item.quotation.quotation_date else "",
        "quotation_status": item.quotation.status,
        "property_name": item.quotation.property.name if item.quotation.property_id else "",
    }


class RateMemoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role not in (BharathUser.Roles.CONTRACTOR, BharathUser.Roles.ADMIN):
            return Response({"detail": "Contractor access only."}, status=status.HTTP_403_FORBIDDEN)

        property_id = request.query_params.get("property_id")
        target_property = None
        if property_id:
            target_property = (
                Property.objects.filter(pk=property_id)
                .filter(
                    Q(contractor=request.user)
                    | Q(customer__contractor=request.user)
                    | Q(connection__contractor=request.user)
                )
                .first()
            )
            if not target_property:
                return Response({"detail": "Property not found."}, status=status.HTTP_404_NOT_FOUND)

        usable_statuses = (
            Quotation.Status.ACCEPTED,
            Quotation.Status.SCHEDULED,
            Quotation.Status.IN_PROGRESS,
            Quotation.Status.COMPLETED,
            Quotation.Status.SENT,
            Quotation.Status.VIEWED,
        )
        base_items = (
            QuotationItem.objects.filter(
                quotation__contractor=request.user,
                quotation__deleted_at__isnull=True,
                quotation__status__in=usable_statuses,
            )
            .select_related("quotation", "quotation__property", "service_category", "unit")
            .order_by("-quotation__quotation_date", "-quotation__id", "-id")
        )

        property_history = []
        if target_property:
            seen_prop_keys = set()
            for item in base_items.filter(quotation__property=target_property)[:60]:
                payload = _item_payload(item)
                dedup_key = (
                    payload["label"].lower(),
                    payload["heading"].lower(),
                    payload["area_tag"].lower(),
                    payload["rate"],
                )
                if dedup_key in seen_prop_keys:
                    continue
                seen_prop_keys.add(dedup_key)
                property_history.append(payload)
                if len(property_history) >= 20:
                    break

        community_rates = []
        community_match_label = ""
        if target_property:
            community_query = Q()
            clean_name = (target_property.name or "").strip()
            clean_pincode = (target_property.pincode or "").strip()
            clean_city = (target_property.city or "").strip()
            if clean_name:
                community_query |= Q(quotation__property__name__iexact=clean_name)
                community_match_label = clean_name
            if clean_pincode and clean_city:
                community_query |= Q(quotation__property__pincode__iexact=clean_pincode, quotation__property__city__iexact=clean_city)
                if not community_match_label:
                    community_match_label = f"{clean_city} {clean_pincode}".strip()

            if community_query:
                grouped = {}
                for item in base_items.filter(community_query).exclude(quotation__property=target_property)[:120]:
                    payload = _item_payload(item)
                    key = (payload["label"].lower(), payload["heading"].lower(), payload["unit_name"].lower())
                    if key not in grouped:
                        grouped[key] = {**payload, "usage_count": 1}
                    else:
                        grouped[key]["usage_count"] += 1
                    if len(grouped) >= 20:
                        break
                community_rates = list(grouped.values())

        return Response(
            {
                "property_id": target_property.id if target_property else None,
                "community_label": community_match_label,
                "property_history": property_history,
                "community_rates": community_rates,
            }
        )
