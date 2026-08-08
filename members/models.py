import math
import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


def generate_membership_card():
    return secrets.token_hex(3).upper()


class GymMember(models.Model):
    PAYMENT_STATUS_CHOICES = (
        ("unpaid", _("Nieopłacone")),
        ("paid", _("Opłacone")),
    )
    NOTIFICATION_METHOD_CHOICES = (
        ("none", _("Nie, dziękuję")),
        ("email", _("E-mail")),
        ("phone", _("Telefon")),
        ("both", _("E-mail i telefon")),
    )
    # To jest webowa wersja modelu członka siłowni.
    # Przenosimy tu pola z wcześniejszej klasy GymMember z wersji konsolowej.
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_("Użytkownik"),
    )
    name = models.CharField(max_length=100)
    surname = models.CharField(max_length=100)
    tel_no = models.CharField(max_length=20)
    membership_card = models.CharField(
        _("Numer karty"),
        max_length=6,
        unique=True,
        default=generate_membership_card,
        editable=False,
        db_column="membershipcard",
    )
    membership_plan = models.ForeignKey(
        "PriceItem",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="members",
        verbose_name=_("Zakupiony karnet"),
    )
    membership_started_at = models.DateTimeField(
        _("Data zakupu karnetu"),
        null=True,
        blank=True,
    )
    membership_expires_at = models.DateTimeField(
        _("Data wygaśnięcia karnetu"),
        null=True,
        blank=True,
    )
    payment_status = models.CharField(
        _("Status płatności"),
        max_length=10,
        choices=PAYMENT_STATUS_CHOICES,
        default="unpaid",
    )
    notification_method = models.CharField(
        _("Czy chcesz otrzymywać informacje o zajęciach, płatnościach i odnowieniach?"),
        max_length=10,
        choices=NOTIFICATION_METHOD_CHOICES,
        default="none",
    )

    def __str__(self):
        return f"{self.name} {self.surname} ({self.membership_card})"

    @property
    def has_active_membership(self):
        return bool(
            self.membership_plan
            and self.membership_expires_at
            and self.membership_expires_at > timezone.now()
        )

    @property
    def membership_days_remaining(self):
        if not self.has_active_membership:
            return 0
        remaining = self.membership_expires_at - timezone.now()
        return max(0, math.ceil(remaining.total_seconds() / 86400))


class PriceItem(models.Model):
    DURATION_CHOICES = (
        (1, _("1 miesiąc")),
        (3, _("3 miesiące")),
        (6, _("6 miesięcy")),
    )

    entry_type = models.CharField(_("Rodzaj wejścia"), max_length=100, blank=True)
    duration_months = models.PositiveSmallIntegerField(
        _("Okres karnetu"),
        choices=DURATION_CHOICES,
    )
    price = models.CharField(_("Cena"), max_length=50)
    payment_method = models.CharField(_("Sposób płatności"), max_length=100)
    is_active = models.BooleanField(_("Aktywny plan"), default=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.entry_type or 'Cennik'} - {self.price}"

    @property
    def display_name(self):
        return _("Karnet na %(duration)s") % {"duration": self.translated_duration}

    @property
    def visits_description(self):
        return _("Okres ważności: %(duration)s") % {"duration": self.translated_duration}

    @property
    def translated_duration(self):
        duration_labels = {
            1: _("1 miesiąc"),
            3: _("3 miesiące"),
            6: _("6 miesięcy"),
        }
        return duration_labels.get(self.duration_months, self.get_duration_months_display())

    @property
    def translated_payment_method(self):
        payment_method = self.payment_method.strip().lower()
        payment_method_labels = {
            "gotówka": _("gotówka"),
            "gotowka": _("gotówka"),
            "karta/blik": _("karta/blik"),
            "karta podarunkowa": _("karta podarunkowa"),
        }
        return payment_method_labels.get(payment_method, self.payment_method)


class ScheduleEntry(models.Model):
    time_range = models.CharField(_("Godzina"), max_length=50)
    monday = models.CharField(_("Poniedziałek"), max_length=100, blank=True)
    tuesday = models.CharField(_("Wtorek"), max_length=100, blank=True)
    wednesday = models.CharField(_("Środa"), max_length=100, blank=True)
    thursday = models.CharField(_("Czwartek"), max_length=100, blank=True)
    friday = models.CharField(_("Piątek"), max_length=100, blank=True)
    saturday = models.CharField(_("Sobota"), max_length=100, blank=True)
    sunday = models.CharField(_("Niedziela"), max_length=100, blank=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.time_range


class ScheduledTraining(models.Model):
    member = models.ForeignKey(
        GymMember,
        on_delete=models.CASCADE,
        related_name="scheduled_trainings",
    )
    activity = models.CharField(max_length=100)
    day = models.CharField(max_length=20)
    time_range = models.CharField(max_length=50)

    class Meta:
        ordering = ["day", "time_range", "activity"]
        constraints = [
            models.UniqueConstraint(
                fields=["member", "activity", "day", "time_range"],
                name="unique_member_scheduled_training",
            ),
        ]

    def __str__(self):
        return f"{self.activity} – {self.day}, {self.time_range}"
