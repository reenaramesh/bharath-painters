"""Facebook-style social feed & connection graph for Contractors and Applicators."""
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.db import models, transaction
from django.db.models import Avg, Count, Q
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import BharathUser
from quotations.models import PortalNotification
from .models import (
    ApplicatorBooking,
    NetworkFollowConnection,
    NetworkPost,
    NetworkPostComment,
    NetworkPostReaction,
    PainterSeekingPost,
    WorkReview,
)


def _is_social_member(user):
    return (
        user.is_active
        and user.role in (BharathUser.Roles.CONTRACTOR, BharathUser.Roles.PAINTER)
        and user.is_verified
        and user.verification_status == BharathUser.VerificationStatus.VERIFIED
    )


def _author_summary(user, request):
    rating_info = WorkReview.objects.filter(reviewee=user).aggregate(avg=Avg("rating"), cnt=Count("id"))
    city = ""
    company = ""
    if user.role == BharathUser.Roles.CONTRACTOR and hasattr(user, "contractor_profile"):
        city = getattr(user.contractor_profile, "city", "") or getattr(user.contractor_profile, "service_area", "")
        company = getattr(user.contractor_profile, "company_name", "")
    elif user.role == BharathUser.Roles.PAINTER and hasattr(user, "painter_profile"):
        city = getattr(user.painter_profile, "city", "") or getattr(user.painter_profile, "service_area", "")
    return {
        "id": user.id,
        "name": company or user.get_full_name() or user.mobile,
        "role": user.role,
        "bharath_id": user.bharath_id,
        "city": city,
        "is_verified": bool(user.is_verified),
        "rating_avg": round(float(rating_info["avg"]), 1) if rating_info["avg"] else None,
        "rating_count": rating_info["cnt"] or 0,
        "profile_photo": request.build_absolute_uri(user.profile_photo.url) if user.profile_photo else None,
    }


def _connection_state(viewer, other_id):
    if viewer.id == other_id:
        return {"status": "SELF", "connection_id": None}
    rel = NetworkFollowConnection.objects.filter(
        Q(requester=viewer, recipient_id=other_id) | Q(requester_id=other_id, recipient=viewer)
    ).first()
    if not rel:
        return {"status": "NONE", "connection_id": None}
    if rel.status == NetworkFollowConnection.Status.PENDING:
        return {
            "status": "PENDING_SENT" if rel.requester_id == viewer.id else "PENDING_RECEIVED",
            "connection_id": rel.id,
        }
    return {"status": rel.status, "connection_id": rel.id}


def _post_payload(post, viewer, request):
    reactions = list(post.reactions.all())
    comments = list(post.comments.select_related("author", "author__contractor_profile", "author__painter_profile").all())
    conn = _connection_state(viewer, post.author_id)
    return {
        "id": post.id,
        "post_type": post.post_type,
        "title": post.title,
        "body": post.body,
        "city": post.city,
        "pincode": post.pincode,
        "trade": post.trade,
        "daily_wage": str(post.daily_wage) if post.daily_wage is not None else None,
        "workers_needed": post.workers_needed,
        "available_from": post.available_from,
        "available_to": post.available_to,
        "photo_url": request.build_absolute_uri(post.photo.url) if post.photo else None,
        "before_photo_url": request.build_absolute_uri(post.before_photo.url) if post.before_photo else None,
        "author": _author_summary(post.author, request),
        "connection": conn,
        "likes_count": len(reactions),
        "liked_by_me": any(r.user_id == viewer.id for r in reactions),
        "comments_count": len(comments),
        "comments": [{
            "id": c.id,
            "body": c.body,
            "created_at": c.created_at,
            "author": _author_summary(c.author, request),
        } for c in comments[-5:]],
        "can_delete": post.author_id == viewer.id or viewer.role == BharathUser.Roles.ADMIN or viewer.is_superuser,
        "created_at": post.created_at,
    }


class NetworkPostListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role not in (BharathUser.Roles.CONTRACTOR, BharathUser.Roles.PAINTER, BharathUser.Roles.ADMIN):
            return Response({"detail": "Contractor or applicator access only."}, status=status.HTTP_403_FORBIDDEN)
        qs = NetworkPost.objects.filter(is_active=True).select_related(
            "author", "author__contractor_profile", "author__painter_profile",
        ).prefetch_related("reactions", "comments__author")
        post_type = str(request.query_params.get("post_type") or "").upper()
        if post_type in NetworkPost.PostType.values:
            qs = qs.filter(post_type=post_type)
        city = str(request.query_params.get("city") or "").strip()
        if city:
            qs = qs.filter(city__icontains=city)
        trade = str(request.query_params.get("trade") or "").strip()
        if trade:
            qs = qs.filter(trade__icontains=trade)
        if str(request.query_params.get("following") or "") == "1":
            connected_ids = set(
                NetworkFollowConnection.objects.filter(
                    status=NetworkFollowConnection.Status.ACCEPTED,
                ).filter(Q(requester=request.user) | Q(recipient=request.user)).values_list("requester_id", "recipient_id")
            )
            flat_ids = {uid for pair in connected_ids for uid in pair} | {request.user.id}
            qs = qs.filter(author_id__in=flat_ids)
        return Response([_post_payload(post, request.user, request) for post in qs[:50]])

    def post(self, request):
        if not _is_social_member(request.user):
            return Response({"detail": "Only verified contractors and paint applicators can publish feed posts."}, status=status.HTTP_403_FORBIDDEN)
        post_type = str(request.data.get("post_type") or NetworkPost.PostType.WORK_SHOWCASE).upper()
        if post_type not in NetworkPost.PostType.values:
            return Response({"post_type": "Select a valid post type."}, status=status.HTTP_400_BAD_REQUEST)
        body = str(request.data.get("body") or "").strip()
        if not body or len(body) > 4000:
            return Response({"body": "Enter post details (up to 4000 characters)."}, status=status.HTTP_400_BAD_REQUEST)
        daily_wage = None
        if request.data.get("daily_wage") not in (None, ""):
            try:
                daily_wage = Decimal(str(request.data.get("daily_wage")))
                if daily_wage <= 0:
                    return Response({"daily_wage": "Daily wage must be positive."}, status=status.HTTP_400_BAD_REQUEST)
            except InvalidOperation:
                return Response({"daily_wage": "Enter a valid daily wage amount."}, status=status.HTTP_400_BAD_REQUEST)
        workers_needed = None
        if request.data.get("workers_needed") not in (None, ""):
            try:
                workers_needed = int(request.data.get("workers_needed"))
                if workers_needed <= 0:
                    return Response({"workers_needed": "Workers needed must be at least 1."}, status=status.HTTP_400_BAD_REQUEST)
            except (TypeError, ValueError):
                return Response({"workers_needed": "Enter a valid number of workers."}, status=status.HTTP_400_BAD_REQUEST)
        available_from = parse_date(str(request.data.get("available_from") or "")) or None
        available_to = parse_date(str(request.data.get("available_to") or "")) or None
        if available_from and available_to and available_to < available_from:
            return Response({"available_to": "End date cannot precede start date."}, status=status.HTTP_400_BAD_REQUEST)
        post = NetworkPost.objects.create(
            author=request.user,
            post_type=post_type,
            title=str(request.data.get("title") or "").strip()[:160],
            body=body,
            city=str(request.data.get("city") or "").strip()[:120],
            pincode=str(request.data.get("pincode") or "").strip()[:12],
            trade=str(request.data.get("trade") or "").strip()[:120],
            daily_wage=daily_wage,
            workers_needed=workers_needed,
            available_from=available_from,
            available_to=available_to,
            photo=request.FILES.get("photo"),
            before_photo=request.FILES.get("before_photo"),
        )
        return Response(_post_payload(post, request.user, request), status=status.HTTP_201_CREATED)


class NetworkPostDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        post = NetworkPost.objects.filter(pk=pk, is_active=True).first()
        if not post:
            return Response({"detail": "Post not found."}, status=status.HTTP_404_NOT_FOUND)
        if post.author_id != request.user.id and request.user.role != BharathUser.Roles.ADMIN and not request.user.is_superuser:
            return Response({"detail": "Only the post author can remove this post."}, status=status.HTTP_403_FORBIDDEN)
        post.is_active = False
        post.save(update_fields=("is_active", "updated_at"))
        return Response(status=status.HTTP_204_NO_CONTENT)


