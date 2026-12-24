"""Idempotent form/calculator intake and isolated Bharath CRM promotion."""

from datetime import datetime
from decimal import Decimal, InvalidOperation
import re
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from accounts.mobile import matching_mobile_users, normalize_mobile
from accounts.models import BharathUser
from quotations.customer_contacts import save_contact_details
from quotations.customer_identity import release_deleted_customer_mobile
from quotations.lead_access import active_employees
from quotations.lead_workflow import create_lead_safely
from quotations.models import (
    ContractorCustomerConnection,
    Customer,
    CustomerConnectionAudit,
    Lead,
    LeadStageHistory,
    PortalNotification,
)
from .models import (
    ClientAuditLog,
    ClientInquiry,
    ClientLeadAttribution,
    ClientWorkspace,
)

SOURCE_TO_LEAD_SOURCE = {
    "google_ads_lp": Lead.Source.GOOGLE_ADS,
    "direct_whatsapp": Lead.Source.WHATSAPP,
    "quote_modal": Lead.Source.WEBSITE,
    "hero_form": Lead.Source.WEBSITE,
    "contact_form": Lead.Source.WEBSITE,
    "calculator": Lead.Source.WEBSITE,
    "site_inspection": Lead.Source.WEBSITE,
    "nippon_studio": Lead.Source.WEBSITE,
    "colour_studio": Lead.Source.WEBSITE,
    "framer_section": Lead.Source.WEBSITE,
    "tolet_visit": Lead.Source.WEBSITE,
    "tolet_requirement": Lead.Source.WEBSITE,
    "property_management": Lead.Source.WEBSITE,
    "community_member": Lead.Source.WEBSITE,
    "manual": Lead.Source.PHONE,
}

SOURCE_TO_CUSTOMER_SOURCE = {
    "google_ads_lp": Customer.Source.GOOGLE,
    "direct_whatsapp": Customer.Source.WHATSAPP,
    "manual": Customer.Source.PHONE,
}


def _clean_text(value, max_len: int) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
    return text[:max_len]


def _parse_iso_dt(value):
    if not value:
        return None
    if isinstance(value, datetime):
        return timezone.make_aware(value) if timezone.is_naive(value) else value
    try:
        parsed = parse_datetime(str(value).strip())
    except (ValueError, TypeError):
        return None
    if not parsed:
        return None
    return timezone.make_aware(parsed) if timezone.is_naive(parsed) else parsed


def _parse_budget(value) -> Decimal | None:
    if value in (None, ""):
        return None
    cleaned = re.sub(r"[^\d.]", "", str(value))
    if not cleaned:
        return None
    try:
        amount = Decimal(cleaned)
    except InvalidOperation:
        return None
    if amount < 0 or amount > Decimal("999999999.99"):
        return None
    return amount.quantize(Decimal("0.01"))


def _resolve_locality_assignee(client: ClientWorkspace, locality: str):
    rules = (client.settings_json or {}).get("locality_assignees") or {}
    if isinstance(rules, dict) and locality:
        loc_lower = locality.strip().lower()
        for zone_key, user_id in rules.items():
            if str(zone_key).strip().lower() in loc_lower:
                try:
                    uid = int(user_id)
                except (TypeError, ValueError):
                    continue
                if uid == client.owner_contractor_id:
                    return client.owner_contractor
                membership = active_employees(client.owner_contractor).filter(painter_id=uid).first()
                if membership:
                    return membership.painter
    if client.default_assignee_id:
        if client.default_assignee_id == client.owner_contractor_id:
            return client.owner_contractor
        membership = active_employees(client.owner_contractor).filter(painter_id=client.default_assignee_id).first()
        if membership:
            return membership.painter
    return client.owner_contractor


def _connect_contractor_safely(customer: Customer, contractor: BharathUser, *, ip_address=None, user_agent=""):
    now = timezone.now()
    activated_portal = bool(customer.portal_user_id and customer.portal_user.has_usable_password())
    default_status = (
        ContractorCustomerConnection.Status.PENDING
        if activated_portal
        else ContractorCustomerConnection.Status.CONNECTED
    )
    relation, created = ContractorCustomerConnection.objects.select_for_update().get_or_create(
        customer=customer,
        contractor=contractor,
        defaults={
            "requested_by": contractor,
            "status": default_status,
            "connected_at": None if activated_portal else now,
            "origin": ContractorCustomerConnection.Origin.CONTACT_SAVE,
        },
    )
    if created:
        CustomerConnectionAudit.objects.create(
            connection=relation,
            customer=customer,
            contractor=contractor,
            performed_by=contractor,
            performed_by_role=contractor.role,
            action=(
                CustomerConnectionAudit.Actions.REQUESTED
                if activated_portal
                else CustomerConnectionAudit.Actions.CONTACT_SAVED
            ),
            ip_address=ip_address or None,
            user_agent=str(user_agent or "")[:255],
        )
    return relation


