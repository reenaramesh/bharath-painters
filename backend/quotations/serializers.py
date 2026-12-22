from decimal import Decimal

from datetime import date
from django.conf import settings
from django.core.serializers import python
from django.db import transaction, models
from django.db.models import Q
from rest_framework import serializers
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from accounts.models import BharathUser, ContractorProfile

from decimal import Decimal
from .models import (
    Area, MeasurementSurfaceType,
    ServiceCategory,
    ServiceType,
    WorkDescription,
    PaintType,
    PaintBrand,
    PaintColor,
    Unit,
    Customer, ContractorCustomerConnection, normalize_indian_mobile,
    CustomerFollowUp,
    Property,
    Quotation,
    QuotationRoom,
    QuotationItem, QuotationItemImage, MAX_LINE_ITEM_IMAGES, WorkChange, WorkChangeItem,
    CustomerWorkHistory,
    WorkPhoto, PropertyRoom, PropertyMeasurement, ActivityLog,
    ProjectScope,
    ContractorConnection,
)


class ActivityLogSerializer(serializers.ModelSerializer):
    action_display = serializers.CharField(source="get_action_display", read_only=True)

    class Meta:
        model = ActivityLog
        fields = ("id", "actor", "actor_name", "actor_role", "action", "action_display", "module", "description", "object_id", "status_code", "metadata", "is_flagged", "review_note", "reviewed_at", "reviewed_by", "created_at")
        read_only_fields = fields


# ---------------------------------------------------------
# MASTER DATA
# ---------------------------------------------------------

class AreaSerializer(serializers.ModelSerializer):

    class Meta:
        model = Area
        fields = "__all__"

        read_only_fields = (
            "created_by",
            "created_at",
            "updated_at",
        )


class MeasurementSurfaceTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = MeasurementSurfaceType
        fields = "__all__"
        read_only_fields = ("created_by", "created_at", "updated_at")


class ServiceTypeSerializer(serializers.ModelSerializer):

    class Meta:
        model = ServiceType
        fields = "__all__"

        read_only_fields = (
            "created_by",
            "created_at",
            "updated_at",
        )


