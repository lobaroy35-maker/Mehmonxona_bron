from django.utils import timezone
from rest_framework import serializers

from .models import Booking, Room, RoomType

MAX_NIGHTS = 30


class RoomTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = RoomType
        fields = ["id", "name"]


class RoomSerializer(serializers.ModelSerializer):
    room_type_name = serializers.CharField(source="room_type.name", read_only=True)

    class Meta:
        model = Room
        fields = [
            "id", "number", "room_type", "room_type_name", "floor", "capacity",
            "price_per_night", "description", "photo", "is_active",
        ]


class BookingRequestSerializer(serializers.Serializer):
    check_in = serializers.DateField(help_text="Kelish sanasi")
    check_out = serializers.DateField(help_text="Ketish sanasi")
    guests = serializers.IntegerField(min_value=1, help_text="Mehmonlar soni")

    def validate_check_in(self, value):
        if value < timezone.localdate():
            raise serializers.ValidationError("O'tib ketgan sanani band qilib bo'lmaydi.")
        return value

    def validate(self, attrs):
        nights = (attrs["check_out"] - attrs["check_in"]).days
        if nights < 1:
            raise serializers.ValidationError(
                {"check_out": "Ketish sanasi kelish sanasidan keyin bo'lishi kerak."}
            )
        if nights > MAX_NIGHTS:
            raise serializers.ValidationError({"check_out": f"Ko'pi bilan {MAX_NIGHTS} kecha band qilinadi."})
        return attrs


class BookingSerializer(serializers.ModelSerializer):
    room_number = serializers.CharField(source="room.number", read_only=True)
    guest_name = serializers.CharField(source="guest.username", read_only=True)
    nights = serializers.IntegerField(read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id", "room", "room_number", "guest_name", "check_in", "check_out", "nights",
            "guests", "status", "status_display", "total_price", "created_at",
        ]
        read_only_fields = fields
