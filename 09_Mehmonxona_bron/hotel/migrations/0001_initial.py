import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import config.validators


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="RoomType",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100, unique=True, verbose_name="Nomi")),
            ],
            options={"verbose_name": "Xona turi", "verbose_name_plural": "Xona turlari", "ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="Room",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("number", models.CharField(max_length=10, unique=True, verbose_name="Xona raqami")),
                ("floor", models.PositiveSmallIntegerField(verbose_name="Qavat")),
                ("capacity", models.PositiveSmallIntegerField(validators=[django.core.validators.MinValueValidator(1)], verbose_name="Necha kishilik")),
                ("price_per_night", models.PositiveIntegerField(validators=[django.core.validators.MinValueValidator(1)], verbose_name="Bir kecha narxi (so'm)")),
                ("description", models.TextField(blank=True, verbose_name="Tavsif")),
                ("photo", models.ImageField(blank=True, upload_to="rooms/", validators=[config.validators.validate_file_size], verbose_name="Rasm")),
                ("is_active", models.BooleanField(default=True, help_text="Ta'mirdagi xonani o'chirib qo'ying", verbose_name="Faol")),
                ("room_type", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="rooms", to="hotel.roomtype", verbose_name="Turi")),
            ],
            options={"verbose_name": "Xona", "verbose_name_plural": "Xonalar", "ordering": ["number"]},
        ),
        migrations.CreateModel(
            name="Booking",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("check_in", models.DateField(verbose_name="Kelish sanasi")),
                ("check_out", models.DateField(verbose_name="Ketish sanasi")),
                ("guests", models.PositiveSmallIntegerField(validators=[django.core.validators.MinValueValidator(1)], verbose_name="Mehmonlar soni")),
                ("status", models.CharField(choices=[("booked", "Band qilingan"), ("cancelled", "Bekor qilingan")], default="booked", max_length=20, verbose_name="Holati")),
                ("total_price", models.PositiveIntegerField(verbose_name="Jami narx (so'm)")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan")),
                ("room", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="bookings", to="hotel.room", verbose_name="Xona")),
                ("guest", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="bookings", to=settings.AUTH_USER_MODEL, verbose_name="Mehmon")),
            ],
            options={"verbose_name": "Bron", "verbose_name_plural": "Bronlar", "ordering": ["-check_in", "-id"]},
        ),
    ]