def _build_lead_description(inquiry: ClientInquiry, client: ClientWorkspace) -> str:
    parts = [f"Source website: {client.name} ({inquiry.source})"]
    if inquiry.property_type:
        parts.append(f"Property: {inquiry.property_type}")
    if inquiry.carpet_area:
        parts.append(f"Area: {inquiry.carpet_area}")
    if inquiry.locality:
        parts.append(f"Locality: {inquiry.locality}")
    if inquiry.preferred_date:
        schedule = inquiry.preferred_date + (f" ({inquiry.time_window})" if inquiry.time_window else "")
        parts.append(f"Preferred visit: {schedule}")
    scope = inquiry.calculator_scope or {}
    if isinstance(scope, dict) and scope:
        line = "Calculator: " + " | ".join(
            str(x) for x in (
                scope.get("surfaceScope"),
                scope.get("productName"),
                scope.get("coatLabel"),
                f"{scope.get('totalPaintableSqFt')} sq.ft" if scope.get("totalPaintableSqFt") else "",
                f"INR {scope.get('netTotal')}" if scope.get("netTotal") is not None else "",
            ) if x
        )
        parts.append(line)
    shades = inquiry.selected_shades or {}
    if isinstance(shades, dict) and any(shades.values()):
        shade_bits = [f"{k}: {v}" for k, v in shades.items() if v]
        parts.append("Selected shades: " + ", ".join(shade_bits))
    if inquiry.notes:
        parts.append(f"\nNotes:\n{inquiry.notes}")
    return "\n".join(parts)[:4000]


