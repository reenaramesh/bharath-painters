"""Inspection capture and per-line-item photo views for Property Management."""

from decimal import Decimal, InvalidOperation

from django.db import transaction
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import BharathUser

from .image_utils import prepare_line_item_image_upload
from .models import (
    MAX_LINE_ITEM_IMAGES,
    ContractorCustomerConnection,
    LeadStageHistory,
    Property,
    Quotation,
    QuotationItem,
    QuotationItemImage,
    ServiceCategory,
    ServiceType,
    SiteInspectionImage,
    SiteInspectionItem,
    SiteVisit,
    Unit,
)


def serialize_item_image(image_obj, request=None):
    url = ""
    if getattr(image_obj, "image", None):
        raw_url = image_obj.image.url
        url = request.build_absolute_uri(raw_url) if request is not None else raw_url
    return {
        "id": image_obj.id,
        "image_url": url,
        "caption": image_obj.caption,
        "sort_order": image_obj.sort_order,
        "created_at": image_obj.created_at,
    }


def serialize_inspection_item(item, request=None):
    category_name = item.custom_service_category or (
        item.service_category.name if item.service_category else "Basic Repair"
    )
    unit_name = item.custom_unit or (item.unit.name if item.unit else "Job")
    return {
        "id": item.id,
        "site_visit": item.site_visit_id,
        "area_tag": item.area_tag or "General",
        "service_category": item.service_category_id,
        "service_category_name": category_name,
        "custom_service_category": item.custom_service_category,
        "service_type": item.service_type_id,
        "description": item.description,
        "severity": item.severity,
        "quantity": str(item.quantity),
        "unit": item.unit_id,
        "unit_name": unit_name,
        "custom_unit": item.custom_unit,
        "estimated_rate": str(item.estimated_rate) if item.estimated_rate is not None else "",
        "paid_by": item.paid_by,
        "is_optional": item.is_optional,
        "notes": item.notes,
        "sort_order": item.sort_order,
        "images": [serialize_item_image(img, request) for img in item.images.all()],
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


def _parse_decimal(value, field_name, *, allow_null=False, min_value=None):
    if value in (None, ""):
        if allow_null:
            return None
        raise ValidationError({field_name: f"Enter a valid {field_name.replace('_', ' ')}."})
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValidationError({field_name: f"Enter a valid {field_name.replace('_', ' ')}."}) from exc
    if min_value is not None and dec < min_value:
        raise ValidationError({field_name: f"Value cannot be less than {min_value}."})
    return dec


def _resolve_inspection_refs(data):
    category = None
    cat_val = data.get("service_category")
    if cat_val not in (None, ""):
        category = ServiceCategory.objects.filter(pk=cat_val).first()
        if not category:
            raise ValidationError({"service_category": "Select a valid trade category."})

    service_type = None
    svc_val = data.get("service_type")
    if svc_val not in (None, ""):
        service_type = ServiceType.objects.filter(pk=svc_val).first()
        if not service_type:
            raise ValidationError({"service_type": "Select a valid service type."})

    unit = None
    unit_val = data.get("unit")
    if unit_val not in (None, ""):
        unit = Unit.objects.filter(pk=unit_val).first()
        if not unit:
            raise ValidationError({"unit": "Select a valid unit."})

    return category, service_type, unit


class SiteVisitInspectionItemListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, visit_id):
        if request.user.role != BharathUser.Roles.CONTRACTOR:
            return Response({"detail": "Contractor access only."}, status=status.HTTP_403_FORBIDDEN)
        visit = SiteVisit.objects.filter(pk=visit_id, contractor=request.user).first()
        if not visit:
            return Response({"detail": "Site visit not found."}, status=status.HTTP_404_NOT_FOUND)
        items = visit.inspection_items.select_related("service_category", "unit").prefetch_related("images")
        return Response([serialize_inspection_item(item, request) for item in items])

    def post(self, request, visit_id):
        if request.user.role != BharathUser.Roles.CONTRACTOR:
            return Response({"detail": "Contractor access only."}, status=status.HTTP_403_FORBIDDEN)
        visit = SiteVisit.objects.filter(pk=visit_id, contractor=request.user).first()
        if not visit:
            return Response({"detail": "Site visit not found."}, status=status.HTTP_404_NOT_FOUND)

        description = str(request.data.get("description") or "").strip()
        if not description:
            return Response({"description": "Enter the work or issue found during inspection."}, status=status.HTTP_400_BAD_REQUEST)

        category, service_type, unit = _resolve_inspection_refs(request.data)
        custom_category = str(request.data.get("custom_service_category") or "").strip()
        custom_unit = str(request.data.get("custom_unit") or "").strip()
        if not unit and custom_unit:
            matched_unit = Unit.objects.filter(name__iexact=custom_unit).first()
            if matched_unit:
                unit = matched_unit
                custom_unit = ""

        severity = str(request.data.get("severity") or SiteInspectionItem.Severity.ROUTINE).upper()
        if severity not in {choice[0] for choice in SiteInspectionItem.Severity.choices}:
            return Response({"severity": "Select Routine, Urgent, or Safety Risk."}, status=status.HTTP_400_BAD_REQUEST)

        paid_by = str(request.data.get("paid_by") or QuotationItem.PaidBy.OWNER).upper()
        if paid_by not in {choice[0] for choice in QuotationItem.PaidBy.choices}:
            return Response({"paid_by": "Select Owner, Tenant, or Shared."}, status=status.HTTP_400_BAD_REQUEST)

        qty = _parse_decimal(request.data.get("quantity", "1"), "quantity", min_value=Decimal("0.01"))
        estimated_rate = _parse_decimal(
            request.data.get("estimated_rate"), "estimated_rate", allow_null=True, min_value=Decimal("0")
        )
        next_sort = (visit.inspection_items.order_by("-sort_order").values_list("sort_order", flat=True).first() or 0) + 1

        item = SiteInspectionItem.objects.create(
            site_visit=visit,
            area_tag=str(request.data.get("area_tag") or "General").strip()[:80] or "General",
            service_category=category,
            custom_service_category="" if category else custom_category[:150],
            service_type=service_type,
            description=description[:255],
            severity=severity,
            quantity=qty,
            unit=unit,
            custom_unit="" if unit else custom_unit[:40],
            estimated_rate=estimated_rate,
            paid_by=paid_by,
            is_optional=bool(request.data.get("is_optional", False)),
            notes=str(request.data.get("notes") or "").strip(),
            sort_order=next_sort,
            created_by=request.user,
        )
        return Response(serialize_inspection_item(item, request), status=status.HTTP_201_CREATED)


class SiteVisitInspectionItemDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, visit_id, item_id):
        if request.user.role != BharathUser.Roles.CONTRACTOR:
            return Response({"detail": "Contractor access only."}, status=status.HTTP_403_FORBIDDEN)
        item = SiteInspectionItem.objects.filter(
            pk=item_id, site_visit_id=visit_id, site_visit__contractor=request.user
        ).first()
        if not item:
            return Response({"detail": "Inspection item not found."}, status=status.HTTP_404_NOT_FOUND)

        data = request.data
        if "description" in data:
            desc = str(data.get("description") or "").strip()
            if not desc:
                return Response({"description": "Description cannot be empty."}, status=status.HTTP_400_BAD_REQUEST)
            item.description = desc[:255]
        if "area_tag" in data:
            item.area_tag = str(data.get("area_tag") or "General").strip()[:80] or "General"
        if "notes" in data:
            item.notes = str(data.get("notes") or "").strip()
        if "is_optional" in data:
            item.is_optional = bool(data.get("is_optional"))
        if "severity" in data:
            severity = str(data.get("severity") or "").upper()
            if severity not in {choice[0] for choice in SiteInspectionItem.Severity.choices}:
                return Response({"severity": "Select Routine, Urgent, or Safety Risk."}, status=status.HTTP_400_BAD_REQUEST)
            item.severity = severity
        if "paid_by" in data:
            paid_by = str(data.get("paid_by") or "").upper()
            if paid_by not in {choice[0] for choice in QuotationItem.PaidBy.choices}:
                return Response({"paid_by": "Select Owner, Tenant, or Shared."}, status=status.HTTP_400_BAD_REQUEST)
            item.paid_by = paid_by
        if "quantity" in data:
            item.quantity = _parse_decimal(data.get("quantity"), "quantity", min_value=Decimal("0.01"))
        if "estimated_rate" in data:
            item.estimated_rate = _parse_decimal(
                data.get("estimated_rate"), "estimated_rate", allow_null=True, min_value=Decimal("0")
            )
        if any(k in data for k in ("service_category", "custom_service_category", "service_type", "unit", "custom_unit")):
            category, service_type, unit = _resolve_inspection_refs({
                "service_category": data.get("service_category", item.service_category_id),
                "service_type": data.get("service_type", item.service_type_id),
                "unit": data.get("unit", item.unit_id),
            })
            if "service_category" in data:
                item.service_category = category
                if category:
                    item.custom_service_category = ""
            if "custom_service_category" in data and not item.service_category:
                item.custom_service_category = str(data.get("custom_service_category") or "").strip()[:150]
            if "service_type" in data:
                item.service_type = service_type
            if "unit" in data:
                item.unit = unit
                if unit:
                    item.custom_unit = ""
            if "custom_unit" in data and not item.unit:
                item.custom_unit = str(data.get("custom_unit") or "").strip()[:40]

        item.save()
        return Response(serialize_inspection_item(item, request))

    def delete(self, request, visit_id, item_id):
        if request.user.role != BharathUser.Roles.CONTRACTOR:
            return Response({"detail": "Contractor access only."}, status=status.HTTP_403_FORBIDDEN)
        item = SiteInspectionItem.objects.filter(
            pk=item_id, site_visit_id=visit_id, site_visit__contractor=request.user
        ).first()
        if not item:
            return Response({"detail": "Inspection item not found."}, status=status.HTTP_404_NOT_FOUND)
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class InspectionItemImageUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, item_id):
        if request.user.role != BharathUser.Roles.CONTRACTOR:
            return Response({"detail": "Contractor access only."}, status=status.HTTP_403_FORBIDDEN)
        item = SiteInspectionItem.objects.filter(pk=item_id, site_visit__contractor=request.user).first()
        if not item:
            return Response({"detail": "Inspection item not found."}, status=status.HTTP_404_NOT_FOUND)
        existing_count = item.images.count()
        if existing_count >= MAX_LINE_ITEM_IMAGES:
            return Response(
                {"detail": f"Up to {MAX_LINE_ITEM_IMAGES} photos can be attached per line item."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        image_file = prepare_line_item_image_upload(request.FILES.get("image"))
        caption = str(request.data.get("caption") or "").strip()[:180]
        record = SiteInspectionImage.objects.create(
            inspection_item=item,
            image=image_file,
            caption=caption,
            sort_order=existing_count,
            uploaded_by=request.user,
        )
        return Response(serialize_item_image(record, request), status=status.HTTP_201_CREATED)


class InspectionItemImageDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, image_id):
        if request.user.role != BharathUser.Roles.CONTRACTOR:
            return Response({"detail": "Contractor access only."}, status=status.HTTP_403_FORBIDDEN)
        record = SiteInspectionImage.objects.filter(
            pk=image_id, inspection_item__site_visit__contractor=request.user
        ).first()
        if not record:
            return Response({"detail": "Inspection image not found."}, status=status.HTTP_404_NOT_FOUND)
        record.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class StagedItemImageUploadView(APIView):
    """Upload a line-item photo before a draft quotation row is saved."""

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        if request.user.role != BharathUser.Roles.CONTRACTOR:
            return Response({"detail": "Contractor access only."}, status=status.HTTP_403_FORBIDDEN)
        image_file = prepare_line_item_image_upload(request.FILES.get("image"))
        caption = str(request.data.get("caption") or "").strip()[:180]
        record = QuotationItemImage.objects.create(
            quotation_item=None,
            contractor=request.user,
            image=image_file,
            caption=caption,
            uploaded_by=request.user,
        )
        return Response(serialize_item_image(record, request), status=status.HTTP_201_CREATED)


class QuotationItemImageUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, item_id):
        if request.user.role != BharathUser.Roles.CONTRACTOR:
            return Response({"detail": "Contractor access only."}, status=status.HTTP_403_FORBIDDEN)
        item = QuotationItem.objects.select_related("quotation").filter(
            pk=item_id, quotation__contractor=request.user, quotation__deleted_at__isnull=True
        ).first()
        if not item:
            return Response({"detail": "Quotation line item not found."}, status=status.HTTP_404_NOT_FOUND)
        if item.quotation.status != Quotation.Status.DRAFT:
            return Response(
                {"detail": "This quotation version is preserved. Open a draft revision to edit photos."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        existing_count = item.images.count()
        if existing_count >= MAX_LINE_ITEM_IMAGES:
            return Response(
                {"detail": f"Up to {MAX_LINE_ITEM_IMAGES} photos can be attached per line item."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        image_file = prepare_line_item_image_upload(request.FILES.get("image"))
        caption = str(request.data.get("caption") or "").strip()[:180]
        record = QuotationItemImage.objects.create(
            quotation_item=item,
            contractor=request.user,
            image=image_file,
            caption=caption,
            sort_order=existing_count,
            uploaded_by=request.user,
        )
        return Response(serialize_item_image(record, request), status=status.HTTP_201_CREATED)


class QuotationItemImageDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, image_id):
        if request.user.role != BharathUser.Roles.CONTRACTOR:
            return Response({"detail": "Contractor access only."}, status=status.HTTP_403_FORBIDDEN)
        record = QuotationItemImage.objects.select_related("quotation_item__quotation").filter(
            pk=image_id, contractor=request.user
        ).first()
        if not record:
            return Response({"detail": "Quotation item photo not found."}, status=status.HTTP_404_NOT_FOUND)
        if record.quotation_item and record.quotation_item.quotation.status != Quotation.Status.DRAFT:
            return Response(
                {"detail": "This quotation version is preserved. Open a draft revision to edit photos."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        record.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class SiteVisitBuildQuotationView(APIView):
    """Create a Draft Quotation directly from captured site inspection items & their photos."""

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, visit_id):
        if request.user.role != BharathUser.Roles.CONTRACTOR:
            return Response({"detail": "Contractor access only."}, status=status.HTTP_403_FORBIDDEN)
        if not request.user.is_verified and request.user.verification_status != "VERIFIED":
            return Response({"detail": "Verify your contractor profile before creating quotations."}, status=status.HTTP_403_FORBIDDEN)

        visit = SiteVisit.objects.select_related("customer", "property", "opportunity").filter(
            pk=visit_id, contractor=request.user
        ).first()
        if not visit:
            return Response({"detail": "Site visit not found."}, status=status.HTTP_404_NOT_FOUND)

        inspection_items = list(
            visit.inspection_items.select_related("service_category", "service_type", "unit").prefetch_related("images")
        )
        if not inspection_items:
            return Response(
                {"detail": "Add at least one inspection item before building a quotation."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        connection = ContractorCustomerConnection.objects.filter(
            contractor=request.user,
            customer=visit.customer,
            status=ContractorCustomerConnection.Status.CONNECTED,
        ).first()
        if not connection:
            return Response(
                {"customer": "Connect with this customer before building a quotation."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        target_property = visit.property
        if not target_property and request.data.get("property"):
            target_property = Property.objects.filter(
                pk=request.data.get("property"), customer=visit.customer
            ).first()
        if not target_property:
            target_property = Property.objects.filter(
                customer=visit.customer, contractor=request.user
            ).order_by("-created_at").first()
        if not target_property:
            return Response(
                {"property": "Add or select a property for this customer before building a quotation."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        group_by = str(request.data.get("group_by_mode") or "AREA").upper()
        if group_by not in ("TRADE", "AREA"):
            group_by = "AREA"

        from .serializers import QuotationSerializer, generate_quotation_number

        quotation = Quotation.objects.create(
            contractor=request.user,
            customer=visit.customer,
            connection=connection,
            property=target_property,
            lead=visit.opportunity,
            linked_site_visit=visit,
            quotation_number=generate_quotation_number(),
            quotation_type=Quotation.QuotationType.MANUAL_LUMPSUM,
            group_by_mode=group_by,
            status=Quotation.Status.DRAFT,
            notes=str(request.data.get("notes") or visit.notes or "").strip(),
        )

        default_unit = Unit.objects.filter(name__iexact="Job").first()
        for entry in inspection_items:
            heading_name = (
                entry.service_category.name if entry.service_category else entry.custom_service_category or "Basic Repair"
            )
            rate = entry.estimated_rate if entry.estimated_rate is not None else Decimal("0.00")
            qty = entry.quantity if entry.quantity and entry.quantity > 0 else Decimal("1.00")
            amount = (qty * rate).quantize(Decimal("0.01"))
            area_tag = entry.area_tag or "General"
            is_painting = "paint" in heading_name.lower()

            q_item = QuotationItem.objects.create(
                quotation=quotation,
                service_category=entry.service_category,
                custom_service_category="" if entry.service_category else heading_name,
                service_type=entry.service_type,
                description=entry.description,
                calculation_method=QuotationItem.CalculationMethod.MANUAL,
                is_additional_service=not is_painting,
                coats=1,
                quantity=qty,
                unit=entry.unit or (None if entry.custom_unit else default_unit),
                custom_unit="" if entry.unit else (entry.custom_unit or ("Job" if not default_unit else "")),
                rate=rate,
                amount=amount,
                area_tag=area_tag,
                included_areas=[area_tag],
                paid_by=entry.paid_by,
                is_optional=entry.is_optional,
                customer_selected=True,
                specification_details={
                    "surface": None,
                    "single_line_heading": heading_name,
                    "area_tag": area_tag,
                    "severity": entry.severity,
                    **({"inspection_notes": entry.notes} if entry.notes else {}),
                    "source_inspection_item_id": entry.id,
                },
            )
            for idx, src_img in enumerate(entry.images.all()[:MAX_LINE_ITEM_IMAGES]):
                QuotationItemImage.objects.create(
                    quotation_item=q_item,
                    contractor=request.user,
                    source_inspection_image=src_img,
                    image=src_img.image.name,
                    caption=src_img.caption,
                    sort_order=idx,
                    uploaded_by=request.user,
                )

        QuotationSerializer().calculate_totals(quotation)

        if visit.status != SiteVisit.Status.COMPLETED:
            visit.status = SiteVisit.Status.COMPLETED
            visit.save(update_fields=["status", "updated_at"])
            if visit.opportunity_id:
                LeadStageHistory.objects.create(
                    lead=visit.opportunity,
                    to_stage=visit.opportunity.stage,
                    note=f"Inspection completed and converted to draft quotation {quotation.quotation_number}",
                    changed_by=request.user,
                )

        quotation.refresh_from_db()
        return Response(
            QuotationSerializer(quotation, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )
