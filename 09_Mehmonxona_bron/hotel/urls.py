from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("rooms", views.RoomViewSet)
router.register("bookings", views.BookingViewSet)
router.register("room-types", views.RoomTypeViewSet)

urlpatterns = router.urls