def _promote_inquiry_locked(inquiry: ClientInquiry, *, actor=None, ip_address=None, user_agent="") -> ClientInquiry:
    """Promote a locked ClientInquiry into Bharath Customer + isolated Contact + Lead."""
    client = inquiry.client
    contractor = client.owner_contractor
    normalized = inquiry.normalized_phone or normalize_mobile(inquiry.phone)
    if not normalized:
        inquiry.promotion_status = ClientInquiry.PromotionStatus.STAGED
        inquiry.promotion_error = "Valid mobile number required before promoting to CRM customer."
        inquiry.save(update_fields=("promotion_status", "promotion_error", "updated_at"))
        return inquiry

    matches = matching_mobile_users(normalized)
    existing_account = matches[0] if matches else None
    if existing_account and existing_account.role != BharathUser.Roles.CUSTOMER:
        inquiry.promotion_status = ClientInquiry.PromotionStatus.ERROR
        inquiry.promotion_error = f"Mobile belongs to a {existing_account.get_role_display()} account."
        inquiry.save(update_fields=("promotion_status", "promotion_error", "updated_at"))
        return inquiry

    release_deleted_customer_mobile(normalized)
    customer = (
        Customer.objects.select_for_update()
        .exclude(status=Customer.Status.CANCELLED)
        .filter(normalized_mobile=normalized)
        .first()
    )
    customer_source = SOURCE_TO_CUSTOMER_SOURCE.get(inquiry.source, Customer.Source.WEBSITE)
    if not customer:
        try:
            with transaction.atomic():
                customer = Customer.objects.create(
                    contractor=contractor,
                    name=inquiry.name or "Website Enquiry",
                    mobile=normalized,
                    email=inquiry.email,
                    city=client.default_city,
                    address=inquiry.locality,
                    source=customer_source,
                    requirement=inquiry.service[:500],
                    notes=inquiry.notes[:1000],
                    next_follow_up=inquiry.follow_up_at,
                )
        except IntegrityError:
            customer = (
                Customer.objects.select_for_update()
                .exclude(status=Customer.Status.CANCELLED)
                .filter(normalized_mobile=normalized)
                .first()
            )
            if not customer:
                raise

    # Private contact record scoped strictly to this client's owner_contractor.
    save_contact_details(
        customer,
        contractor,
        {
            "name": inquiry.name or customer.name,
            "mobile": normalized,
            "email": inquiry.email,
            "address": inquiry.locality,
            "city": client.default_city,
            "source": customer_source,
            "requirement": inquiry.service[:500],
            "notes": inquiry.notes[:1000],
            "next_follow_up": inquiry.follow_up_at.isoformat() if inquiry.follow_up_at else None,
        },
    )
    _connect_contractor_safely(customer, contractor, ip_address=ip_address, user_agent=user_agent)

    lead_source = SOURCE_TO_LEAD_SOURCE.get(inquiry.source, Lead.Source.WEBSITE)
    assignee = _resolve_locality_assignee(client, inquiry.locality)
    estimated_value = _parse_budget(
        (inquiry.calculator_scope or {}).get("netTotal") or inquiry.estimated_budget
    )
    title = (f"{inquiry.service or 'Service Enquiry'}" + (f" · {inquiry.locality}" if inquiry.locality else ""))[:180]
    lead, created = create_lead_safely(
        contractor=contractor,
        customer=customer,
        assigned_user=assignee,
        title=title,
        description=_build_lead_description(inquiry, client),
        source=lead_source,
        source_detail=f"{client.slug}:{inquiry.source}"[:255],
        creation_key=f"client-{client.slug}-{inquiry.pk}"[:100],
        priority=Lead.Priority.HIGH if (inquiry.calculator_scope or inquiry.source == "site_inspection") else Lead.Priority.MEDIUM,
        estimated_value=estimated_value,
        site_visit_required=inquiry.source in {"site_inspection", "tolet_visit"},
        next_follow_up=inquiry.follow_up_at,
        notes=inquiry.notes[:2000],
    )
    if created:
        LeadStageHistory.objects.create(
            lead=lead,
            from_stage="",
            to_stage=lead.stage,
            note=f"Captured from {client.name} ({inquiry.source})"[:240],
            changed_by=actor,
        )
        PortalNotification.objects.create(
            recipient=assignee,
            actor=actor,
            event_type="LEAD_ASSIGNED",
            title=f"New {client.name} enquiry",
            message=f"{lead.reference_no}: {inquiry.name or normalized} · {inquiry.service or 'Enquiry'} ({inquiry.locality or client.default_city})",
            link=f"/opportunities/{lead.pk}",
        )

    attr = inquiry.attribution or {}
    ClientLeadAttribution.objects.update_or_create(
        lead=lead,
        defaults={
            "client": client,
            "inquiry": inquiry,
            "external_ref": inquiry.external_id[:120],
            "source_channel": inquiry.source[:60],
            "locality": inquiry.locality[:150],
            "utm_source": _clean_text(attr.get("utmSource") or attr.get("utm_source"), 120),
            "utm_medium": _clean_text(attr.get("utmMedium") or attr.get("utm_medium"), 120),
            "utm_campaign": _clean_text(attr.get("utmCampaign") or attr.get("utm_campaign"), 160),
            "utm_term": _clean_text(attr.get("utmTerm") or attr.get("utm_term"), 160),
            "landing_path": _clean_text(attr.get("landingPath") or attr.get("landing_path"), 255),
            "gclid": _clean_text(attr.get("gclid"), 160),
            "fbclid": _clean_text(attr.get("fbclid"), 160),
        },
    )

    inquiry.normalized_phone = normalized
    inquiry.customer = customer
    inquiry.lead = lead
    inquiry.promotion_status = ClientInquiry.PromotionStatus.PROMOTED
    inquiry.promotion_error = ""
    inquiry.save(update_fields=("normalized_phone", "customer", "lead", "promotion_status", "promotion_error", "updated_at"))
    return inquiry


