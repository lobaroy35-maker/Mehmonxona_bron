from datetime import timedelta
from io import BytesIO

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image
from rest_framework.test import APITestCase

from users.models import User

from .models import Booking, Room, RoomType


def day(number):
    return timezone.localdate() + timedelta(days=number)


class HotelTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.guest = User.objects.create_user("ali", "ali@test.uz", "x")
        self.guest2 = User.objects.create_user("vali", "vali@test.uz", "x")
        self.manager = User.objects.create_user("lola", "lola@test.uz", "x", role="manager")
        self.standard = RoomType.objects.create(name="Standart")
        self.lux = RoomType.objects.create(name="Lyuks")
        self.room = self.make_room("101", capacity=2, price=400000)

    def make_room(self, number, capacity=2, price=300000, room_type=None, **extra):
        return Room.objects.create(
            number=number, room_type=room_type or self.standard, floor=1,
            capacity=capacity, price_per_night=price, **extra,
        )

    def book(self, room=None, start=5, end=8, guests=1):
        data = {"check_in": day(start).isoformat(), "check_out": day(end).isoformat(), "guests": guests}
        return self.client.post(f"/api/rooms/{(room or self.room).pk}/book/", data)

    def add_booking(self, start, end, guest=None, **extra):
        return Booking.objects.create(
            room=self.room, guest=guest or self.guest, check_in=day(start), check_out=day(end),
            guests=1, total_price=1, **extra,
        )

    def test_manager_creates_room_with_photo(self):
        data = {"number": "305", "room_type": self.lux.pk, "floor": 3, "capacity": 3, "price_per_night": 900000}
        self.client.force_authenticate(self.guest)
        self.assertEqual(self.client.post("/api/rooms/", data).status_code, 403)
        buffer = BytesIO()
        Image.new("RGB", (10, 10), "navy").save(buffer, "PNG")
        data["photo"] = SimpleUploadedFile("xona.png", buffer.getvalue(), content_type="image/png")
        self.client.force_authenticate(self.manager)
        response = self.client.post("/api/rooms/", data, format="multipart")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertIn("/media/rooms/", response.data["photo"])

    def test_manager_role_is_not_open(self):
        data = {"username": "xaker", "email": "x@test.uz", "password": "Murakkab#2026", "role": "manager"}
        self.assertEqual(self.client.post("/api/auth/register/", data).status_code, 400)

    def test_booking_price_and_dates(self):
        self.assertEqual(self.book().status_code, 401)
        self.client.force_authenticate(self.guest)
        response = self.book(start=5, end=8)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual((response.data["nights"], response.data["total_price"]), (3, 1200000))
        for start, end in [(8, 8), (9, 7), (-1, 2), (40, 71)]:
            with self.subTest(start=start, end=end):
                self.assertEqual(self.book(start=start, end=end).status_code, 400)

    def test_no_double_booking(self):
        self.client.force_authenticate(self.guest)
        self.assertEqual(self.book(start=1, end=4).status_code, 201)
        self.client.force_authenticate(self.guest2)
        self.assertEqual(self.book(start=3, end=5).status_code, 400)
        self.assertEqual(self.book(start=0, end=2).status_code, 400)
        # Bir mehmon chiqib ketgan kuni boshqasi kirishi mumkin
        self.assertEqual(self.book(start=4, end=6).status_code, 201)

    def test_guests_cannot_exceed_capacity(self):
        self.client.force_authenticate(self.guest)
        self.assertEqual(self.book(guests=3).status_code, 400)
        self.assertEqual(self.book(guests=2).status_code, 201)

    def test_free_rooms_filter(self):
        self.make_room("102")
        self.add_booking(10, 12)
        self.add_booking(20, 22, status=Booking.Status.CANCELLED)
        url = "/api/rooms/"
        busy = {"check_in": day(11).isoformat(), "check_out": day(13).isoformat()}
        self.assertEqual([r["number"] for r in self.client.get(url, busy).data["results"]], ["102"])
        free = {"check_in": day(12).isoformat(), "check_out": day(14).isoformat()}
        self.assertEqual(self.client.get(url, free).data["count"], 2)
        cancelled = {"check_in": day(20).isoformat(), "check_out": day(21).isoformat()}
        self.assertEqual(self.client.get(url, cancelled).data["count"], 2)

    def test_filter_search_ordering(self):
        self.make_room("201", capacity=4, price=700000, room_type=self.lux, description="Shahar manzarali")
        url = "/api/rooms/"
        self.assertEqual(self.client.get(url, {"capacity_min": 3}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"price_max": 500000}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"room_type": self.lux.pk}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"search": "manzara"}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"search": "lyuks"}).data["count"], 1)
        results = self.client.get(url, {"ordering": "-price_per_night"}).data["results"]
        self.assertEqual(results[0]["number"], "201")

    def test_inactive_room_hidden_from_guests(self):
        closed = self.make_room("999", is_active=False)
        self.assertEqual(self.client.get("/api/rooms/").data["count"], 1)
        self.client.force_authenticate(self.guest)
        self.assertEqual(self.book(closed).status_code, 404)
        self.client.force_authenticate(self.manager)
        self.assertEqual(self.client.get("/api/rooms/").data["count"], 2)

    def test_bookings_are_private(self):
        self.add_booking(3, 4)
        self.assertEqual(self.client.get("/api/bookings/").status_code, 401)
        self.client.force_authenticate(self.guest2)
        self.assertEqual(self.client.get("/api/bookings/").data["count"], 0)
        self.client.force_authenticate(self.manager)
        self.assertEqual(self.client.get("/api/bookings/").data["count"], 1)

    def test_cancel_booking(self):
        self.client.force_authenticate(self.guest)
        url = f"/api/bookings/{self.book(start=2, end=4).data['id']}/cancel/"
        self.client.force_authenticate(self.guest2)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.client.force_authenticate(self.guest)
        self.assertEqual(self.client.post(url).data["status"], "cancelled")
        self.assertEqual(self.client.post(url).status_code, 400)
        self.client.force_authenticate(self.guest2)
        self.assertEqual(self.book(start=2, end=4).status_code, 201)  # xona yana bo'shadi
        started = self.add_booking(-1, 1)
        self.client.force_authenticate(self.guest)
        self.assertEqual(self.client.post(f"/api/bookings/{started.pk}/cancel/").status_code, 400)

    def test_invoice_download(self):
        self.client.force_authenticate(self.guest)
        url = f"/api/bookings/{self.book(start=1, end=3).data['id']}/invoice/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        text = response.content.decode()
        self.assertIn("Xona: 101", text)
        self.assertIn("800000", text)
        self.client.force_authenticate(self.guest2)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_pagination(self):
        for number in range(11):
            self.make_room(f"5{number:02d}")
        data = self.client.get("/api/rooms/", {"page": 2}).data
        self.assertEqual((data["count"], len(data["results"])), (12, 2))
