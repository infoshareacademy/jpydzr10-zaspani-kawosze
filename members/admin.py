from django.contrib import admin

from members.models import GymMember, PriceItem, ScheduleEntry


@admin.register(GymMember)
class GymMemberAdmin(admin.ModelAdmin):
    list_display = ("name", "surname", "membership_card", "tel_no", "user")
    search_fields = ("name", "surname", "membership_card", "user__username")


@admin.register(PriceItem)
class PriceItemAdmin(admin.ModelAdmin):
    list_display = ("entry_type", "duration_months", "price", "payment_method", "is_active")
    search_fields = ("entry_type", "price", "payment_method")


@admin.register(ScheduleEntry)
class ScheduleEntryAdmin(admin.ModelAdmin):
    list_display = (
        "time_range",
        "monday",
        "tuesday",
        "wednesday",
        "thursday",
        "friday",
        "saturday",
        "sunday",
    )
    search_fields = (
        "time_range",
        "monday",
        "tuesday",
        "wednesday",
        "thursday",
        "friday",
        "saturday",
        "sunday",
    )