class PaintTypeSerializer(serializers.ModelSerializer):
    service_category_name = serializers.CharField(source="service_category.name", read_only=True, default="")
    default_unit_name = serializers.CharField(source="default_unit.name", read_only=True, default="")

    def validate_default_price(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Price cannot be negative.")
        return value

    class Meta:
        model = PaintType
        fields = "__all__"

        read_only_fields = (
            "created_by",
            "created_at",
            "updated_at",
        )


class PaintBrandSerializer(serializers.ModelSerializer):

    class Meta:
        model = PaintBrand
        fields = "__all__"

        read_only_fields = (
            "created_by",
            "created_at",
            "updated_at",
        )


class PaintColorSerializer(serializers.ModelSerializer):

    class Meta:
        model = PaintColor
        fields = "__all__"

        read_only_fields = (
            "created_by",
            "created_at",
            "updated_at",
        )


class UnitSerializer(serializers.ModelSerializer):

    class Meta:
        model = Unit
        fields = "__all__"

        read_only_fields = (
            "created_by",
            "created_at",
            "updated_at",
        )


# ---------------------------------------------------------
# CUSTOMER
# ---------------------------------------------------------

SAVED_CONTACT_FIELDS = (
    "name", "mobile", "email", "gst_number", "whatsapp", "address", "city", "pincode",
    "status", "source", "client_type", "requirement", "notes", "next_follow_up", "alternate_mobile",
)


def saved_contact_representation(contact, connection=None):
    data = {field: contact.details.get(field, "") for field in SAVED_CONTACT_FIELDS}
    data.update({
        "id": contact.customer_id, "is_saved_contact": True,
        "connection_status": connection.status if connection else "NOT_CONNECTED",
        "connection_id": connection.id if connection else None,
        "created_at": contact.created_at, "updated_at": contact.updated_at,
        "status": contact.details.get("status") or "NEW",
        "source": contact.details.get("source") or "OTHER",
        "properties": [], "quotations": [], "follow_ups": [], "work_history": [],
    })
    return data


class ConnectionScopedCustomerMixin:
    scoped_customer_fields = {
        "status": "customer_status",
        "source": "customer_source",
        "client_type": "customer_client_type",
        "requirement": "requirement",
        "notes": "internal_notes",
        "next_follow_up": "next_follow_up",
    }

    def contractor_connection(self, customer):
        request = self.context.get("request")
        if not request or getattr(request.user, "role", None) != BharathUser.Roles.CONTRACTOR:
            return None
        return ContractorCustomerConnection.objects.filter(
            customer=customer,
            contractor=request.user,
            status=ContractorCustomerConnection.Status.CONNECTED,
        ).first()

    def to_representation(self, instance):
        from .models import SavedCustomerContact
        connection = self.contractor_connection(instance)
        request = self.context.get("request")
        if not connection and request and request.user.role == BharathUser.Roles.CONTRACTOR:
            contact = SavedCustomerContact.objects.filter(customer=instance, contractor=request.user).first()
            pending = ContractorCustomerConnection.objects.filter(
                customer=instance, contractor=request.user,
            ).first()
            if contact or pending:
                if contact:
                    representation = saved_contact_representation(contact, pending)
                else:
                    raw_customer_id = str(instance.bharath_id or "")
                    digits = "".join(character for character in str(instance.mobile or "") if character.isdigit())
                    masked_id = f"BP-C-******{raw_customer_id[-3:]}" if raw_customer_id else "BP-C-*********"
                    representation = {
                        "id": instance.id,
                        "name": masked_id,
                        "mobile": f"******{digits[-4:]}" if len(digits) >= 4 else "**********",
                        "bharath_id": masked_id,
                        "status": "PENDING",
                        "connection_status": "PENDING",
                        "is_saved_contact": True,
                        "properties": [], "quotations": [], "follow_ups": [], "work_history": [],
                    }
                if pending and pending.status in (ContractorCustomerConnection.Status.PENDING, ContractorCustomerConnection.Status.RECONNECT_PENDING):
                    representation["connection_status"] = pending.status
                    representation["status"] = "PENDING"
                    representation["is_pending_connection"] = True
                    raw_customer_id = str(instance.bharath_id or "")
                    representation.setdefault(
                        "bharath_id",
                        f"BP-C-******{raw_customer_id[-3:]}" if raw_customer_id else "BP-C-*********",
                    )
                    properties = instance.properties.filter(contractor=request.user, connection=pending, contractor_hidden_at__isnull=True).order_by("-updated_at")
                    quotations = instance.quotations.filter(contractor=request.user, connection=pending).order_by("-updated_at")
                    representation["properties"] = PropertySerializer(
                        properties, many=True, context=self.context,
                    ).data
                    representation["quotations"] = QuotationSerializer(
                        quotations, many=True, context=self.context,
                    ).data
                return representation
        representation = super().to_representation(instance)
        if not connection:
            return representation
        representation["connection_status"] = connection.status
        representation["is_saved_contact"] = False
        contact = instance.saved_contacts.filter(contractor=request.user).first()
        if contact:
            from .customer_contacts import contractor_customer_details
            details = contractor_customer_details(instance, request.user)
            for field, value in details.items():
                if field in representation:
                    representation[field] = value
            representation["created_at"] = contact.created_at
            representation["updated_at"] = contact.updated_at
        representation["bharath_id"] = instance.bharath_id
        representation["connection_origin"] = connection.origin
        if "contractor" in representation:
            representation["contractor"] = request.user.pk
        representation["activation_pending"] = not instance.portal_user_id or not instance.portal_user.has_usable_password()
        portal_user = instance.portal_user
        representation["account_status"] = (
            "DISABLED" if portal_user and not portal_user.is_active
            else "NOT_ACTIVATED" if representation["activation_pending"]
            else "ACTIVE"
        )
        # Only connected contractors receive these indicators. Recorded activity
        # is evidence of app use, not an online or WhatsApp-delivery assertion.
        representation["has_app_activity"] = bool(
            portal_user and portal_user.is_active and not representation["activation_pending"]
            and (portal_user.last_login or portal_user.last_activity_at)
        )
        for public_name, connection_name in self.scoped_customer_fields.items():
            if public_name in representation:
                representation[public_name] = getattr(connection, connection_name)

        request = self.context.get("request")
        if "follow_ups" in representation:
            representation["follow_ups"] = CustomerFollowUpSerializer(
                instance.follow_ups.filter(created_by=request.user), many=True, context=self.context,
            ).data
        if "properties" in representation:
            properties = instance.properties.filter(
                models.Q(connection=connection)
                | models.Q(connection__isnull=True, contractor=request.user)
            ).filter(contractor_hidden_at__isnull=True)
            representation["properties"] = PropertySerializer(properties, many=True, context=self.context).data
        if "quotations" in representation:
            quotations = instance.quotations.filter(
                models.Q(connection=connection)
                | models.Q(connection__isnull=True, contractor=request.user)
            )
            representation["quotations"] = QuotationSerializer(quotations, many=True, context=self.context).data
        if "work_history" in representation:
            history = instance.work_history.filter(property__contractor=request.user)
            representation["work_history"] = CustomerWorkHistorySerializer(history, many=True, context=self.context).data
        return representation

    @transaction.atomic
    def update(self, instance, validated_data):
        connection = self.contractor_connection(instance)
        if connection:
            from .customer_contacts import save_contact_details
            if "mobile" in validated_data:
                normalized = normalize_indian_mobile(validated_data["mobile"])
                if normalized != instance.normalized_mobile:
                    raise serializers.ValidationError({"mobile": "Add a separate customer to use a different mobile number."})
                validated_data["mobile"] = normalized
            save_contact_details(instance, connection.contractor, validated_data)
            syncable = ("name", "email", "whatsapp", "gst_number", "address", "city", "pincode")
            customer_updates = []
            for field in syncable:
                if field in validated_data and (instance.contractor_id == connection.contractor_id or not getattr(instance, field)):
                    setattr(instance, field, validated_data[field])
                    customer_updates.append(field)
            if customer_updates:
                instance.save(update_fields=tuple(customer_updates) + ("updated_at",))
                if "name" in customer_updates and instance.portal_user_id:
                    parts = str(instance.name or "").strip().split(maxsplit=1)
                    instance.portal_user.first_name = parts[0] if parts else ""
                    instance.portal_user.last_name = parts[1] if len(parts) > 1 else ""
                    instance.portal_user.save(update_fields=("first_name", "last_name"))
            scoped_values = {
                connection_name: validated_data[public_name]
                for public_name, connection_name in self.scoped_customer_fields.items()
                if public_name in validated_data
            }
            for field, value in scoped_values.items():
                setattr(connection, field, value)
            if scoped_values:
                connection.save(update_fields=tuple(scoped_values) + ("updated_at",))
            return instance
        return super().update(instance, validated_data)


class CustomerSerializer(ConnectionScopedCustomerMixin, serializers.ModelSerializer):

    mobile = serializers.CharField(max_length=32)

    class Meta:
        model = Customer
        fields = "__all__"

        read_only_fields = (
            "contractor",
            "bharath_id",
            "normalized_mobile",
            "portal_user",
            "created_at",
            "updated_at",
        )

    def validate_mobile(self, value):
        normalized = normalize_indian_mobile(value)
        if not normalized:
            raise serializers.ValidationError("Enter a valid mobile number. Include + and the country code for international numbers.")
        queryset = Customer.objects.exclude(status=Customer.Status.CANCELLED).filter(normalized_mobile=normalized)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if self.instance and queryset.exists():
            raise serializers.ValidationError("A Bharath Painters customer already exists for this mobile number.")
        return normalized


# ---------------------------------------------------------
# PROPERTY
# ---------------------------------------------------------

from .measurement_storage import measurement_editing_available, readable_surfaces


class PropertySerializer(serializers.ModelSerializer):
    measurement_editing_available = serializers.SerializerMethodField()
    has_measurements = serializers.SerializerMethodField()
    linear_unit_label = serializers.CharField(read_only=True)
    input_area_unit_label = serializers.CharField(read_only=True)

    class Meta:
        model = Property
        fields = "__all__"

        read_only_fields = (
            "contractor",
            "connection",
            "contractor_hidden_at",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        category_master = attrs.get("category_master")
        if category_master:
            attrs["category"] = category_master.name
        customer = attrs.get("customer", getattr(self.instance, "customer", None))
        request = self.context.get("request")
        if request and customer:
            connection = ContractorCustomerConnection.objects.filter(
                customer=customer,
                contractor=request.user,
                status=ContractorCustomerConnection.Status.CONNECTED,
            ).first()
            if not connection:
                raise serializers.ValidationError({"customer": "Customer approval is required before creating a property."})
        if (
            self.instance
            and "measurement_unit" in attrs
            and attrs["measurement_unit"] != self.instance.measurement_unit
            and self.instance.measurement_surfaces.exists()
        ):
            raise serializers.ValidationError({
                "measurement_unit": "The unit cannot be changed after Area Calculations are saved. Delete the Area Calculations first or create a new property."
            })

        return attrs

    def get_has_measurements(self, obj):
        return obj.measurement_surfaces.exists()

    def get_measurement_editing_available(self, obj):
        return measurement_editing_available(self.context.get("request"))


class PropertyMeasurementSerializer(serializers.ModelSerializer):
    edit_revision = serializers.SerializerMethodField()
    contractor_name = serializers.SerializerMethodField()
    contractor_id = serializers.CharField(source="contractor.bharath_id", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    total_sqft = serializers.SerializerMethodField()
    room_count = serializers.IntegerField(source="rooms.count", read_only=True)
    surface_count = serializers.IntegerField(source="surfaces.count", read_only=True)
    interior_sqft = serializers.SerializerMethodField()
    exterior_sqft = serializers.SerializerMethodField()
    can_combine = serializers.SerializerMethodField()

    class Meta:
        model = PropertyMeasurement
        fields = (
            "id", "property", "reference_no", "measured_on", "contractor",
            "contractor_name", "contractor_id", "status", "status_display", "submitted_at", "has_unpublished_changes",
            "total_sqft", "interior_sqft", "exterior_sqft", "can_combine", "room_count", "surface_count", "notes",
            "version", "edit_revision", "created_by", "connection", "created_at", "updated_at",
        )
        read_only_fields = (
            "property", "reference_no", "contractor", "contractor_name",
            "contractor_id", "total_sqft", "room_count", "surface_count", "submitted_at", "has_unpublished_changes",
            "version", "edit_revision", "created_by", "connection", "created_at", "updated_at",
        )

    def get_contractor_name(self, obj):
        if not obj.contractor:
            return "Not assigned"
        profile = getattr(obj.contractor, "contractor_profile", None)
        return getattr(profile, "company_name", "") or obj.contractor.get_full_name() or obj.contractor.mobile

    def area_total(self, obj, work_area):
        surfaces = readable_surfaces(obj.surfaces.all(), self.context.get("request"))
        total = sum((surface.net_area for surface in surfaces if surface.work_area == work_area), Decimal("0"))
        return format(total.quantize(Decimal("0.01")), ".2f")

    def get_edit_revision(self, obj):
        return None if "edit_revision" in obj.get_deferred_fields() else obj.edit_revision

    def get_total_sqft(self, obj):
        surfaces = readable_surfaces(obj.surfaces.all(), self.context.get("request"))
        return format(sum((surface.net_area for surface in surfaces), Decimal("0")).quantize(Decimal("0.01")), ".2f")

    def get_interior_sqft(self, obj):
        return self.area_total(obj, "INTERIOR")

    def get_exterior_sqft(self, obj):
        return self.area_total(obj, "EXTERIOR")

    def get_can_combine(self, obj):
        request = self.context.get("request")
        if not measurement_editing_available(request):
            return False
        return bool(request and request.user.pk == obj.contractor_id
                    and obj.status in {"DRAFT", "IN_PROGRESS"} and not obj.submitted_at
                    and not obj.quotations.exists() and not obj.project_scopes.exists())


class ServiceCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceCategory
        fields = "__all__"
        read_only_fields = ("created_by", "created_at", "updated_at")


class WorkDescriptionSerializer(serializers.ModelSerializer):
    service_name = serializers.SerializerMethodField()
    category = serializers.SerializerMethodField()

    class Meta:
        model = WorkDescription
        fields = "__all__"
        read_only_fields = ("created_by", "created_at", "updated_at")

    def get_service_name(self, obj):
        return obj.service_type.name if obj.service_type else ""

    def get_category(self, obj):
        return obj.service_category.name if obj.service_category else (obj.service_type.category if obj.service_type else "")

    def validate_customer(self, customer):
        request = self.context.get("request")
        if request:
            permitted = ContractorCustomerConnection.objects.filter(
                customer=customer,
                contractor=request.user,
                status=ContractorCustomerConnection.Status.CONNECTED,
            ).exists()
            if not permitted:
                raise serializers.ValidationError(
                    "Customer approval is required before creating a property."
                )
        return customer


# ---------------------------------------------------------
# QUOTATION ROOM
# ---------------------------------------------------------






class QuotationRoomSerializer(serializers.ModelSerializer):

    property_room = serializers.PrimaryKeyRelatedField(
        queryset=PropertyRoom.objects.all(),
        required=False,
        allow_null=True
    )
    room_type_name = serializers.SerializerMethodField()

    class Meta:

        model = QuotationRoom

        fields = (
            "id",
            "property_room",
            "quotation",

            "area",
            "name",
            "room_type_name",

            "length",
            "width",
            "height",

            "window_count",
            "window_width",
            "window_height",

            "door_count",
            "door_width",
            "door_height",

            "wall_area",
            "ceiling_area",
            "window_area",
            "door_area",
            "paintable_area",

            "created_at",
        )

        read_only_fields = (
            "id",
            "quotation",

            "wall_area",
            "ceiling_area",
            "window_area",
            "door_area",
            "paintable_area",

            "created_at",
        )

    def get_room_type_name(self, obj):
        if obj.room_type_name_snapshot:
            return obj.room_type_name_snapshot
        property_room = obj.property_room
        if property_room and property_room.room_type:
            return property_room.room_type.name
        if obj.quotation.property.measurement_type == "EXTERIOR":
            return "Exterior"
        return obj.name

    # =====================================================
    # VALIDATION
    # =====================================================

    def validate(self, attrs):

        property_room = attrs.get(
            "property_room"
        )

        # If using a saved PropertyRoom,
        # dimensions can be copied automatically.

        if property_room:

            return attrs

        # New room requires name

        if not attrs.get("name"):

            raise serializers.ValidationError({
                "name":
                "Name is required when a saved property room is not selected."
            })

        return attrs

    # =====================================================
    # PROPERTY ROOM SECURITY
    # =====================================================

    def validate_property_room(
        self,
        property_room
    ):

        request = self.context.get(
            "request"
        )

        if (
            request
            and request.user
            and property_room
        ):

            # Make sure the property belongs
            # to the current contractor.

            if (
                (property_room.property.contractor_id or property_room.property.customer.contractor_id)
                != request.user.id
            ):

                raise serializers.ValidationError(
                    "You cannot use another contractor's property room."
                )

        return property_room

    # =====================================================
    # CALCULATE AREAS
    # =====================================================

    def calculate_areas(
        self,
        data
    ):

        length = Decimal(
            data.get("length") or 0
        )

        width = Decimal(
            data.get("width") or 0
        )

        height = Decimal(
            data.get("height") or 0
        )

        window_count = int(
            data.get("window_count") or 0
        )

        window_width = Decimal(
            data.get("window_width") or 0
        )

        window_height = Decimal(
            data.get("window_height") or 0
        )

        door_count = int(
            data.get("door_count") or 0
        )

        door_width = Decimal(
            data.get("door_width") or 0
        )

        door_height = Decimal(
            data.get("door_height") or 0
        )

        # -------------------------------------------------
        # WALL AREA
        # -------------------------------------------------

        wall_area = (
            Decimal("2")
            * (
                length
                + width
            )
            * height
        )

        # -------------------------------------------------
        # CEILING AREA
        # -------------------------------------------------

        ceiling_area = (
            length * width
        )

        # -------------------------------------------------
        # WINDOW AREA
        # -------------------------------------------------

        window_area = (
            Decimal(window_count)
            * window_width
            * window_height
        )

        # -------------------------------------------------
        # DOOR AREA
        # -------------------------------------------------

        door_area = (
            Decimal(door_count)
            * door_width
            * door_height
        )

        # -------------------------------------------------
        # PAINTABLE WALL AREA
        # -------------------------------------------------

        paintable_area = (
            wall_area
            - window_area
            - door_area
        )

        if paintable_area < 0:

            paintable_area = Decimal("0")

        # -------------------------------------------------
        # ROUND VALUES
        # -------------------------------------------------

        data["wall_area"] = wall_area.quantize(
            Decimal("0.01")
        )

        data["ceiling_area"] = ceiling_area.quantize(
            Decimal("0.01")
        )

        data["window_area"] = window_area.quantize(
            Decimal("0.01")
        )

        data["door_area"] = door_area.quantize(
            Decimal("0.01")
        )

        data["paintable_area"] = paintable_area.quantize(
            Decimal("0.01")
        )

        return data

    # =====================================================
    # COPY PROPERTY ROOM DATA
    # =====================================================

    def apply_property_room(
        self,
        validated_data
    ):

        property_room = validated_data.get(
            "property_room"
        )

        if not property_room:

            return validated_data

        validated_data["name"] = (
            property_room.name
        )

        validated_data["length"] = (
            property_room.length
        )

        validated_data["width"] = (
            property_room.width
        )

        validated_data["height"] = (
            property_room.height
        )

        validated_data["window_count"] = (
            property_room.window_count
        )

        validated_data["window_width"] = (
            property_room.window_width
        )

        validated_data["window_height"] = (
            property_room.window_height
        )

        validated_data["door_count"] = (
            property_room.door_count
        )

        validated_data["door_width"] = (
            property_room.door_width
        )

        validated_data["door_height"] = (
            property_room.door_height
        )

        return validated_data

    # =====================================================
    # CREATE
    # =====================================================

    def create(
        self,
        validated_data
    ):

        validated_data = self.apply_property_room(
            validated_data
        )

        validated_data = self.calculate_areas(
            validated_data
        )

        return super().create(
            validated_data
        )

    # =====================================================
    # UPDATE / PATCH
    # =====================================================

    def update(
        self,
        instance,
        validated_data
    ):

        validated_data = self.apply_property_room(
            validated_data
        )

        # Merge existing values with PATCH values
        # so recalculation works correctly.

        calculation_data = {
            "length": instance.length,
            "width": instance.width,
            "height": instance.height,

            "window_count": instance.window_count,
            "window_width": instance.window_width,
            "window_height": instance.window_height,

            "door_count": instance.door_count,
            "door_width": instance.door_width,
            "door_height": instance.door_height,
        }

        calculation_data.update(
            validated_data
        )

        calculation_data = self.calculate_areas(
            calculation_data
        )

        validated_data["wall_area"] = (
            calculation_data["wall_area"]
        )

        validated_data["ceiling_area"] = (
            calculation_data["ceiling_area"]
        )

        validated_data["window_area"] = (
            calculation_data["window_area"]
        )

        validated_data["door_area"] = (
            calculation_data["door_area"]
        )

        validated_data["paintable_area"] = (
            calculation_data["paintable_area"]
        )

        return super().update(
            instance,
            validated_data
        )




# ---------------------------------------------------------
# QUOTATION ITEM
# ---------------------------------------------------------



class QuotationItemImageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = QuotationItemImage
        fields = ("id", "image_url", "caption", "sort_order", "created_at")
        read_only_fields = fields

    def get_image_url(self, obj):
        if not getattr(obj, "image", None):
            return ""
        raw_url = obj.image.url
        request = self.context.get("request")
        return request.build_absolute_uri(raw_url) if request is not None else raw_url


class QuotationItemSerializer(serializers.ModelSerializer):

    images = QuotationItemImageSerializer(many=True, read_only=True)
    staged_image_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        write_only=True,
        required=False,
        default=list,
    )
    discount_amount = serializers.SerializerMethodField()
    net_amount = serializers.SerializerMethodField()

    promote_to_master = serializers.BooleanField(write_only=True, required=False, default=False)
    save_service_category_to_master = serializers.BooleanField(write_only=True, required=False, default=False)
    save_product_type_to_master = serializers.BooleanField(write_only=True, required=False, default=False)
    save_brand_to_master = serializers.BooleanField(write_only=True, required=False, default=False)

    id = serializers.IntegerField(
        required=False
    )

    service_name = serializers.SerializerMethodField()

    paint_type_name = serializers.SerializerMethodField()
    paint_type_features = serializers.SerializerMethodField()

    service_category_name = serializers.SerializerMethodField()
    brand_name = serializers.SerializerMethodField()
    unit_name = serializers.SerializerMethodField()

    room_index = serializers.IntegerField(
        write_only=True,
        required=False,
        allow_null=True
    )

    calculation_method = serializers.ChoiceField(
        choices=QuotationItem.CalculationMethod.choices,
        required=False
    )

    quantity = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        allow_null=True
    )

    class Meta:
        model = QuotationItem

        fields = (
            "id",
            "room",
            "room_index",

            "service_type",
            "service_name",
            "service_category",
            "service_category_name",
            "line_type",
            "custom_service_category",
            "custom_service_type",
            "paint_type",
            "paint_type_name",
            "paint_type_features",
            "custom_product_type",
            "paint_brand",
            "brand_name",
            "custom_brand",
            "color",

            "description",
            "coats",
            "included_areas",
            "specification_details",

            "calculation_method",
            "is_additional_service",
            "custom_unit",

            "quantity",
            "unit",
            "unit_name",
            "promote_to_master",
            "save_service_category_to_master",
            "save_product_type_to_master",
            "save_brand_to_master",
            "rate",
            "amount",
            "area_tag",
            "is_optional",
            "customer_selected",
            "paid_by",
            "discount_type",
            "discount_value",
            "discount_amount",
            "net_amount",
            "images",
            "staged_image_ids",

            "created_at",
        )

        read_only_fields = (
            "amount",
            "created_at",
        )

    def get_service_category_name(self, obj):
        return obj.service_category_name_snapshot or obj.custom_service_category or (obj.service_category.name if obj.service_category else "")

    def get_discount_amount(self, obj):
        from .discounts import line_discount
        return str(line_discount(obj))

    def get_net_amount(self, obj):
        from .discounts import line_discount
        return str((obj.amount - line_discount(obj)).quantize(Decimal("0.01")))

    def get_service_name(self, obj):
        return obj.service_name_snapshot or obj.custom_service_type or (obj.service_type.name if obj.service_type else "")

    def get_paint_type_name(self, obj):
        return obj.product_type_name_snapshot or obj.custom_product_type or (obj.paint_type.name if obj.paint_type else "")

    def get_paint_type_features(self, obj):
        return obj.product_type_features_snapshot or (obj.paint_type.key_features if obj.paint_type else "")

    def get_brand_name(self, obj):
        return obj.brand_name_snapshot or obj.custom_brand or (obj.paint_brand.name if obj.paint_brand else "")

    def get_unit_name(self, obj):
        return obj.unit_name_snapshot or obj.custom_unit or (obj.unit.name if obj.unit else "")

    def validate(self, data):
        discount_value = data.get("discount_value", Decimal("0"))
        if discount_value < 0 or (data.get("discount_type", "FIXED") == "PERCENTAGE" and discount_value > 100):
            raise serializers.ValidationError({"discount_value": "Use a non-negative amount or a percentage between 0 and 100."})


        calculation_method = data.get(
            "calculation_method",
            QuotationItem.CalculationMethod.AREA
        )

        rate = data.get("rate")

        if rate is None:
            raise serializers.ValidationError({
                "rate": "Rate is required."
            })

        if rate < 0:
            raise serializers.ValidationError({
                "rate": "Rate cannot be negative."
            })

        coats = data.get("coats", 1)

        if coats < 1:
            raise serializers.ValidationError({
                "coats": "At least one coat is required."
            })

        included_areas = data.get("included_areas") or []
        if not isinstance(included_areas, list) or any(not isinstance(area, str) or not area.strip() for area in included_areas):
            raise serializers.ValidationError({"included_areas": "Included areas must be a list of non-empty area names."})
        data["included_areas"] = list(dict.fromkeys(area.strip() for area in included_areas))
        if included_areas and not data.get("is_additional_service", False):
            category = data.get("service_category")
            if not category and not str(data.get("custom_service_category", "")).strip():
                raise serializers.ValidationError({"service_category": "Select a Service / Product Category for measured work."})
            category_name = (getattr(category, "name", "") or data.get("custom_service_category", "")).lower()
            if "paint" in category_name and not data.get("paint_type") and not str(data.get("custom_product_type", "")).strip():
                raise serializers.ValidationError({"paint_type": "Select a paint material for measured painting work."})
            product = data.get("paint_type")
            if product and category and product.service_category_id and product.service_category_id != category.id:
                raise serializers.ValidationError({"paint_type": "Choose a material available for the selected service."})
            if not data.get("unit") and not str(data.get("custom_unit", "")).strip():
                raise serializers.ValidationError({"unit": "Select a unit for measured work."})

        # -------------------------------------------------
        # LUMPSUM
        # -------------------------------------------------

        if calculation_method == (
            QuotationItem.CalculationMethod.LUMPSUM
        ):
            return data

        # -------------------------------------------------
        # MANUAL
        # -------------------------------------------------

        if calculation_method == (
            QuotationItem.CalculationMethod.MANUAL
        ):

            quantity = data.get("quantity")

            if quantity is None:
                raise serializers.ValidationError({
                    "quantity":
                    "Quantity is required for manual calculation."
                })

            if Decimal(quantity) <= 0:
                raise serializers.ValidationError({
                    "quantity":
                    "Quantity must be greater than zero."
                })

        return data



# ---------------------------------------------------------
# QUOTATION
# ---------------------------------------------------------



from decimal import Decimal

from django.db import transaction
from rest_framework import serializers


def generate_quotation_number():

    today = date.today()

    prefix = f"BRQ-{today.strftime('%Y%m%d')}-"

    last_quotation = (
        Quotation.objects
        .filter(
            quotation_number__startswith=prefix
        )
        .order_by("-id")
        .first()
    )

    if last_quotation:

        try:
            last_number = int(
                last_quotation.quotation_number
                .split("-")[-1]
            )

        except (ValueError, IndexError):
            last_number = 0

    else:
        last_number = 0

    next_number = last_number + 1

    return f"{prefix}{next_number:04d}"




from datetime import date
from decimal import Decimal

from rest_framework import serializers

from .models import (
    Quotation,
    QuotationRoom,
    QuotationItem,
    PropertyRoom,
)


# =========================================================
# UNIQUE QUOTATION NUMBER
# =========================================================

def generate_quotation_number():

    today = date.today()

    prefix = f"BRQ-{today.strftime('%Y%m%d')}-"

    last_quotation = (
        Quotation.objects
        .filter(
            quotation_number__startswith=prefix
        )
        .order_by("-id")
        .first()
    )

    if last_quotation:

        try:
            last_number = int(
                last_quotation.quotation_number.split("-")[-1]
            )

        except (ValueError, IndexError):

            last_number = 0

    else:

        last_number = 0

    next_number = last_number + 1

    return f"{prefix}{next_number:04d}"


# =========================================================
# WORK CHANGES
# =========================================================

class WorkChangeItemSerializer(serializers.ModelSerializer):
    change_type_display = serializers.CharField(source="get_change_type_display", read_only=True)
    room_name = serializers.CharField(source="room.name", read_only=True)
    original_item_details = serializers.SerializerMethodField()

    class Meta:
        model = WorkChangeItem
        fields = "__all__"
        read_only_fields = (
            "work_change", "original_quantity", "old_rate", "old_amount",
            "new_amount", "price_difference", "original_service_snapshot",
            "original_material_snapshot", "original_brand_snapshot",
            "new_service_snapshot", "new_material_snapshot", "new_brand_snapshot",
            "unit_snapshot", "created_at", "updated_at",
        )

    def get_original_item_details(self, obj):
        item = obj.original_item
        if not item:
            return None
        return {
            "id": item.id,
            "room": item.room.name if item.room else "General",
            "service": item.service_name_snapshot,
            "material": item.product_type_name_snapshot,
            "brand": item.brand_name_snapshot,
            "description": item.description,
            "quantity": item.quantity,
            "unit": item.unit_name_snapshot or item.custom_unit,
            "rate": item.rate,
        }

    def validate(self, attrs):
        change = self.context.get("work_change") or getattr(self.instance, "work_change", None)
        quotation = self.context.get("quotation") or (change.quotation if change else None)
        change_type = attrs.get("change_type", getattr(self.instance, "change_type", None))
        original = attrs.get("original_item", getattr(self.instance, "original_item", None))
        quantity = attrs.get("changed_quantity", getattr(self.instance, "changed_quantity", Decimal("0")))
        completed = attrs.get("completed_quantity", getattr(self.instance, "completed_quantity", Decimal("0")))
        if quantity is None or quantity <= 0:
            raise serializers.ValidationError({"changed_quantity": "Enter a quantity greater than zero."})
        if completed is not None and completed < 0:
            raise serializers.ValidationError({"completed_quantity": "Completed quantity cannot be negative."})
        if change_type != WorkChangeItem.ChangeType.ADD_WORK:
            if not original:
                raise serializers.ValidationError({"original_item": "Select an accepted quotation line."})
            if quotation and original.quotation_id != quotation.id:
                raise serializers.ValidationError({"original_item": "This line does not belong to the accepted quotation."})
            if completed > original.quantity:
                raise serializers.ValidationError({"completed_quantity": "Completed quantity cannot exceed the original quantity."})
            committed = WorkChangeItem.objects.filter(
                original_item=original,
                work_change__status=WorkChange.Status.APPROVED,
                change_type__in=(WorkChangeItem.ChangeType.REMOVE_WORK, WorkChangeItem.ChangeType.CHANGE_SERVICE, WorkChangeItem.ChangeType.CHANGE_MATERIAL),
            )
            if self.instance:
                committed = committed.exclude(pk=self.instance.pk)
            committed_quantity = committed.aggregate(total=models.Sum("changed_quantity"))["total"] or Decimal("0")
            if change_type in {WorkChangeItem.ChangeType.REMOVE_WORK, WorkChangeItem.ChangeType.CHANGE_SERVICE, WorkChangeItem.ChangeType.CHANGE_MATERIAL} and quantity > original.quantity - completed - committed_quantity:
                raise serializers.ValidationError({"changed_quantity": "Changed quantity exceeds the unfinished quantity available."})
            if change_type == WorkChangeItem.ChangeType.CHANGE_QUANTITY and quantity < completed:
                raise serializers.ValidationError({"changed_quantity": "New quantity cannot be below the quantity already completed."})
        if change_type == WorkChangeItem.ChangeType.CHANGE_SERVICE and not attrs.get("new_service_type", getattr(self.instance, "new_service_type", None)):
            raise serializers.ValidationError({"new_service_type": "Select the new service."})
        if change_type == WorkChangeItem.ChangeType.CHANGE_MATERIAL and not attrs.get("new_product_type", getattr(self.instance, "new_product_type", None)):
            raise serializers.ValidationError({"new_product_type": "Select the new material."})
        return attrs


class WorkChangeSerializer(serializers.ModelSerializer):
    lines = WorkChangeItemSerializer(many=True)
    price_difference = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    quotation_number = serializers.CharField(source="quotation.quotation_number", read_only=True)
    customer_name = serializers.SerializerMethodField()
    property_name = serializers.SerializerMethodField()

    def get_customer_name(self, obj):
        from .document_identity import quotation_party_details
        return quotation_party_details(obj.quotation)[0]["name"]

    class Meta:
        model = WorkChange
        fields = "__all__"
        read_only_fields = (
            "contractor", "customer", "change_number", "status", "sent_at",
            "approved_at", "rejected_at", "cancelled_at", "customer_response_note",
            "created_at", "updated_at",
        )

    def get_property_name(self, obj):
        return obj.quotation.property.name or obj.quotation.property.property_type

    def validate_quotation(self, quotation):
        request = self.context.get("request")
        if request and quotation.contractor_id != request.user.id:
            raise serializers.ValidationError("Quotation not found.")
        if quotation.status != Quotation.Status.IN_PROGRESS:
            raise serializers.ValidationError("Work Changes can be created only after work has started.")
        return quotation

    @transaction.atomic
    def create(self, validated_data):
        lines = validated_data.pop("lines", [])
        quotation = validated_data["quotation"]
        request = self.context["request"]
        change = WorkChange.objects.create(
            **validated_data,
            contractor=request.user,
            customer=quotation.customer,
        )
        change.change_number = f"BWC-{change.requested_date:%Y%m%d}-{change.id:04d}"
        change.save(update_fields=("change_number", "updated_at"))
        if not lines:
            raise serializers.ValidationError({"lines": "Add at least one work-change line."})
        for line in lines:
            line_serializer = WorkChangeItemSerializer(
                context={"work_change": change, "quotation": quotation}
            )
            clean_line = line_serializer.validate(line)
            WorkChangeItem.objects.create(work_change=change, **clean_line)
        return change

    @transaction.atomic
    def update(self, instance, validated_data):
        if instance.status != WorkChange.Status.DRAFT:
            raise serializers.ValidationError({"status": "Only a draft Work Change can be edited."})
        lines = validated_data.pop("lines", None)
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save()
        if lines is not None:
            if not lines:
                raise serializers.ValidationError({"lines": "Add at least one work-change line."})
            instance.lines.all().delete()
            for line in lines:
                line_serializer = WorkChangeItemSerializer(
                    context={"work_change": instance, "quotation": instance.quotation}
                )
                clean_line = line_serializer.validate(line)
                WorkChangeItem.objects.create(work_change=instance, **clean_line)
        return instance


# QUOTATION SERIALIZER
# =========================================================

class QuotationSerializer(serializers.ModelSerializer):

    contractor_details = serializers.SerializerMethodField()
    customer_details = serializers.SerializerMethodField()
    property_details = serializers.SerializerMethodField()
    revision_history = serializers.SerializerMethodField()
    revision_changes = serializers.SerializerMethodField()
    revision_draft = serializers.SerializerMethodField()
    consolidated_product_details = serializers.SerializerMethodField()
    cost_split = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()
    can_create_version = serializers.SerializerMethodField()
    can_delete = serializers.SerializerMethodField()

    rooms = QuotationRoomSerializer(
        many=True,
        required=False
    )

    items = QuotationItemSerializer(
        many=True,
        required=False
    )

    class Meta:

        model = Quotation

        fields = (
            "id",
            "contractor",
            "contractor_details",
            "customer",
            "customer_details",
            "property_details",
            "revision_history",
            "connection",
            "lead",
            "property",
            "customer_contact",
            "measurement_record",

            "quotation_type",

            "quotation_number",
            "revision_of",
            "version_number",
            "revision_changes",
            "revision_draft",
            "quotation_date",
            "sent_at",
            "valid_until",

            "status",
            "customer_response_note",
            "customer_responded_at",

            "subtotal",
            "accepted_via_receipt_at",

            "discount",
            "discount_mode",
            "discount_type",
            "discount_value",

            "gst_percentage",
            "gst_mode",
            "gst_amount",

            "grand_total",
            "group_by_mode",
            "inspection_fee_credit",
            "linked_site_visit",
            "cost_split",

            "notes",
            "terms_conditions",
            "prepared_by",
            "inspected_by",
            "payment_terms",
            "product_details",
            "consolidated_product_details",
            "can_edit",
            "can_create_version",
            "can_delete",
            "show_product_key_features",
            "work_duration",
            "work_procedures",

            "rooms",
            "items",

            "created_at",
            "updated_at",
        )

        read_only_fields = (
            "id",
            "contractor",
            "contractor_details",
            "customer_details",
            "connection",
            "customer_contact",
            "quotation_number",
            "revision_of",
            "version_number",
            "revision_changes",
            "revision_draft",
            "status",
            "sent_at",
            "customer_response_note",
            "customer_responded_at",

            "subtotal",
            "accepted_via_receipt_at",
            "discount",
            "gst_amount",
            "grand_total",

            "created_at",
            "updated_at",
        )

    def get_consolidated_product_details(self, obj):
        from .product_details import consolidated_product_details
        return consolidated_product_details(obj)

    def get_cost_split(self, obj):
        from .pricing import cost_split_breakdown
        return cost_split_breakdown(obj.items.all(), obj)

    def validate_inspection_fee_credit(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Inspection fee credit cannot be negative.")
        return value

    def get_can_delete(self, obj):
        request = self.context.get("request")
        return bool(request and request.user.pk == obj.contractor_id and obj.status == Quotation.Status.DRAFT and obj.deleted_at is None)

    def get_can_create_version(self, obj):
        request = self.context.get("request")
        return bool(request and request.user.pk == obj.contractor_id and obj.deleted_at is None and ContractorCustomerConnection.objects.filter(customer_id=obj.customer_id, contractor_id=obj.contractor_id, status=ContractorCustomerConnection.Status.CONNECTED).exists())

    def get_can_edit(self, obj):
        return self.get_can_delete(obj) and ContractorCustomerConnection.objects.filter(
            customer_id=obj.customer_id, contractor_id=obj.contractor_id,
            status=ContractorCustomerConnection.Status.CONNECTED,
        ).exists()

    def validate(self, attrs):
        if self.instance and self.instance.status != Quotation.Status.DRAFT:
            raise serializers.ValidationError({
                "quotation": "This quotation version is preserved. Create or open a draft revision to make changes."
            })
        request = self.context.get("request")
        customer = attrs.get("customer", getattr(self.instance, "customer", None))
        property_obj = attrs.get("property", getattr(self.instance, "property", None))
        measurement_record = attrs.get(
            "measurement_record", getattr(self.instance, "measurement_record", None)
        )
        quotation_type = attrs.get("quotation_type", getattr(self.instance, "quotation_type", Quotation.QuotationType.MEASUREMENT))

        connection = None
        if request and customer:
            connection = ContractorCustomerConnection.objects.filter(
                customer=customer,
                contractor=request.user,
                status=ContractorCustomerConnection.Status.CONNECTED,
            ).first()
            if not connection:
                raise serializers.ValidationError({
                    "customer": "Connect with this customer before creating a quotation."
                })

        lead = attrs.get("lead", getattr(self.instance, "lead", None))
        if request and lead:
            if lead.contractor_id != request.user.id:
                raise serializers.ValidationError({"lead": "You cannot use another contractor's lead."})
            if customer and lead.customer_id != customer.id:
                raise serializers.ValidationError({"lead": "The lead must belong to the selected customer."})

        linked_site_visit = attrs.get("linked_site_visit", getattr(self.instance, "linked_site_visit", None))
        if request and linked_site_visit:
            if linked_site_visit.contractor_id != request.user.id:
                raise serializers.ValidationError({"linked_site_visit": "You cannot use another contractor's site visit."})
            if customer and linked_site_visit.customer_id != customer.id:
                raise serializers.ValidationError({"linked_site_visit": "The site visit must belong to the selected customer."})

        if request and property_obj:
            property_owner_id = property_obj.contractor_id or property_obj.customer.contractor_id
            property_connection_id = property_obj.connection_id or getattr(connection, "id", None)
            if property_owner_id != request.user.id or property_connection_id != getattr(connection, "id", None):
                raise serializers.ValidationError({
                    "property": "You cannot use another contractor's property."
                })
            if customer and property_obj.customer_id != customer.id:
                raise serializers.ValidationError({
                    "property": "The property must belong to the selected customer."
                })

        for room_data in attrs.get("rooms", []):
            room = room_data.get("property_room")
            if room and (not property_obj or room.property_id != property_obj.id):
                raise serializers.ValidationError({"rooms": "Select rooms from the quotation property."})
            if room and measurement_record and room.measurement_record_id != measurement_record.id:
                raise serializers.ValidationError({"rooms": "Select rooms from the selected Area Calculation."})

        if measurement_record:
            if not property_obj or measurement_record.property_id != property_obj.id:
                raise serializers.ValidationError({
                    "measurement_record": "Select an Area Calculation belonging to the selected property."
                })
            measurement_owner_id = measurement_record.contractor_id or measurement_record.property.contractor_id or measurement_record.property.customer.contractor_id
            measurement_connection_id = measurement_record.connection_id or measurement_record.property.connection_id or getattr(connection, "id", None)
            if request and (measurement_owner_id != request.user.id or measurement_connection_id != getattr(connection, "id", None)):
                raise serializers.ValidationError({
                    "measurement_record": "You cannot use another contractor's Area Calculation."
                })

        if quotation_type == Quotation.QuotationType.MANUAL_LUMPSUM and "items" in attrs:
            items = attrs.get("items") or []
            if not items:
                raise serializers.ValidationError({"items": "Add at least one quotation line."})
            allowed = {QuotationItem.CalculationMethod.LUMPSUM, QuotationItem.CalculationMethod.MANUAL}
            if any(item.get("calculation_method") not in allowed for item in items):
                raise serializers.ValidationError({"items": "Manual quotations support quantity or lump-sum lines only."})

        from .specification_validation import validate_grouped_specifications
        validate_grouped_specifications(attrs.get("items", []) or [], measurement_record)

        if self.instance:
            owned_item_ids = set(self.instance.items.values_list("id", flat=True))
            for item in attrs.get("items", []) or []:
                if item.get("id") and item["id"] not in owned_item_ids:
                    raise serializers.ValidationError({"items": "Each saved line must belong to this quotation."})
                room = item.get("room")
                if room and room.quotation_id != self.instance.pk:
                    raise serializers.ValidationError({"items": "Each saved room must belong to this quotation."})

        seen_measured_work = {}
        for item in attrs.get("items", []) or []:
            areas = set(item.get("included_areas") or [])
            if not areas:
                continue
            fingerprint = tuple(
                getattr(item.get(field), "pk", item.get(field))
                for field in (
                    "service_category", "custom_service_category", "service_type",
                    "paint_type", "custom_product_type", "paint_brand", "custom_brand",
                    "color", "description", "coats", "unit", "custom_unit", "rate",
                    "calculation_method", "is_additional_service",
                )
            )
            if areas.intersection(seen_measured_work.get(fingerprint, set())):
                raise serializers.ValidationError({"items": "The same work is listed more than once for an included area."})
            seen_measured_work.setdefault(fingerprint, set()).update(areas)

        return attrs

    def get_revision_changes(self, obj):
        from .revision_utils import quotation_revision_changes
        return quotation_revision_changes(obj)

    def get_revision_history(self, obj):
        from .revision_utils import quotation_revision_history
        request = self.context.get("request")
        if not request or request.user.pk != obj.contractor_id:
            return []
        return quotation_revision_history(obj, include_drafts=True)

    def get_property_details(self, obj):
        from .document_identity import quotation_party_details
        return quotation_party_details(obj)[1]

    def get_revision_draft(self, obj):
        draft = obj.revisions.filter(status=Quotation.Status.DRAFT).order_by("-version_number").first()
        if not draft:
            return None
        return {
            "id": draft.id,
            "quotation_number": draft.quotation_number,
            "version_number": draft.version_number,
        }

    def resolve_item_masters(self, item_data):
        from .heading_classifier import resolve_heading_for_item

        promote_description = item_data.pop("promote_to_master", False)
        save_category = item_data.pop("save_service_category_to_master", False)
        save_product = item_data.pop("save_product_type_to_master", False)
        save_brand = item_data.pop("save_brand_to_master", False)
        request = self.context.get("request")
        owner = request.user if request else None

        # Single-line service/product entry: settle omitted heading under its
        # linked master category or deterministic trade heading automatically.
        if not item_data.get("service_category") and not (item_data.get("custom_service_category") or "").strip():
            resolved_category, resolved_custom = resolve_heading_for_item(item_data, owner=owner)
            if resolved_category:
                item_data["service_category"] = resolved_category
            elif resolved_custom:
                item_data["custom_service_category"] = resolved_custom

        if not any((promote_description, save_category, save_product, save_brand)):
            return item_data

        def master(model, name, defaults=None, **extra):
            name = (name or "").strip()
            if not name:
                return None
            queryset = model.objects.filter(name__iexact=name).filter(
                models.Q(created_by=owner) | models.Q(created_by__isnull=True)
            )
            if extra:
                queryset = queryset.filter(**extra)
            create_kwargs = {**extra, **(defaults or {})}
            return queryset.first() or model.objects.create(name=name, created_by=owner, **create_kwargs)

        category = item_data.get("service_category")
        if not category and save_category:
            category = master(ServiceCategory, item_data.get("custom_service_category"))
            if category:
                item_data["service_category"] = category
        service = item_data.get("service_type")
        if save_product and not item_data.get("paint_type"):
            product_name = (item_data.get("custom_product_type") or item_data.get("description") or "").strip()
            if product_name:
                product_defaults = {}
                if item_data.get("unit"):
                    product_defaults["default_unit"] = item_data["unit"]
                if item_data.get("rate") is not None:
                    product_defaults["default_price"] = item_data["rate"]
                product_scope = {"service_category": category} if category else {}
                item_data["paint_type"] = master(PaintType, product_name, defaults=product_defaults, **product_scope)
        if save_brand and not item_data.get("paint_brand"):
            item_data["paint_brand"] = master(PaintBrand, item_data.get("custom_brand"))
        if promote_description and item_data.get("description"):
            master(WorkDescription, item_data["description"], service_type=service, service_category=category)
        return item_data

    def get_contractor_details(self, quotation):
        from .identity import quotation_contractor_identity
        return quotation_contractor_identity(quotation, self.context.get("request"))

    def get_customer_details(self, obj):
        from .document_identity import quotation_party_details
        return quotation_party_details(obj)[0]

    # =====================================================
    # ITEM CALCULATION
    # =====================================================

    def calculate_item_amount(
        self,
        item_data,
        room=None
    ):

        calculation_method = item_data.get(
            "calculation_method",
            QuotationItem.CalculationMethod.AREA
        )

        rate = Decimal(
            item_data.get("rate") or 0
        )

        if rate < 0:

            raise serializers.ValidationError({
                "rate": "Rate cannot be negative."
            })

        # -------------------------------------------------
        # LUMPSUM
        # -------------------------------------------------

        if calculation_method == (
            QuotationItem.CalculationMethod.LUMPSUM
        ):

            quantity = Decimal("1")

            amount = rate.quantize(
                Decimal("0.01")
            )

            return quantity, amount

        # -------------------------------------------------
        # MANUAL
        # -------------------------------------------------

        if calculation_method == (
            QuotationItem.CalculationMethod.MANUAL
        ):

            quantity = Decimal(
                item_data.get("quantity") or 0
            )

            if quantity <= 0:

                raise serializers.ValidationError({
                    "quantity":
                    "Quantity must be greater than zero."
                })

            amount = (
                quantity * rate
            ).quantize(
                Decimal("0.01")
            )

            return quantity, amount

        # -------------------------------------------------
        # AREA
        # -------------------------------------------------

        if room is None:

            raise serializers.ValidationError({
                "room":
                "Room is required for area-based calculation."
            })

        service_type = item_data.get(
            "service_type"
        )

        if not service_type:

            raise serializers.ValidationError({
                "service_type":
                "Service type is required for area calculation."
            })

        calculation_type = (
            service_type.calculation_type
        )

        measured = None
        if room.property_room_id:
            measured_surfaces = room.property_room.measurement_surfaces.prefetch_related("openings")
            if measured_surfaces.exists():
                walls = [surface for surface in measured_surfaces if surface.surface_type == "WALL"]
                ceilings = [surface for surface in measured_surfaces if surface.surface_type == "CEILING"]
                openings = [opening for surface in walls for opening in surface.openings.all()]
                measured = {
                    "WALL": max(
                        sum((surface.gross_area for surface in walls), Decimal("0"))
                        - sum((surface.deduction_area for surface in walls), Decimal("0"))
                        + sum((surface.addition_area for surface in walls), Decimal("0")),
                        Decimal("0"),
                    ),
                    "CEILING": sum((surface.net_area for surface in ceilings), Decimal("0")),
                    "DOOR": sum((opening.area for opening in openings if opening.opening_type == "DOOR"), Decimal("0")),
                    "WINDOW": sum((opening.area for opening in openings if opening.opening_type == "WINDOW"), Decimal("0")),
                    "WARDROBE": sum((opening.area for opening in openings if opening.opening_type == "WARDROBE"), Decimal("0")),
                }
                measured["WALL_CEILING"] = measured["WALL"] + measured["CEILING"]

        # -------------------------------------------------
        # WALL
        # -------------------------------------------------

        if calculation_type == "WALL":
            quantity = measured["WALL"] if measured is not None else room.paintable_area

        # -------------------------------------------------
        # CEILING
        # -------------------------------------------------

        elif calculation_type == "CEILING":

            quantity = measured["CEILING"] if measured is not None else room.ceiling_area

        # -------------------------------------------------
        # WALL + CEILING
        # -------------------------------------------------

        elif calculation_type == "WALL_CEILING":

            quantity = measured["WALL_CEILING"] if measured is not None else room.paintable_area + room.ceiling_area

        # -------------------------------------------------
        # DOOR
        # -------------------------------------------------

        elif calculation_type == "DOOR":

            quantity = measured["DOOR"] if measured is not None else room.door_area

        # -------------------------------------------------
        # WINDOW
        # -------------------------------------------------

        elif calculation_type == "WINDOW":

            quantity = measured["WINDOW"] if measured is not None else room.window_area

        elif calculation_type == "WARDROBE":

            quantity = measured["WARDROBE"] if measured is not None else Decimal("0")

        elif calculation_type == "WATERPROOFING":

            quantity = item_data.get("quantity")
            if quantity is None:
                raise serializers.ValidationError({"quantity": "Quantity is required for waterproofing."})

        # -------------------------------------------------
        # CUSTOM
        # -------------------------------------------------

        elif calculation_type == "CUSTOM":

            quantity = item_data.get(
                "quantity"
            )

            if quantity is None:

                raise serializers.ValidationError({
                    "quantity":
                    "Quantity is required for custom calculation."
                })

        else:

            raise serializers.ValidationError({
                "service_type":
                f"Unsupported calculation type: "
                f"{calculation_type}"
            })

        quantity = Decimal(
            quantity or 0
        )

        if quantity <= 0:

            raise serializers.ValidationError({
                "quantity":
                "Calculated quantity must be greater than zero."
            })

        amount = (
            quantity * rate
        ).quantize(
            Decimal("0.01")
        )

        return quantity, amount

    # =====================================================
    # CALCULATE TOTALS
    # =====================================================

    def calculate_totals(self, quotation):
        from .pricing import calculate_pricing
        totals = calculate_pricing(quotation.items.all(), quotation)
        for field, amount in totals.items():
            setattr(quotation, field, amount)
        quotation.save(update_fields=[*totals, "updated_at"])
        return quotation

    # =====================================================
    # CREATE
    # =====================================================

    def lock_measurement_source(self, validated_data, instance=None):
        from .specification_validation import validate_grouped_specifications
        measurement = validated_data.get("measurement_record", getattr(instance, "measurement_record", None))
        if measurement:
            # Validation precedes save(), so fetch and validate source content
            # again after taking the same parent lock used by content writers.
            measurement = PropertyMeasurement.objects.select_for_update().get(pk=measurement.pk)
            validated_data["measurement_record"] = measurement
        items = validated_data.get("items")
        if items is None:
            items = list(instance.items.values("service_type", "quantity", "specification_details", "is_additional_service")) if instance else []
        validate_grouped_specifications(items, measurement)
        return measurement

    def freeze_measurement_source(self, measurement):
        if measurement and measurement.status != PropertyMeasurement.Status.LOCKED:
            measurement.status = PropertyMeasurement.Status.LOCKED
            measurement.edit_revision += 1
            measurement.save(update_fields=("status", "edit_revision", "updated_at"))

    @transaction.atomic
    def create(
        self,
        validated_data
    ):

        measurement = self.lock_measurement_source(validated_data)

        rooms_data = validated_data.pop(
            "rooms",
            []
        )

        items_data = validated_data.pop(
            "items",
            []
        )

        # -------------------------------------------------
        # GENERATE UNIQUE QUOTATION NUMBER
        # -------------------------------------------------

        validated_data["quotation_number"] = (
            generate_quotation_number()
        )

        # -------------------------------------------------
        # CREATE QUOTATION
        # -------------------------------------------------

        quotation = Quotation.objects.create(
            **validated_data
        )

        created_rooms = []

        # -------------------------------------------------
        # CREATE ROOMS
        # -------------------------------------------------

        for room_data in rooms_data:

            room_data = room_data.copy()

            room_data.pop(
                "id",
                None
            )

            room = QuotationRoom.objects.create(
                quotation=quotation,
                **room_data
            )

            created_rooms.append(
                room
            )

        # -------------------------------------------------
        # CREATE ITEMS
        # -------------------------------------------------

        for item_data in items_data:

            item_data = item_data.copy()
            staged_image_ids = item_data.pop("staged_image_ids", None) or []
            item_data = self.resolve_item_masters(item_data)

            item_data.pop(
                "id",
                None
            )

            room_index = item_data.pop(
                "room_index",
                None
            )

            room = item_data.get(
                "room"
            )

            # Resolve room using room_index

            if room is None and room_index is not None:

                try:

                    room = created_rooms[
                        int(room_index)
                    ]

                except (
                    ValueError,
                    TypeError,
                    IndexError
                ):

                    raise serializers.ValidationError({
                        "room_index":
                        "Invalid room index."
                    })

                item_data["room"] = room

            # Calculate quantity and amount

            quantity, amount = (
                self.calculate_item_amount(
                    item_data,
                    room
                )
            )

            item_data["quantity"] = quantity

            item_data["amount"] = amount

            created_item = QuotationItem.objects.create(
                quotation=quotation,
                **item_data
            )
            self._attach_staged_images(created_item, staged_image_ids, quotation.contractor)

        # -------------------------------------------------
        # CALCULATE TOTALS
        # -------------------------------------------------

        self.calculate_totals(
            quotation
        )

        self.freeze_measurement_source(measurement)

        return quotation

    # =====================================================
    # UPDATE / PATCH
    # =====================================================

    @transaction.atomic
    def update(
        self,
        instance,
        validated_data
    ):

        measurement = self.lock_measurement_source(validated_data, instance)

        rooms_data = validated_data.pop(
            "rooms",
            None
        )

        items_data = validated_data.pop(
            "items",
            None
        )

        # -------------------------------------------------
        # UPDATE QUOTATION FIELDS
        # -------------------------------------------------

        for attr, value in validated_data.items():

            setattr(
                instance,
                attr,
                value
            )

        instance.save()

        # -------------------------------------------------
        # UPDATE ROOMS
        # -------------------------------------------------

        rooms = list(
            instance.rooms.all()
        )

        if rooms_data is not None:

            rooms = []

            for room_data in rooms_data:

                room_data = room_data.copy()

                room_id = room_data.pop(
                    "id",
                    None
                )

                if room_id:

                    room = (
                        instance.rooms
                        .filter(
                            id=room_id
                        )
                        .first()
                    )

                    if not room:

                        raise serializers.ValidationError({
                            "rooms":
                            f"Room {room_id} does not belong "
                            f"to this quotation."
                        })

                    for attr, value in (
                        room_data.items()
                    ):

                        setattr(
                            room,
                            attr,
                            value
                        )

                    room.save()

                else:

                    room = (
                        QuotationRoom.objects.create(
                            quotation=instance,
                            **room_data
                        )
                    )

                rooms.append(room)

        # -------------------------------------------------
        # UPDATE ITEMS
        # -------------------------------------------------

        if items_data is not None:

            retained_item_ids = set()

            for item_data in items_data:

                item_data = item_data.copy()
                staged_image_ids = item_data.pop("staged_image_ids", None) or []
                item_data = self.resolve_item_masters(item_data)

                item_id = item_data.pop(
                    "id",
                    None
                )

                room_index = item_data.pop(
                    "room_index",
                    None
                )

                item = None

                # -------------------------------------------------
                # FIND EXISTING ITEM
                # -------------------------------------------------

                if item_id:

                    retained_item_ids.add(item_id)

                    item = (
                        instance.items
                        .filter(
                            id=item_id
                        )
                        .first()
                    )

                    if not item:

                        raise serializers.ValidationError({
                            "items":
                            f"Item {item_id} does not belong "
                            f"to this quotation."
                        })

                # -------------------------------------------------
                # RESOLVE ROOM
                # -------------------------------------------------

                room = item_data.get(
                    "room"
                )

                if room is None and room_index is not None:

                    try:

                        room = rooms[
                            int(room_index)
                        ]

                    except (
                        ValueError,
                        TypeError,
                        IndexError
                    ):

                        raise serializers.ValidationError({
                            "room_index":
                            "Invalid room index."
                        })

                    item_data["room"] = room

                elif "room" not in item_data and item:

                    room = item.room

                    if room:

                        item_data["room"] = room

                # -------------------------------------------------
                # EXISTING ITEM DEFAULTS
                # -------------------------------------------------

                if item:

                    if "calculation_method" not in item_data:

                        item_data[
                            "calculation_method"
                        ] = item.calculation_method

                    if "rate" not in item_data:

                        item_data[
                            "rate"
                        ] = item.rate

                    if "quantity" not in item_data:

                        item_data[
                            "quantity"
                        ] = item.quantity

                    if "service_type" not in item_data:

                        item_data[
                            "service_type"
                        ] = item.service_type

                # -------------------------------------------------
                # CALCULATE ITEM
                # -------------------------------------------------

                quantity, amount = (
                    self.calculate_item_amount(
                        item_data,
                        room
                    )
                )

                item_data["quantity"] = quantity

                item_data["amount"] = amount

                # -------------------------------------------------
                # SAVE EXISTING ITEM
                # -------------------------------------------------

                if item:

                    for attr, value in (
                        item_data.items()
                    ):

                        setattr(
                            item,
                            attr,
                            value
                        )

                    item.save()
                    self._attach_staged_images(item, staged_image_ids, instance.contractor)

                # -------------------------------------------------
                # CREATE NEW ITEM
                # -------------------------------------------------

                else:

                    created_item = QuotationItem.objects.create(
                        quotation=instance,
                        **item_data
                    )
                    self._attach_staged_images(created_item, staged_image_ids, instance.contractor)

                    retained_item_ids.add(created_item.id)

            instance.items.exclude(
                id__in=retained_item_ids
            ).delete()

        if rooms_data is not None and self.context.get("replace_draft_rooms"):
            instance.rooms.exclude(id__in=[room.id for room in rooms]).delete()

        # -------------------------------------------------
        # RECALCULATE TOTALS
        # -------------------------------------------------

        self.calculate_totals(
            instance
        )

        self.freeze_measurement_source(measurement)

        return instance

    @staticmethod
    def _attach_staged_images(quotation_item, staged_ids, contractor):
        if not staged_ids:
            return
        unique_ids = []
        for raw_id in staged_ids:
            try:
                val = int(raw_id)
            except (TypeError, ValueError):
                continue
            if val > 0 and val not in unique_ids:
                unique_ids.append(val)
        if not unique_ids:
            return
        existing_count = quotation_item.images.count()
        remaining = max(0, MAX_LINE_ITEM_IMAGES - existing_count)
        if remaining <= 0:
            return
        staged_rows = list(
            QuotationItemImage.objects.filter(
                pk__in=unique_ids,
                contractor=contractor,
                quotation_item__isnull=True,
            ).order_by("id")[:remaining]
        )
        for offset, img in enumerate(staged_rows):
            img.quotation_item = quotation_item
            img.sort_order = existing_count + offset
            img.save(update_fields=["quotation_item", "sort_order"])



class CustomerFollowUpSerializer(
    serializers.ModelSerializer
):
    performed_by_name = serializers.SerializerMethodField()

    def get_performed_by_name(self, obj):
        actor = obj.performed_by or obj.created_by
        return actor.get_full_name() or actor.mobile

    def validate(self, attrs):
        request = self.context.get("request")
        opportunity = attrs.get("opportunity", getattr(self.instance, "opportunity", None))
        if request and opportunity:
            expected_customer = getattr(self.context.get("view"), "kwargs", {}).get("customer_id")
            delegated = False
            if self.context.get("lead_delegation") and request.user.role == "PAINTER":
                from .lead_access import accessible_leads
                delegated = accessible_leads(request.user).filter(pk=opportunity.pk).exists()
            if (opportunity.contractor_id != request.user.pk and not delegated) or (expected_customer and opportunity.customer_id != int(expected_customer)):
                raise serializers.ValidationError({"opportunity": "Select one of your leads for this customer."})
        return attrs

    def create(self, validated_data):
        request = self.context.get("request")
        if request:
            validated_data["performed_by"] = request.user
        return super().create(validated_data)

    class Meta:
        model = CustomerFollowUp

        fields = "__all__"

        read_only_fields = (
            "customer",
            "created_by",
            "performed_by",
            "completed_by",
            "follow_up_date",
            "created_at",
        )


class WorkPhotoSerializer(
    serializers.ModelSerializer
):

    class Meta:
        model = WorkPhoto

        fields = "__all__"

        read_only_fields = (
            "created_at",
        )


class CustomerWorkHistorySerializer(
    serializers.ModelSerializer
):

    photos = WorkPhotoSerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = CustomerWorkHistory

        fields = (
            "id",
            "customer",
            "connection",
            "property",
            "service_name",
            "work_date",
            "amount",
            "description",
            "photos",
            "created_at",
        )

        read_only_fields = (
            "customer",
            "connection",
            "created_at",
            "photos",
        )

class CustomerDetailSerializer(
    ConnectionScopedCustomerMixin, serializers.ModelSerializer
):

    follow_ups = CustomerFollowUpSerializer(
        many=True,
        read_only=True
    )

    properties = PropertySerializer(
        many=True,
        read_only=True
    )

    quotations = QuotationSerializer(
        many=True,
        read_only=True
    )

    work_history = CustomerWorkHistorySerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = Customer

        fields = (
            "id",
            "name",
            "mobile",
            "email",
            "gst_number",
            "whatsapp",
            "address",
            "city",
            "pincode",

            "status",
            "source",
            "requirement",
            "notes",
            "next_follow_up",

            "created_at",
            "updated_at",

            "follow_ups",
            "properties",
            "quotations",
            "work_history",
        )

        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "follow_ups",
            "properties",
            "quotations",
            "work_history",
        )


class CustomerTaskSerializer(serializers.ModelSerializer):
    customer_name = serializers.SerializerMethodField()
    customer_mobile = serializers.SerializerMethodField()
    customer_bharath_id = serializers.CharField(source="customer.bharath_id", read_only=True)
    performed_by_name = serializers.SerializerMethodField()

    def get_performed_by_name(self, obj):
        actor = obj.performed_by or obj.created_by
        return actor.get_full_name() or actor.mobile

    def get_customer_name(self, obj):
        row = self.context.get("customer_context", {}).get(obj.customer_id)
        if row is not None:
            return row["customer_name"]
        from .customer_contacts import contractor_customer_details
        return contractor_customer_details(obj.customer, obj.created_by)["name"]

    def get_customer_mobile(self, obj):
        row = self.context.get("customer_context", {}).get(obj.customer_id)
        if row is not None:
            return row["customer_mobile"]
        from .customer_contacts import contractor_customer_details
        return contractor_customer_details(obj.customer, obj.created_by)["mobile"]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        row = self.context.get("customer_context", {}).get(instance.customer_id)
        if row is not None:
            # A task's due date remains its own due date, rather than the
            # customer's earliest pending task from the candidate summary.
            data.update({key: value for key, value in row.items() if key != "next_follow_up"})
        opportunity = instance.opportunity
        data["opportunity_title"] = opportunity.title if (
            opportunity and opportunity.contractor_id == instance.created_by_id
            and opportunity.customer_id == instance.customer_id
        ) else ""
        return data

    class Meta:
        model = CustomerFollowUp
        fields = (
            "id", "customer", "customer_bharath_id", "customer_name", "customer_mobile",
            "follow_up_type", "comment", "follow_up_date", "next_follow_up",
            "is_completed", "completed_at",
            "performed_by", "performed_by_name", "completed_by",
            "opportunity", "outcome", "next_action",
        )
        read_only_fields = fields

    def get_contractor_details(self, quotation):
        contractor = quotation.contractor
        try:
            profile = contractor.contractor_profile
        except ContractorProfile.DoesNotExist:
            profile = None

        request = self.context.get("request")
        logo = None
        if profile and profile.company_logo:
            logo = profile.company_logo.url
            if request:
                logo = request.build_absolute_uri(logo)

        return {
            "id": contractor.id,
            "bharath_id": contractor.bharath_id,
            "company_name": profile.company_name if profile else contractor.get_full_name(),
            "owner_name": profile.owner_name if profile else contractor.get_full_name(),
            "mobile": contractor.mobile,
            "email": contractor.email,
            "company_logo": logo,
            "company_logo_shape": profile.company_logo_shape if profile else "RECTANGLE",
            "office_address": profile.office_address if profile else "",
            "service_areas": profile.service_areas if profile else "",
            "gst_number": profile.gst_number if profile else "",
            "is_verified": contractor.is_verified,
            "verification_status": contractor.verification_status,
        }

    def validate(self, attrs):
        request = self.context.get("request")
        customer = attrs.get("customer", getattr(self.instance, "customer", None))
        property_obj = attrs.get("property", getattr(self.instance, "property", None))

        if request and customer and customer.contractor_id != request.user.id:
            raise serializers.ValidationError({
                "customer": "You cannot use another contractor's customer."
            })

        if request and property_obj:
            if property_obj.customer.contractor_id != request.user.id:
                raise serializers.ValidationError({
                    "property": "You cannot use another contractor's property."
                })
            if customer and property_obj.customer_id != customer.id:
                raise serializers.ValidationError({
                    "property": "The property must belong to the selected customer."
                })

        return attrs





class WorkPhotoSerializer(serializers.ModelSerializer):

    class Meta:
        model = WorkPhoto
        fields = "__all__"

        read_only_fields = (
            "created_at",
        )


class CustomerWorkHistorySerializer(
    serializers.ModelSerializer
):

    photos = WorkPhotoSerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = CustomerWorkHistory

        fields = (
            "id",
            "customer",
            "connection",
            "property",
            "service_name",
            "work_date",
            "amount",
            "description",
            "photos",
            "created_at",
        )

        read_only_fields = (
            "customer",
            "connection",
            "created_at",
            "photos",
        )


class WorkPhotoSerializer(serializers.ModelSerializer):

    class Meta:
        model = WorkPhoto

        fields = "__all__"

        read_only_fields = (
            "work_history",
            "created_at",
        )


class WorkPhotoListCreateView(
    generics.ListCreateAPIView
):

    permission_classes = [IsAuthenticated]

    serializer_class = WorkPhotoSerializer

    def get_queryset(self):

        work_history_id = self.kwargs.get(
            "work_history_id"
        )

        return WorkPhoto.objects.filter(
            work_history_id=work_history_id,
            work_history__customer__contractor=self.request.user
        ).order_by("-created_at")

    def perform_create(self, serializer):

        work_history_id = self.kwargs.get(
            "work_history_id"
        )

        work_history = CustomerWorkHistory.objects.filter(
            id=work_history_id,
            customer__contractor=self.request.user
        ).first()

        if not work_history:
            raise ValidationError({
                "work_history":
                    "Previous work record not found."
            })

        serializer.save(
            work_history=work_history
        )



class PropertyRoomSerializer(serializers.ModelSerializer):

    idempotency_key = serializers.CharField(required=False, write_only=True, allow_blank=True, max_length=100)
    measurement_revision = serializers.SerializerMethodField()

    measurement_totals = serializers.SerializerMethodField()
    room_type_name = serializers.CharField(source="room_type.name", read_only=True)

    class Meta:
        model = PropertyRoom

        exclude = ("idempotency_revision", "idempotency_fingerprint")

        read_only_fields = (
            "property",
            "measurement_record",
            "wall_area",
            "ceiling_area",
            "window_area",
            "door_area",
            "paintable_area",
            "created_at",
            "updated_at",
        )

    def get_measurement_totals(self, room):
        surfaces = list(readable_surfaces(room.measurement_surfaces.all(), self.context.get("request")))
        walls = [surface for surface in surfaces if surface.surface_type == "WALL"]
        ceilings = [surface for surface in surfaces if surface.surface_type == "CEILING"]
        openings = [opening for surface in surfaces for opening in surface.openings.all()]
        value = lambda amount: str(amount.quantize(Decimal("0.01")))
        wall_gross = sum((surface.gross_area for surface in walls), Decimal("0"))
        wall_deductions = sum((surface.deduction_area for surface in walls), Decimal("0"))
        deductions = wall_deductions + sum((surface.deduction_area for surface in ceilings), Decimal("0"))
        wall_additions = sum((surface.addition_area for surface in walls), Decimal("0"))
        additions = wall_additions + sum((surface.addition_area for surface in ceilings), Decimal("0"))
        wall_net = max(wall_gross - wall_deductions + wall_additions, Decimal("0"))
        ceiling = sum((surface.net_area for surface in ceilings), Decimal("0"))
        return {
            "has_measurements": bool(surfaces),
            "wall_gross": value(wall_gross),
            "deductions": value(deductions),
            "additions": value(additions),
            "wall_net": value(wall_net),
            "ceiling": value(ceiling),
            "door": value(sum((item.area for item in openings if item.opening_type == "DOOR"), Decimal("0"))),
            "window": value(sum((item.area for item in openings if item.opening_type == "WINDOW"), Decimal("0"))),
            "wardrobe": value(sum((item.area for item in openings if item.opening_type == "WARDROBE"), Decimal("0"))),
        }

    def get_measurement_revision(self, obj):
        if not measurement_editing_available(self.context.get("request")):
            return None
        return measurement_content_revision(obj.measurement_record, self.context)

    def validate_idempotency_key(self, value):
        if self.instance is not None and value != self.instance.idempotency_key:
            raise serializers.ValidationError("The original creation request key cannot be changed.")
        return value

    def validate_room_type(self, room_type):
        request = self.context.get("request")
        owner = room_type.created_by if room_type else None
        is_shared_master = owner is None or getattr(owner, "role", None) == "ADMIN"
        if room_type and request and room_type.created_by_id != request.user.id and not is_shared_master:
            raise serializers.ValidationError("Select one of your available room types.")
        return room_type


from .models import MeasurementOpening, MeasurementSurface


def measurement_content_revision(record, context):
    if record is None:
        return None
    locked = getattr(context.get("request"), "_locked_measurement_record", None)
    return locked.edit_revision if locked and locked.pk == record.pk else record.edit_revision


class MeasurementOpeningSerializer(serializers.ModelSerializer):
    measurement_revision = serializers.SerializerMethodField()
    area = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    effective_deduction = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    separate_total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = MeasurementOpening
        fields = "__all__"
        read_only_fields = ("surface",)

    def get_measurement_revision(self, obj):
        if not measurement_editing_available(self.context.get("request")):
            return None
        return measurement_content_revision(obj.surface.measurement_record, self.context)

    def validate(self, attrs):
        surface = self.context.get("surface") or getattr(self.instance, "surface", None)
        linked = attrs.get("linked_surface", getattr(self.instance, "linked_surface", None))
        if linked and surface and (
            linked.property_id != surface.property_id
            or linked.measurement_record_id != surface.measurement_record_id
            or linked.work_area != MeasurementSurface.WorkArea.EXTERIOR
        ):
            raise serializers.ValidationError({"linked_surface": "Select an exterior component from this measurement and property."})
        target_type = attrs.get(
            "deduct_from_surface_type",
            getattr(self.instance, "deduct_from_surface_type", ""),
        )
        target_group = attrs.get(
            "deduct_from_group_name",
            getattr(self.instance, "deduct_from_group_name", ""),
        )
        if surface and target_type and target_type != surface.surface_type:
            raise serializers.ValidationError({
                "deduct_from_surface_type": "The deduction target must match the selected surface group."
            })
        if surface and surface.surface_type == "OTHER" and target_group and target_group != surface.area_group_name:
            raise serializers.ValidationError({
                "deduct_from_group_name": "The deduction target must match the selected custom surface group."
            })
        return attrs


class MeasurementSurfaceSerializer(serializers.ModelSerializer):
    measurement_revision = serializers.SerializerMethodField()
    idempotency_key = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True, write_only=True)
    openings = MeasurementOpeningSerializer(many=True, read_only=True)
    is_adjustment_anchor = serializers.SerializerMethodField()
    gross_area = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    deduction_area = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    addition_area = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    net_area = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    total = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = MeasurementSurface
        exclude = ("idempotency_revision", "idempotency_fingerprint")
        read_only_fields = ("property", "measurement_record", "created_at", "updated_at")

    def get_is_adjustment_anchor(self, obj):
        return obj.name == "__ROOM_ADJUSTMENTS__"

    def validate_idempotency_key(self, value):
        if self.instance is not None and value != self.instance.idempotency_key:
            raise serializers.ValidationError("The original creation request key cannot be changed.")
        return value

    def get_measurement_revision(self, obj):
        if not measurement_editing_available(self.context.get("request")):
            return None
        return measurement_content_revision(obj.measurement_record, self.context)

    def validate(self, attrs):
        property_obj = self.context["property_obj"]
        room = attrs.get("room", getattr(self.instance, "room", None))
        work_area = attrs.get("work_area", getattr(self.instance, "work_area", None))
        if room and room.property_id != property_obj.id:
            raise serializers.ValidationError({"room": "Room must belong to this property."})
        request = self.context.get("request")
        record = getattr(request, "_locked_measurement_record", None) or getattr(self.instance, "measurement_record", None)
        if room and record and room.measurement_record_id != record.pk:
            raise serializers.ValidationError({"room": "Room must belong to this measurement."})
        if work_area == MeasurementSurface.WorkArea.INTERIOR and not room:
            raise serializers.ValidationError({"room": "Interior surfaces require a room."})
        return attrs


    

class ProjectScopeSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True, default="")
    work_description_name = serializers.CharField(source="work_description.name", read_only=True, default="")
    unit_name = serializers.CharField(source="unit.name", read_only=True, default="")
    source_key = serializers.CharField(read_only=True)
    shared_work_orders = serializers.SerializerMethodField()

    class Meta:
        model = ProjectScope
        fields = [
            "id",
            "quotation",
            "reference",
            "title",
            "category",
            "category_name",
            "work_description",
            "work_description_name",
            "unit",
            "unit_name",
            "measurement_record",
            "measurement_version",
            "source_quotation_item",
            "source_work_change_item",
            "source_key",
            "quantity",
            "unit_rate",
            "amount",
            "status",
            "handling",
            "category_name_snapshot",
            "work_description_snapshot",
            "unit_name_snapshot",
            "target_start_date",
            "target_end_date",
            "notes",
            "sort_order",
            "shared_work_orders",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "reference", "amount", "completed_quantity", "source_quotation_item", "source_work_change_item", "source_key", "created_at", "updated_at"]

    def validate_quotation(self, value):
        # The quotation is chosen once on create; a scope must never migrate to
        # another project because its work order links would silently follow.
        if self.instance is not None and value != self.instance.quotation:
            raise serializers.ValidationError("A scope cannot be moved to another project.")
        return value

    def get_shared_work_orders(self, obj):
        # Only the contractor who owns the project and the contractor who
        # received the work may learn that a scope was shared, never anyone else.
        viewer = self.context.get("viewer")
        if not viewer:
            return []
        return list(
            obj.shared_on_work_orders.filter(
                Q(work_order__main_contractor=viewer) | Q(work_order__receiving_contractor=viewer)
            ).values_list("work_order_id", flat=True)
        )

    def validate(self, attrs):
        if self.instance is None and not attrs.get("title"):
            raise serializers.ValidationError({"title": "Give this scope a name."})
        work_description = attrs.get("work_description") or getattr(self.instance, "work_description", None)
        category = attrs.get("category") or getattr(self.instance, "category", None)
        unit = attrs.get("unit") or getattr(self.instance, "unit", None)
        if work_description and category and work_description.service_category_id != category.id:
            raise serializers.ValidationError(
                {"work_description": "The sub-service does not belong to that service category."}
            )
        if not category and not work_description:
            raise serializers.ValidationError({"category": "Pick a service for this scope."})
        if unit and category and category.units.exists() and unit not in category.units.all():
            raise serializers.ValidationError({"unit": "That unit is not offered by this service."})
        return attrs

    def create(self, validated_data):
        scope = ProjectScope(**validated_data)
        scope.calculate_amount()
        scope.save()
        return scope

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.calculate_amount()
        instance.save()
        return instance


