from django.contrib import admin

from .models import Booking, Room, RoomType

admin.site.register(RoomType)


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ("number", "room_type", "floor", "capacity", "price_per_night", "is_active")
    list_filter = ("room_type", "floor", "is_active")
    search_fields = ("number",)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("room", "guest", "check_in", "check_out", "status", "total_price")
    list_filter = ("status",)
