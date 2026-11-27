from datetime import date, timedelta
from decimal import Decimal
from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import BharathUser, ContractorProfile, PainterProfile
from jobs.models import (
    ApplicatorAttendance,
    ContractorApplicatorTeam,
    NetworkFollowConnection,
    NetworkPost,
    WorkSchedule,
    WorkSchedulePainter,
)
from quotations.models import (
    ContractorCustomerConnection,
    Customer,
    MeasurementSurface,
    Property,
    PropertyMeasurement,
    PropertyRoom,
    Quotation,
    SiteVisit,
)


class ConceptPlanFlowTests(APITestCase):
    def setUp(self):
        self.contractor = BharathUser.objects.create_user(
            mobile="9100000001",
            first_name="Rajesh",
            role=BharathUser.Roles.CONTRACTOR,
            is_verified=True,
            verification_status=BharathUser.VerificationStatus.VERIFIED,
        )
        ContractorProfile.objects.create(user=self.contractor, company_name="Rajesh Painters")

        self.contractor_b = BharathUser.objects.create_user(
            mobile="9100000002",
            first_name="Suresh",
            role=BharathUser.Roles.CONTRACTOR,
            is_verified=True,
            verification_status=BharathUser.VerificationStatus.VERIFIED,
        )
        ContractorProfile.objects.create(user=self.contractor_b, company_name="Suresh Decor")

        self.painter = BharathUser.objects.create_user(
            mobile="9100000003",
            first_name="Kiran",
            role=BharathUser.Roles.PAINTER,
            is_verified=True,
            verification_status=BharathUser.VerificationStatus.VERIFIED,
        )
        PainterProfile.objects.create(user=self.painter, skills="Interior, Texture")

        self.customer_user = BharathUser.objects.create_user(
            mobile="9100000004",
            first_name="Anita",
            role=BharathUser.Roles.CUSTOMER,
            is_verified=True,
            verification_status=BharathUser.VerificationStatus.VERIFIED,
        )
        self.customer_user.set_password("StrongPass123!")
        self.customer_user.save(update_fields=("password",))
        self.customer = Customer.objects.create(
            contractor=self.contractor,
            portal_user=self.customer_user,
            name="Anita",
            mobile="9100000004",
            bharath_id="BP-CUST-1001",
        )
        ContractorCustomerConnection.objects.create(
            contractor=self.contractor,
            customer=self.customer,
            requested_by=self.contractor,
            status=ContractorCustomerConnection.Status.CONNECTED,
        )
        self.prop = Property.objects.create(
            customer=self.customer,
            contractor=self.contractor,
            name="Anita Villa",
            property_type="VILLA",
            city="Bengaluru",
        )

    def test_activated_customer_gets_pending_request_instead_of_silent_connect(self):
        self.client.force_authenticate(self.contractor_b)
        res = self.client.post(
            reverse("customer-list-create"),
            {"name": "Anita B", "mobile": "9100000004"},
            format="json",
        )
        self.assertIn(res.status_code, (200, 201), res.data)
        self.assertEqual(res.data["connection_status"], ContractorCustomerConnection.Status.PENDING)

    def test_direct_site_visit_visible_to_customer_and_measurement_snapshot_preserved(self):
        self.client.force_authenticate(self.contractor)
        visit_res = self.client.post(
            reverse("site-visit-list"),
            {
                "customer": self.customer.id,
                "property": self.prop.id,
                "scheduled_date": str(date.today() + timedelta(days=1)),
                "notes": "Inspect living room",
            },
            format="json",
        )
        self.assertEqual(visit_res.status_code, 201, visit_res.data)
        self.assertEqual(SiteVisit.objects.filter(property=self.prop).count(), 1)

        record = PropertyMeasurement.objects.create(
            property=self.prop,
            contractor=self.contractor,
            status=PropertyMeasurement.Status.DRAFT,
        )
        room = PropertyRoom.objects.create(property=self.prop, measurement_record=record, name="Living Room")
        MeasurementSurface.objects.create(
            property=self.prop,
            measurement_record=record,
            room=room,
            name="North Wall",
            surface_type="WALL",
            length=Decimal("10"),
            breadth=Decimal("10"),
        )
        sub_res = self.client.post(f"/api/quotations/measurement-records/{record.id}/submit/")
        self.assertEqual(sub_res.status_code, 200, sub_res.data)

        # Edit after publish: customer still sees published snapshot
        room.name = "Living Room Edited"
        room.save()
        record.refresh_from_db()
        self.assertIsNotNone(record.submitted_at)
        self.assertTrue(record.has_unpublished_changes)

        self.client.force_authenticate(self.customer_user)
        cust_visits = self.client.get(reverse("customer-portal-site-visits"))
        self.assertEqual(cust_visits.status_code, 200)
        self.assertEqual(len(cust_visits.data), 1)

        prop_detail = self.client.get(f"/api/quotations/customer-portal/properties/{self.prop.id}/")
        self.assertEqual(prop_detail.status_code, 200)
        self.assertEqual(prop_detail.data["rooms"][0]["name"], "Living Room")

    def test_phase2_attendance_queue_schedule_sync_and_customer_signoff(self):
        membership = ContractorApplicatorTeam.objects.create(
            contractor=self.contractor,
            painter=self.painter,
            employment_type=ContractorApplicatorTeam.EmploymentType.IN_HOUSE,
            salary_basis="DAILY",
            salary_amount=Decimal("800"),
            is_active=True,
        )
        quotation = Quotation.objects.create(
            contractor=self.contractor,
            customer=self.customer,
            property=self.prop,
            quotation_number="QT-TEST-101",
            status=Quotation.Status.ACCEPTED,
            grand_total=Decimal("15000"),
        )
        schedule = WorkSchedule.objects.create(
            quotation=quotation,
            proposed_start_date=date.today(),
            proposed_end_date=date.today() + timedelta(days=3),
            proposed_by=self.contractor,
            customer_accepted=True,
            contractor_accepted=True,
            status=WorkSchedule.Status.CONFIRMED,
        )
        assignment = WorkSchedulePainter.objects.create(
            schedule=schedule,
            painter=self.painter,
            status=WorkSchedulePainter.Status.ACCEPTED,
        )

        # Start schedule -> painter assignment becomes IN_PROGRESS
        self.client.force_authenticate(self.contractor)
        start_res = self.client.post(f"/api/jobs/work-schedules/{schedule.id}/progress/", {"action": "START"}, format="json")
        self.assertEqual(start_res.status_code, 200, start_res.data)
        assignment.refresh_from_db()
        self.assertEqual(assignment.status, WorkSchedulePainter.Status.IN_PROGRESS)

        # Painter submits attendance -> appears in global pending queue
        self.client.force_authenticate(self.painter)
        att_res = self.client.post(
            f"/api/jobs/in-house-applicators/{membership.id}/attendance/",
            {"date": str(date.today()), "status": "PRESENT", "schedule": schedule.id, "assignment": assignment.id},
            format="json",
        )
        self.assertEqual(att_res.status_code, 201, att_res.data)

        self.client.force_authenticate(self.contractor)
        queue_res = self.client.get(reverse("in-house-pending-attendance"))
        self.assertEqual(queue_res.status_code, 200)
        self.assertEqual(len(queue_res.data), 1)

        # Complete schedule -> customer signoff required before invoice
        comp_res = self.client.post(f"/api/jobs/work-schedules/{schedule.id}/progress/", {"action": "COMPLETE"}, format="json")
        self.assertEqual(comp_res.status_code, 200)
        self.assertEqual(comp_res.data["customer_signoff_status"], WorkSchedule.CustomerSignoffStatus.PENDING)

        blocked_inv = self.client.post(reverse("invoice-list-create"), {"quotation": quotation.id}, format="json")
        self.assertEqual(blocked_inv.status_code, 400)

        # Customer approves completion -> invoice succeeds
        self.client.force_authenticate(self.customer_user)
        signoff_res = self.client.post(
            f"/api/jobs/work-schedules/{schedule.id}/customer-signoff/",
            {"action": "APPROVE"},
            format="json",
        )
        self.assertEqual(signoff_res.status_code, 200, signoff_res.data)

        self.client.force_authenticate(self.contractor)
        inv_res = self.client.post(reverse("invoice-list-create"), {"quotation": quotation.id}, format="json")
        self.assertEqual(inv_res.status_code, 201, inv_res.data)

    def test_phase3_social_feed_connections_chat_and_quick_book(self):
        self.client.force_authenticate(self.painter)
        post_res = self.client.post(
            reverse("network-feed-list-create"),
            {
                "post_type": NetworkPost.PostType.AVAILABILITY,
                "title": "Available for Interior Painting",
                "body": "2-person crew ready in Bengaluru.",
                "city": "Bengaluru",
                "daily_wage": "900",
            },
            format="json",
        )
        self.assertEqual(post_res.status_code, 201, post_res.data)
        post_id = post_res.data["id"]

        self.client.force_authenticate(self.contractor)
        like_res = self.client.post(f"/api/jobs/network-feed/{post_id}/react/")
        self.assertEqual(like_res.status_code, 200)
        self.assertTrue(like_res.data["liked_by_me"])

        comment_res = self.client.post(
            f"/api/jobs/network-feed/{post_id}/comments/",
            {"body": "Can you start tomorrow?"},
            format="json",
        )
        self.assertEqual(comment_res.status_code, 201)

        conn_res = self.client.post(reverse("network-connections"), {"recipient_id": self.painter.id}, format="json")
        self.assertEqual(conn_res.status_code, 201)

        # Pre-booking direct chat allowed via active NetworkPost
        chat_res = self.client.get(f"/api/quotations/chat/conversations/?painter_id={self.painter.id}")
        self.assertEqual(chat_res.status_code, 200, chat_res.data)

        book_res = self.client.post(f"/api/jobs/network-feed/{post_id}/quick-book/", {}, format="json")
        self.assertEqual(book_res.status_code, 201, book_res.data)
