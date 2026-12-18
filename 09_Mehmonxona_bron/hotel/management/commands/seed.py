from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from config.demo import demo_user
from hotel.models import Booking, Room, RoomType

ROOMS = [
    ("101", "Standart", 1, 2, 450000, "Ikki kishilik qulay xona, ish stoli va tez internet bor."),
    ("102", "Standart", 1, 1, 320000, "Bir kishilik ixcham xona, xizmat safari uchun qulay."),
    ("201", "Oilaviy", 2, 4, 780000, "Ikki xonali, bolalar uchun qo'shimcha karavot bor."),
    ("202", "Oilaviy", 2, 3, 650000, "Balkonli keng xona, hovli tomonga qaragan."),
    ("301", "Lyuks", 3, 2, 1200000, "Shahar manzarali xona, alohida mehmonxona burchagi bilan."),
    ("302", "Lyuks", 3, 2, 1350000, "Eng yuqori qavatdagi prezident xonasi."),
]


class Command(BaseCommand):
    help = "Namunaviy xonalar va foydalanuvchilarni yaratadi"

    def handle(self, *args, **options):
        demo_user("menejer", "manager")
        guest = demo_user("mehmon", "guest")
        for number, kind, floor, capacity, price, text in ROOMS:
            Room.objects.get_or_create(
                number=number,
                defaults={
                    "room_type": RoomType.objects.get_or_create(name=kind)[0],
                    "floor": floor,
                    "capacity": capacity,
                    "price_per_night": price,
                    "description": text,
                },
            )
        if not Booking.objects.filter(guest=guest).exists():
            room = Room.objects.get(number="101")
            start = timezone.localdate() + timedelta(days=7)
            Booking.objects.create(
                room=room, guest=guest, check_in=start, check_out=start + timedelta(days=2),
                guests=2, total_price=2 * room.price_per_night,
            )
        self.stdout.write(self.style.SUCCESS("Namunaviy ma'lumotlar tayyor."))
