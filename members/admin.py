from django.contrib import admin, messages
from django.http import HttpResponse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from members.models import GymMember, PriceItem, ScheduleEntry


@admin.action(description=_("Pobierz raport wybranych klubowiczów (PDF)"))
def export_members_pdf(modeladmin, request, queryset):
    try:
        from members.reports import build_members_pdf
    except ModuleNotFoundError as error:
        if error.name != "reportlab":
            raise
        messages.error(
            request,
            _("Eksport PDF jest niedostępny. Zainstaluj zależności z requirements.txt."),
        )
        return None

    pdf_content = build_members_pdf(queryset)
    filename = timezone.localtime().strftime("raport_klubowiczow_%Y%m%d_%H%M.pdf")
    response = HttpResponse(pdf_content, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@admin.register(GymMember)
class GymMemberAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "surname",
        "membership_card",
        "tel_no",
        "user",
        "membership_plan",
        "membership_expires_at",
        "notification_method",
    )
    search_fields = ("name", "surname", "membership_card", "user__username")
    list_filter = ("membership_plan", "notification_method")
    actions = (export_members_pdf,)


@admin.register(PriceItem)
class PriceItemAdmin(admin.ModelAdmin):
    list_display = (
        "entry_type",
        "duration_months",
        "price",
        "payment_method",
        "is_active",
    )
    list_filter = ("is_active",)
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