@transaction.atomic
def ingest_client_inquiry(
    client: ClientWorkspace,
    payload: dict,
    *,
    idempotency_key: str = "",
    ip_address=None,
    user_agent: str = "",
    actor=None,
    promote: bool | None = None,
) -> tuple[ClientInquiry, bool]:
    """Ingest a website form/calculator submission idempotently."""
    external_id = _clean_text(payload.get("id") or payload.get("externalId") or payload.get("external_id"), 120)
    key = _clean_text(idempotency_key or external_id, 120)
    if not key:
        raise ValueError("idempotency_key or external id is required.")

    existing = ClientInquiry.objects.select_for_update().filter(client=client, idempotency_key=key).first()
    if existing:
        return existing, False

    raw_phone = _clean_text(payload.get("phone") or payload.get("mobile"), 32)
    normalized_phone = normalize_mobile(raw_phone) if raw_phone else ""
    hp_value = _clean_text(payload.get("_hp") or payload.get("website_url_hp") or payload.get("honeypot"), 120)

    calc_scope = payload.get("calculatorScope") if payload.get("calculatorScope") is not None else payload.get("calculator_scope")
    if not isinstance(calc_scope, dict):
        calc_scope = {}
    selected_shades = payload.get("selectedShades") if payload.get("selectedShades") is not None else payload.get("selected_shades")
    if not isinstance(selected_shades, dict):
        selected_shades = {}
    attribution = payload.get("attribution")
    if not isinstance(attribution, dict):
        attribution = {}

    known_keys = {
        "id", "externalId", "external_id", "idempotencyKey", "idempotency_key",
        "name", "phone", "mobile", "email", "service", "propertyType", "property_type",
        "carpetArea", "carpet_area", "locality", "source", "status",
        "estimatedBudget", "estimated_budget", "preferredDate", "preferred_date",
        "timeWindow", "time_window", "notes", "calculatorScope", "calculator_scope",
        "selectedShades", "selected_shades", "attribution", "assignedTo", "assigned_to",
        "followUpAt", "follow_up_at", "createdAt", "created_at", "_hp", "website_url_hp", "honeypot",
    }
    extra_fields = {
        str(k)[:60]: v for k, v in payload.items()
        if k not in known_keys and isinstance(v, (str, int, float, bool, type(None)))
    }

    inquiry = ClientInquiry.objects.create(
        client=client,
        external_id=external_id,
        idempotency_key=key,
        name=_clean_text(payload.get("name"), 150),
        phone=raw_phone,
        normalized_phone=normalized_phone,
        email=_clean_text(payload.get("email"), 254),
        service=_clean_text(payload.get("service"), 150),
        property_type=_clean_text(payload.get("propertyType") or payload.get("property_type"), 100),
        carpet_area=_clean_text(payload.get("carpetArea") or payload.get("carpet_area"), 80),
        locality=_clean_text(payload.get("locality"), 150),
        source=_clean_text(payload.get("source"), 60) or "website",
        status=_clean_text(payload.get("status"), 40) or "new",
        estimated_budget=_clean_text(payload.get("estimatedBudget") or payload.get("estimated_budget"), 100),
        preferred_date=_clean_text(payload.get("preferredDate") or payload.get("preferred_date"), 40),
        time_window=_clean_text(payload.get("timeWindow") or payload.get("time_window"), 60),
        notes=_clean_text(payload.get("notes"), 4000),
        calculator_scope=calc_scope,
        selected_shades=selected_shades,
        attribution=attribution,
        extra_fields=extra_fields,
        assigned_to_external=_clean_text(payload.get("assignedTo") or payload.get("assigned_to"), 120),
        follow_up_at=_parse_iso_dt(payload.get("followUpAt") or payload.get("follow_up_at")),
        submitted_at=_parse_iso_dt(payload.get("createdAt") or payload.get("created_at")) or timezone.now(),
        promotion_status=(
            ClientInquiry.PromotionStatus.SPAM if hp_value else ClientInquiry.PromotionStatus.STAGED
        ),
    )

    should_promote = client.auto_promote_leads if promote is None else promote
    if not hp_value and should_promote and normalized_phone:
        inquiry = _promote_inquiry_locked(inquiry, actor=actor, ip_address=ip_address, user_agent=user_agent)

    return inquiry, True


@transaction.atomic
def promote_staged_inquiry(inquiry_id: int, client: ClientWorkspace, *, mobile: str = "", actor=None) -> ClientInquiry:
    inquiry = ClientInquiry.objects.select_for_update().select_related("client", "client__owner_contractor").get(
        pk=inquiry_id,
        client=client,
    )
    if inquiry.promotion_status == ClientInquiry.PromotionStatus.PROMOTED and inquiry.lead_id:
        return inquiry
    if mobile:
        normalized = normalize_mobile(mobile)
        if not normalized:
            raise ValueError("Enter a valid mobile number (include + and country code for international numbers).")
        inquiry.phone = mobile.strip()[:32]
        inquiry.normalized_phone = normalized
        inquiry.save(update_fields=("phone", "normalized_phone", "updated_at"))
    inquiry = _promote_inquiry_locked(inquiry, actor=actor)
    ClientAuditLog.objects.create(
        client=client,
        actor=actor,
        action="INQUIRY_PROMOTED",
        target_type="ClientInquiry",
        target_id=str(inquiry.pk),
        summary=f"Promotion status: {inquiry.promotion_status}",
    )
    return inquiry
