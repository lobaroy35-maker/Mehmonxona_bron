from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from config.validators import validate_file_size


def money(value):
    """1200000 -> "1 200 000 so'm" """
    return f"{value:,} so'm".replace(",", " ")


class RoomType(models.Model):
    name = models.CharField("Nomi", max_length=100, unique=True)

    class Meta:
        verbose_name = "Xona turi"
        verbose_name_plural = "Xona turlari"
        ordering = ["name"]

    def __str__(self):
        return self.name


class RoomQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)

    def free_between(self, check_in, check_out):
        """Shu sanalarda band qilinmagan xonalar."""
        busy = Booking.objects.active().overlapping(check_in, check_out).values("room_id")
        return self.exclude(pk__in=busy)


class Room(models.Model):
    number = models.CharField("Xona raqami", max_length=10, unique=True)
    room_type = models.ForeignKey(
        RoomType, on_delete=models.PROTECT, related_name="rooms", verbose_name="Turi"
    )
    floor = models.PositiveSmallIntegerField("Qavat")
    capacity = models.PositiveSmallIntegerField("Necha kishilik", validators=[MinValueValidator(1)])
    price_per_night = models.PositiveIntegerField(
        "Bir kecha narxi (so'm)", validators=[MinValueValidator(1)]
    )
    description = models.TextField("Tavsif", blank=True)
    photo = models.ImageField("Rasm", upload_to="rooms/", blank=True, validators=[validate_file_size])
    is_active = models.BooleanField(
        "Faol", default=True, help_text="Ta'mirdagi xonani o'chirib qo'ying"
    )

    objects = RoomQuerySet.as_manager()

    class Meta:
        verbose_name = "Xona"
        verbose_name_plural = "Xonalar"
        ordering = ["number"]

    def __str__(self):
        return f"{self.number}-xona"

    @property
    def price_label(self):
        return money(self.price_per_night)


class BookingQuerySet(models.QuerySet):
    def active(self):
        return self.filter(status=Booking.Status.BOOKED)

    def overlapping(self, check_in, check_out):
        # Ikki oraliq kesishadi: biri ikkinchisi tugashidan oldin boshlansa
        return self.filter(check_in__lt=check_out, check_out__gt=check_in)


class Booking(models.Model):
    class Status(models.TextChoices):
        BOOKED = "booked", "Band qilingan"
        CANCELLED = "cancelled", "Bekor qilingan"

    room = models.ForeignKey(
        Room, on_delete=models.CASCADE, related_name="bookings", verbose_name="Xona"
    )
    guest = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookings",
        verbose_name="Mehmon",
    )
    check_in = models.DateField("Kelish sanasi")
    check_out = models.DateField("Ketish sanasi")
    guests = models.PositiveSmallIntegerField("Mehmonlar soni", validators=[MinValueValidator(1)])
    status = models.CharField(
        "Holati", max_length=20, choices=Status.choices, default=Status.BOOKED
    )
    total_price = models.PositiveIntegerField("Jami narx (so'm)")
    created_at = models.DateTimeField("Yaratilgan", auto_now_add=True)

    objects = BookingQuerySet.as_manager()

    class Meta:
        verbose_name = "Bron"
        verbose_name_plural = "Bronlar"
        ordering = ["-check_in", "-id"]

    def __str__(self):
        return f"{self.room} - {self.guest}"

    @property
    def nights(self):
        return (self.check_out - self.check_in).days
