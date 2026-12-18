from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .filters import RoomFilter
from .models import Booking, Room, RoomType
from .permissions import IsAdminOrReadOnly, IsManagerOrReadOnly, is_manager
from .serializers import (
    BookingRequestSerializer,
    BookingSerializer,
    RoomSerializer,
    RoomTypeSerializer,
)


class RoomTypeViewSet(viewsets.ModelViewSet):
    queryset = RoomType.objects.all()
    serializer_class = RoomTypeSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["name"]


class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.select_related("room_type")
    serializer_class = RoomSerializer
    permission_classes = [IsManagerOrReadOnly]
    filterset_class = RoomFilter
    search_fields = ["number", "description", "room_type__name"]
    ordering_fields = ["price_per_night", "capacity", "number", "floor"]

    def get_queryset(self):
        queryset = super().get_queryset()
        # Ta'mirdagi xonalarni faqat menejer ko'radi
        if not is_manager(self.request.user):
            queryset = queryset.active()
        return queryset

    @extend_schema(
        summary="Xonani band qilish",
        request=BookingRequestSerializer,
        responses={201: BookingSerializer},
    )
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def book(self, request, pk=None):
        room_id = self.get_object().pk
        data = BookingRequestSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        check_in = data.validated_data["check_in"]
        check_out = data.validated_data["check_out"]
        guests = data.validated_data["guests"]
        with transaction.atomic():
            # Xona qatorini qulflaymiz: bir sanani ikki kishi bir vaqtda band qilmasin
            room = Room.objects.select_for_update().get(pk=room_id)
            if guests > room.capacity:
                raise ValidationError({"guests": f"Bu xona {room.capacity} kishilik."})
            if room.bookings.active().overlapping(check_in, check_out).exists():
                raise ValidationError({"detail": "Bu sanalarda xona band."})
            booking = Booking.objects.create(
                room=room,
                guest=request.user,
                check_in=check_in,
                check_out=check_out,
                guests=guests,
                total_price=(check_out - check_in).days * room.price_per_night,
            )
        return Response(BookingSerializer(booking).data, status=201)


class BookingViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Mehmon o'z bronlarini, menejer hamma bronlarni ko'radi."""

    queryset = Booking.objects.select_related("room__room_type", "guest")
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["status", "room"]
    ordering_fields = ["check_in", "created_at", "total_price"]

    def get_queryset(self):
        queryset = super().get_queryset()
        if getattr(self, "swagger_fake_view", False) or is_manager(self.request.user):
            return queryset
        return queryset.filter(guest=self.request.user)

    @extend_schema(summary="Bronni bekor qilish", request=None, responses=BookingSerializer)
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        booking = self.get_object()
        if booking.status == Booking.Status.CANCELLED:
            raise ValidationError({"detail": "Bron allaqachon bekor qilingan."})
        if booking.check_in <= timezone.localdate():
            raise ValidationError({"detail": "Kelish kuni kelgan bronni bekor qilib bo'lmaydi."})
        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=["status"])
        return Response(BookingSerializer(booking).data)

    @extend_schema(summary="Hisob-fakturani yuklab olish", responses={200: OpenApiTypes.BINARY})
    @action(detail=True, methods=["get"])
    def invoice(self, request, pk=None):
        booking = self.get_object()
        room = booking.room
        lines = [
            "HISOB-FAKTURA",
            f"Bron raqami: {booking.pk}",
            f"Mehmon: {booking.guest.username}",
            f"Xona: {room.number} ({room.room_type.name})",
            f"Sanalar: {booking.check_in:%d.%m.%Y} - {booking.check_out:%d.%m.%Y}",
            f"Kechalar soni: {booking.nights}",
            f"Jami: {booking.total_price} so'm",
            f"Holati: {booking.get_status_display()}",
        ]
        response = HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="hisob_{booking.pk}.txt"'
        return response