class ContractorConnectionSerializer(serializers.ModelSerializer):
    requester_details = serializers.SerializerMethodField()
    requester_name = serializers.SerializerMethodField()
    requester_role = serializers.CharField(source="requester.get_role_display", read_only=True)
    requester_company = serializers.SerializerMethodField()
    requester_services = serializers.SerializerMethodField()
    recipient_name = serializers.SerializerMethodField()
    recipient_company = serializers.SerializerMethodField()
    other_party = serializers.SerializerMethodField()
    viewer_authority = serializers.SerializerMethodField()
    can_send_work_order = serializers.SerializerMethodField()

    class Meta:
        model = ContractorConnection
        fields = [
            "id",
            "requester",
            "requester_name",
            "requester_role",
            "requester_company",
            "requester_services",
            "requester_details",
            "recipient",
            "recipient_name",
            "recipient_company",
            "status",
            "status_before_block",
            "discover_method",
            "message",
            "rejection_reason",
            "requested_at",
            "accepted_at",
            "rejected_at",
            "blocked_at",
            "disconnected_at",
            "last_request_at",
            "request_count",
            "is_favourite",
            "is_blocked",
            "completed_work_orders",
            "average_rating",
            "other_party",
            "viewer_authority",
            "can_send_work_order",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "requester",
            "status",
            "status_before_block",
            "requested_at",
            "accepted_at",
            "rejected_at",
            "blocked_at",
            "disconnected_at",
            "last_request_at",
            "request_count",
            "rejection_reason",
            "completed_work_orders",
            "average_rating",
            "created_at",
            "updated_at",
        ]

    def _provider(self, user):
        profile = getattr(user, "provider_profile", None)
        return profile

    def get_requester_name(self, obj):
        return obj.requester.get_full_name() or obj.requester.username

    def get_requester_details(self, obj):
        user = obj.requester
        profile = getattr(user, "contractor_profile", None)
        provider = self._provider(user)
        return {
            "company_name": getattr(profile, "company_name", ""),
            "owner_name": getattr(profile, "owner_name", "") or user.get_full_name(),
            "mobile": user.mobile,
            "bharath_id": user.bharath_id,
            "service_areas": getattr(profile, "service_areas", "") or getattr(provider, "service_areas", ""),
            "work_skills": getattr(profile, "work_skills", ""),
        }

    def get_requester_company(self, obj):
        company = getattr(getattr(obj.requester, "contractor_profile", None), "company_name", "")
        if company:
            return company
        profile = self._provider(obj.requester)
        if profile and profile.core_service:
            return profile.core_service.name
        return getattr(getattr(obj.requester, "contractor_profile", None), "company_name", "")

    def get_requester_services(self, obj):
        profile = self._provider(obj.requester)
        if not profile:
            return []
        return list(
            ServiceCategory.objects.filter(
                id__in=profile.offered_service_ids()
            ).values_list("name", flat=True)
        )

    def get_recipient_name(self, obj):
        return obj.recipient.get_full_name() or obj.recipient.username

    def get_recipient_company(self, obj):
        profile = self._provider(obj.recipient)
        if profile and profile.core_service:
            return profile.core_service.name
        return getattr(getattr(obj.recipient, "contractor_profile", None), "company_name", "")

    def get_other_party(self, obj):
        viewer = self.context.get("viewer")
        if not viewer:
            return None
        return obj.recipient_id if obj.requester_id == viewer.id else obj.requester_id

    def get_viewer_authority(self, obj):
        viewer = self.context.get("viewer")
        if not viewer:
            return None
        if obj.requester_id == viewer.id:
            return "REQUESTER"
        if obj.recipient_id == viewer.id:
            return "RECIPIENT"
        return None

    def get_can_send_work_order(self, obj):
        viewer = self.context.get("viewer")
        return bool(
            viewer
            and obj.status == ContractorConnection.Status.CONNECTED
            and obj.requester_id == viewer.id
        )
