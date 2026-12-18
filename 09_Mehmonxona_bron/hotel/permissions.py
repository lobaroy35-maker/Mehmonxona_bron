from rest_framework.permissions import SAFE_METHODS, BasePermission


def is_manager(user):
    return bool(user and user.is_authenticated and (user.is_staff or user.role == "manager"))


class IsAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or bool(request.user and request.user.is_staff)


class IsManagerOrReadOnly(BasePermission):
    """Xonalarni hamma ko'radi, faqat menejer qo'shadi va o'zgartiradi."""

    message = "Xonalarni faqat menejer boshqaradi."

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or is_manager(request.user)