class NetworkPostReactView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if not _is_social_member(request.user):
            return Response({"detail": "Verified contractor or applicator account required."}, status=status.HTTP_403_FORBIDDEN)
        post = NetworkPost.objects.filter(pk=pk, is_active=True).first()
        if not post:
            return Response({"detail": "Post not found."}, status=status.HTTP_404_NOT_FOUND)
        existing = NetworkPostReaction.objects.filter(post=post, user=request.user).first()
        if existing:
            existing.delete()
            liked = False
        else:
            NetworkPostReaction.objects.create(post=post, user=request.user, reaction="LIKE")
            liked = True
            if post.author_id != request.user.id:
                PortalNotification.objects.create(
                    recipient=post.author,
                    actor=request.user,
                    event_type="NETWORK_POST_LIKE",
                    title="Someone liked your post",
                    message=f"{request.user.get_full_name() or request.user.mobile} liked your feed post.",
                    link="/labour-feed",
                )
        return Response({
            "post_id": post.id,
            "liked_by_me": liked,
            "likes_count": post.reactions.count(),
        })


class NetworkPostCommentView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        post = NetworkPost.objects.filter(pk=pk, is_active=True).first()
        if not post:
            return Response({"detail": "Post not found."}, status=status.HTTP_404_NOT_FOUND)
        comments = post.comments.select_related("author", "author__contractor_profile", "author__painter_profile")
        return Response([{
            "id": c.id,
            "body": c.body,
            "created_at": c.created_at,
            "author": _author_summary(c.author, request),
        } for c in comments])

    def post(self, request, pk):
        if not _is_social_member(request.user):
            return Response({"detail": "Verified contractor or applicator account required."}, status=status.HTTP_403_FORBIDDEN)
        post = NetworkPost.objects.filter(pk=pk, is_active=True).first()
        if not post:
            return Response({"detail": "Post not found."}, status=status.HTTP_404_NOT_FOUND)
        body = str(request.data.get("body") or "").strip()
        if not body or len(body) > 1200:
            return Response({"body": "Enter a comment (up to 1200 characters)."}, status=status.HTTP_400_BAD_REQUEST)
        comment = NetworkPostComment.objects.create(post=post, author=request.user, body=body)
        if post.author_id != request.user.id:
            PortalNotification.objects.create(
                recipient=post.author,
                actor=request.user,
                event_type="NETWORK_POST_COMMENT",
                title="New comment on your post",
                message=f"{request.user.get_full_name() or request.user.mobile}: {body[:120]}",
                link="/labour-feed",
            )
        return Response({
            "id": comment.id,
            "body": comment.body,
            "created_at": comment.created_at,
            "author": _author_summary(request.user, request),
        }, status=status.HTTP_201_CREATED)


class NetworkConnectionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not _is_social_member(request.user):
            return Response({"detail": "Verified contractor or applicator account required."}, status=status.HTTP_403_FORBIDDEN)
        rows = NetworkFollowConnection.objects.filter(
            Q(requester=request.user) | Q(recipient=request.user)
        ).select_related(
            "requester", "requester__contractor_profile", "requester__painter_profile",
            "recipient", "recipient__contractor_profile", "recipient__painter_profile",
        ).order_by("-updated_at")
        accepted, incoming, outgoing = [], [], []
        known_ids = {request.user.id}
        for row in rows:
            other = row.recipient if row.requester_id == request.user.id else row.requester
            known_ids.add(other.id)
            item = {
                "id": row.id,
                "status": row.status,
                "user": _author_summary(other, request),
                "created_at": row.created_at,
            }
            if row.status == NetworkFollowConnection.Status.ACCEPTED:
                accepted.append(item)
            elif row.status == NetworkFollowConnection.Status.PENDING:
                if row.recipient_id == request.user.id:
                    incoming.append(item)
                else:
                    outgoing.append(item)
        suggestions = BharathUser.objects.filter(
            is_active=True,
            is_verified=True,
            verification_status=BharathUser.VerificationStatus.VERIFIED,
            role__in=(BharathUser.Roles.CONTRACTOR, BharathUser.Roles.PAINTER),
        ).exclude(id__in=known_ids).select_related("contractor_profile", "painter_profile").order_by("-date_joined")[:12]
        return Response({
            "connections": accepted,
            "incoming_requests": incoming,
            "outgoing_requests": outgoing,
            "suggestions": [_author_summary(u, request) for u in suggestions],
        })

    def post(self, request):
        if not _is_social_member(request.user):
            return Response({"detail": "Verified contractor or applicator account required."}, status=status.HTTP_403_FORBIDDEN)
        target = BharathUser.objects.filter(
            pk=request.data.get("recipient_id"),
            is_active=True,
            is_verified=True,
            verification_status=BharathUser.VerificationStatus.VERIFIED,
            role__in=(BharathUser.Roles.CONTRACTOR, BharathUser.Roles.PAINTER),
        ).exclude(pk=request.user.id).first()
        if not target:
            return Response({"recipient_id": "Select a verified contractor or paint applicator."}, status=status.HTTP_400_BAD_REQUEST)
        existing = NetworkFollowConnection.objects.filter(
            Q(requester=request.user, recipient=target) | Q(requester=target, recipient=request.user)
        ).first()
        if existing:
            if existing.status == NetworkFollowConnection.Status.DECLINED:
                existing.requester = request.user
                existing.recipient = target
                existing.status = NetworkFollowConnection.Status.PENDING
                existing.save(update_fields=("requester", "recipient", "status", "updated_at"))
            return Response({"id": existing.id, "status": existing.status})
        conn = NetworkFollowConnection.objects.create(requester=request.user, recipient=target)
        PortalNotification.objects.create(
            recipient=target,
            actor=request.user,
            event_type="NETWORK_CONNECT_REQUEST",
            title="New network connection request",
            message=f"{request.user.get_full_name() or request.user.mobile} wants to connect with you.",
            link="/labour-feed",
        )
        return Response({"id": conn.id, "status": conn.status}, status=status.HTTP_201_CREATED)


class NetworkConnectionActionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        conn = NetworkFollowConnection.objects.filter(pk=pk).filter(
            Q(requester=request.user) | Q(recipient=request.user)
        ).first()
        if not conn:
            return Response({"detail": "Connection not found."}, status=status.HTTP_404_NOT_FOUND)
        action = str(request.data.get("action") or "").upper()
        if action == "ACCEPT":
            if conn.recipient_id != request.user.id:
                return Response({"detail": "Only the recipient can accept this request."}, status=status.HTTP_403_FORBIDDEN)
            conn.status = NetworkFollowConnection.Status.ACCEPTED
            conn.save(update_fields=("status", "updated_at"))
            PortalNotification.objects.create(
                recipient=conn.requester,
                actor=request.user,
                event_type="NETWORK_CONNECT_ACCEPTED",
                title="Connection request accepted",
                message=f"{request.user.get_full_name() or request.user.mobile} accepted your network connection.",
                link="/labour-feed",
            )
            return Response({"id": conn.id, "status": conn.status})
        if action == "DECLINE":
            if conn.recipient_id != request.user.id:
                return Response({"detail": "Only the recipient can decline this request."}, status=status.HTTP_403_FORBIDDEN)
            conn.status = NetworkFollowConnection.Status.DECLINED
            conn.save(update_fields=("status", "updated_at"))
            return Response({"id": conn.id, "status": conn.status})
        if action == "REMOVE":
            conn.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response({"action": "Select ACCEPT, DECLINE, or REMOVE."}, status=status.HTTP_400_BAD_REQUEST)


class NetworkFeedQuickBookView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        if request.user.role != BharathUser.Roles.CONTRACTOR or not _is_social_member(request.user):
            return Response({"detail": "Only verified contractors can quick-book from the feed."}, status=status.HTTP_403_FORBIDDEN)
        post = NetworkPost.objects.select_related("author").filter(pk=pk, is_active=True).first()
        if not post or post.author.role != BharathUser.Roles.PAINTER:
            return Response({"detail": "Applicator post not found."}, status=status.HTTP_404_NOT_FOUND)
        start_date = parse_date(str(request.data.get("start_date") or "")) or post.available_from or timezone.localdate()
        end_date = parse_date(str(request.data.get("end_date") or "")) or post.available_to or (start_date + timedelta(days=2))
        if end_date < start_date:
            return Response({"end_date": "End date cannot precede start date."}, status=status.HTTP_400_BAD_REQUEST)
        booking = ApplicatorBooking.objects.create(
            contractor=request.user,
            applicator=post.author,
            work_type=(post.trade or post.title or "Painting work")[:180],
            pincode=(post.pincode or "000000")[:6],
            start_date=start_date,
            end_date=end_date,
            wage_type=PainterSeekingPost.WageType.DAILY,
            agreed_wage=post.daily_wage,
            notes=str(request.data.get("note") or f"Booked via feed post #{post.id}").strip(),
        )
        PortalNotification.objects.create(
            recipient=post.author,
            actor=request.user,
            event_type="APPLICATOR_BOOKING",
            title="New booking request from feed",
            message=f"{request.user.get_full_name() or request.user.mobile} sent a booking request ({start_date} to {end_date}).",
            link="/painter-bookings",
        )
        return Response({"booking_id": booking.id, "status": booking.status}, status=status.HTTP_201_CREATED)
