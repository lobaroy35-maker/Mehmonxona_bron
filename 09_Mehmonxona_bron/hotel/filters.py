import django_filters as filters

from .models import Room


class RoomFilter(filters.FilterSet):
    capacity_min = filters.NumberFilter(field_name="capacity", lookup_expr="gte", label="Kamida necha kishilik")
    price_max = filters.NumberFilter(field_name="price_per_night", lookup_expr="lte", label="Eng yuqori narx")
    check_in = filters.DateFilter(method="skip", label="Kelish sanasi (check_out bilan birga)")
    check_out = filters.DateFilter(method="skip", label="Ketish sanasi (check_in bilan birga)")

    class Meta:
        model = Room
        fields = ["room_type", "floor"]

    def skip(self, queryset, name, value):
        # Ikki sana birga kerak, ular pastdagi filter_queryset ichida ishlatiladi
        return queryset

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)
        check_in = self.form.cleaned_data.get("check_in")
        check_out = self.form.cleaned_data.get("check_out")
        if check_in and check_out and check_in < check_out:
            queryset = queryset.free_between(check_in, check_out)
        return queryset
