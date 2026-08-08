from io import StringIO
from datetime import timedelta
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

from django.core.management import call_command
from django.core import mail
from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone, translation

from members.management.commands.import_members import normalize_membership_card
from members.admin import GymMemberAdmin, export_members_pdf
from members.models import GymMember, PriceItem, ScheduledTraining, ScheduleEntry
from django.contrib import admin
from members.views import _add_months


class ImportMembersCommandTests(TestCase):
    def test_import_members_creates_records_from_json_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "members.json"
            file_path.write_text(
                json.dumps(
                    [
                        {
                            "name": "Jan",
                            "surname": "Kowalski",
                            "tel_no": "123456789",
                            "membership_card": "M-1",
                        },
                        {
                            "name": "Anna",
                            "surname": "Nowak",
                            "tel_no": "987654321",
                            "membership_card": "M-2",
                        },
                    ]
                ),
                encoding="utf-8",
            )

            output = StringIO()
            call_command("import_members", file=str(file_path), stdout=output)

        self.assertEqual(2, GymMember.objects.count())
        self.assertTrue(
            GymMember.objects.filter(
                membership_card=normalize_membership_card("M-1")
            ).exists()
        )
        self.assertIn("Import zakonczony", output.getvalue())

    def test_import_members_updates_existing_member(self):
        GymMember.objects.create(
            name="Jan",
            surname="Stary",
            tel_no="000000000",
            membership_card=normalize_membership_card("M-1"),
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "members.json"
            file_path.write_text(
                json.dumps(
                    [
                        {
                            "name": "Jan",
                            "surname": "Nowy",
                            "tel_no": "111111111",
                            "membership_card": "M-1",
                        }
                    ]
                ),
                encoding="utf-8",
            )

            call_command("import_members", file=str(file_path))

        member = GymMember.objects.get(
            membership_card=normalize_membership_card("M-1")
        )
        self.assertEqual("Nowy", member.surname)
        self.assertEqual("111111111", member.tel_no)


class WebPageTests(TestCase):
    def test_price_list_has_three_allowed_durations(self):
        self.assertEqual(
            {1, 3, 6},
            {value for value, _ in PriceItem.DURATION_CHOICES},
        )

    def test_home_page_works(self):
        response = self.client.get(reverse("members:home"))

        self.assertEqual(200, response.status_code)

    def test_price_list_shows_only_active_prices(self):
        PriceItem.objects.create(
            entry_type="karnet",
            duration_months=1,
            price="50",
            payment_method="gotowka",
            is_active=True,
        )
        PriceItem.objects.create(
            entry_type="stary plan",
            duration_months=3,
            price="999",
            payment_method="gotowka",
            is_active=False,
        )

        response = self.client.get(reverse("members:price_list"))

        self.assertEqual(200, response.status_code)
        self.assertContains(response, "50 zł")
        self.assertNotContains(response, "999 zł")

    def test_select_plan_shows_payment_simulation(self):
        user = get_user_model().objects.create_user(
            username="buyer",
            password="testpass123",
        )
        GymMember.objects.create(user=user, name="Jan", surname="Kupujacy", tel_no="")
        self.client.force_login(user)
        price = PriceItem.objects.create(
            entry_type="karnet",
            duration_months=6,
            price="120",
            payment_method="blik",
        )

        response = self.client.get(reverse("members:select_plan", args=[price.id]))

        self.assertEqual(200, response.status_code)
        self.assertContains(response, "Symulacja płatności")
        self.assertContains(response, "120 zł")
        self.assertContains(response, "Dodaj do mojego konta")

    def test_english_payment_simulation_translates_database_values(self):
        user = get_user_model().objects.create_user(
            username="english-buyer",
            password="testpass123",
        )
        GymMember.objects.create(
            user=user,
            name="English",
            surname="Buyer",
            tel_no="",
        )
        self.client.force_login(user)
        price = PriceItem.objects.create(
            entry_type="karnet",
            duration_months=3,
            price="100",
            payment_method="karta/blik",
        )

        with translation.override("en"):
            response = self.client.get(
                reverse("members:select_plan", args=[price.id])
            )

        self.assertEqual(200, response.status_code)
        self.assertContains(response, "Payment simulation")
        self.assertContains(response, "Add to my account")
        self.assertContains(response, "3 months")
        self.assertContains(response, "card/BLIK")
        self.assertNotContains(response, "3 miesiące")
        self.assertNotContains(response, "karta/blik")

    def test_payment_simulation_adds_plan_and_returns_to_account(self):
        user = get_user_model().objects.create_user(
            username="buyer",
            password="testpass123",
        )
        member = GymMember.objects.create(
            user=user,
            name="Jan",
            surname="Kupujacy",
            tel_no="",
        )
        self.client.force_login(user)
        price = PriceItem.objects.create(
            entry_type="karnet",
            duration_months=3,
            price="120",
            payment_method="blik",
        )

        response = self.client.post(
            reverse("members:select_plan", args=[price.id]),
            follow=True,
        )

        member.refresh_from_db()
        self.assertEqual(200, response.status_code)
        self.assertContains(
            response,
            "Karnet na 3 miesiące został dodany do konta jako nieopłacony.",
        )
        self.assertContains(response, "Aktywny do")
        self.assertContains(response, "Dane konta")
        self.assertContains(response, "Status płatności")
        self.assertContains(response, "Nieopłacone")
        self.assertEqual(price, member.membership_plan)
        self.assertEqual("unpaid", member.payment_status)
        self.assertTrue(member.has_active_membership)
        self.assertIsNotNone(member.membership_started_at)
        self.assertIsNotNone(member.membership_expires_at)
        self.assertEqual(
            _add_months(member.membership_started_at, 3),
            member.membership_expires_at,
        )

    def test_schedule_page_works(self):
        ScheduleEntry.objects.create(time_range="10.00 - 11.00", monday="fitness")

        response = self.client.get(reverse("members:schedule"))

        self.assertEqual(200, response.status_code)
        self.assertContains(response, "fitness")
        self.assertContains(response, 'class="schedule-activity"')
        self.assertContains(response, 'id="schedule-dialog"')
        self.assertContains(response, 'class="schedule-dialog-close"')
        self.assertContains(response, '&times;', html=True)
        self.assertContains(
            response,
            "Zapisy są dostępne tylko dla zalogowanych użytkowników.",
        )

    def test_logged_in_user_can_open_schedule_sign_up_dialog(self):
        user = get_user_model().objects.create_user(
            username="schedule-user",
            password="testpass123",
        )
        ScheduleEntry.objects.create(time_range="10.00 - 11.00", monday="fitness")
        self.client.force_login(user)

        response = self.client.get(reverse("members:schedule"))

        self.assertContains(response, 'class="schedule-activity"')
        self.assertContains(response, 'id="schedule-dialog"')
        self.assertContains(response, "Zapisz się na")
        self.assertContains(response, "Dodaj do mojego konta")
        self.assertContains(
            response,
            f'action="{reverse("members:add_training")}"',
        )

    def test_schedule_sign_up_dialog_is_translated(self):
        user = get_user_model().objects.create_user(
            username="english-schedule-user",
            password="testpass123",
        )
        self.client.force_login(user)

        with translation.override("en"):
            response = self.client.get(reverse("members:schedule"))

        self.assertContains(response, "Sign up for")
        self.assertContains(response, "Add to my account")

    def test_faq_page_works(self):
        response = self.client.get(reverse("members:faq"))

        self.assertEqual(200, response.status_code)
        self.assertContains(response, "Najczęstsze pytania")
        self.assertContains(response, "Jak mogę kupić karnet")

    def test_contact_page_works(self):
        response = self.client.get(reverse("members:contact"))

        self.assertEqual(200, response.status_code)
        self.assertContains(response, "Lub skontaktuj się z nami mailowo")
        self.assertContains(response, 'name="email"')

    def test_english_registration_page_is_translated(self):
        with translation.override("en"):
            response = self.client.get(
                f"{reverse('admin_login')}?register=1&next=/en/"
            )

        self.assertEqual(200, response.status_code)
        self.assertContains(response, '<html lang="en">')
        self.assertContains(response, "Registration")
        self.assertContains(response, "Create a member account.")
        self.assertContains(
            response,
            'href="/en/admin/login/?next=/en/"',
        )
        self.assertNotContains(response, "Utwórz konto klubowicza.")

    def test_english_superuser_login_keeps_admin_language_prefix(self):
        get_user_model().objects.create_superuser(
            username="english-admin",
            password="testpass123",
        )

        with translation.override("en"):
            response = self.client.post(
                reverse("admin_login"),
                {
                    "username": "english-admin",
                    "password": "testpass123",
                    "next": "/en/",
                },
            )

        self.assertRedirects(response, "/en/admin/", fetch_redirect_response=False)

    def test_members_list_requires_admin_login(self):
        response = self.client.get(reverse("members:list"))

        self.assertEqual(302, response.status_code)
        self.assertIn("/admin/login/", response["Location"])

    def test_members_list_works_for_superuser(self):
        user = get_user_model().objects.create_superuser(
            username="admin",
            password="testpass123",
        )
        self.client.force_login(user)

        response = self.client.get(reverse("members:list"))

        self.assertEqual(200, response.status_code)
        self.assertContains(response, "Lista klubowiczów")

    def test_members_list_is_not_cached(self):
        user = get_user_model().objects.create_superuser(
            username="admin",
            password="testpass123",
        )
        self.client.force_login(user)

        response = self.client.get(reverse("members:list"))

        self.assertEqual(200, response.status_code)
        self.assertIn("no-cache", response["Cache-Control"])


class AccountPanelTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="klubowicz",
            password="StareHaslo123!",
        )
        self.member = GymMember.objects.create(
            user=self.user,
            name="Jan",
            surname="Kowalski",
            tel_no="123456789",
            membership_card="A1B2C3",
        )

    def test_account_menu_is_hidden_for_anonymous_user(self):
        response = self.client.get(reverse("members:home"))

        self.assertNotContains(response, "Moje konto")
        self.assertContains(response, "Logowanie")

    def test_account_menu_is_visible_after_login(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("members:home"))

        self.assertContains(response, "Moje konto")
        self.assertContains(response, "Dane konta")
        self.assertContains(response, "Zmiana hasła")
        self.assertContains(response, "Wyloguj")
        self.assertContains(response, "Nieaktywny")

    def test_logout_requires_post(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("members:logout"))

        self.assertEqual(405, response.status_code)
        self.assertIn("_auth_user_id", self.client.session)

    def test_logout_post_ends_session(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse("members:logout"))

        self.assertEqual(302, response.status_code)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_account_page_requires_login(self):
        response = self.client.get(reverse("members:account"))

        self.assertEqual(302, response.status_code)
        self.assertIn("/admin/login/", response["Location"])

    def test_english_account_redirects_to_english_login(self):
        with translation.override("en"):
            response = self.client.get(reverse("members:account"))

        self.assertEqual(302, response.status_code)
        self.assertIn("/en/admin/login/", response["Location"])

    def test_account_page_shows_member_data(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("members:account"))

        self.assertEqual(200, response.status_code)
        self.assertContains(response, "klubowicz")
        self.assertContains(response, "Jan")
        self.assertContains(response, "Kowalski")
        self.assertContains(response, "A1B2C3")
        self.assertContains(response, "Moje zaplanowane treningi")
        self.assertContains(response, "Brak zaplanowanych treningów.")

    def test_training_can_be_added_to_account(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("members:add_training"),
            {"activity": "fitness", "day": "Poniedziałek", "time_range": "10.00 - 11.00"},
            follow=True,
        )

        self.assertEqual(1, ScheduledTraining.objects.filter(member=self.member).count())
        self.assertContains(response, "Moje zaplanowane treningi")
        self.assertContains(response, "fitness")
        self.assertContains(response, "Poniedziałek")
        self.assertContains(response, "10.00 - 11.00")

    def test_training_can_be_removed_from_account(self):
        training = ScheduledTraining.objects.create(
            member=self.member,
            activity="fitness",
            day="Poniedziałek",
            time_range="10.00 - 11.00",
        )
        self.client.force_login(self.user)

        account_response = self.client.get(reverse("members:account"))
        self.assertContains(account_response, "Usuń trening")

        response = self.client.post(
            reverse("members:remove_training", args=[training.id]),
            follow=True,
        )

        self.assertFalse(ScheduledTraining.objects.filter(pk=training.id).exists())
        self.assertContains(response, "Trening został usunięty z Twojego konta.")
        self.assertContains(response, "Brak zaplanowanych treningów.")

    def test_unpaid_membership_can_be_paid_from_account(self):
        price = PriceItem.objects.create(
            entry_type="karnet",
            duration_months=1,
            price="50",
            payment_method="blik",
        )
        self.member.membership_plan = price
        self.member.membership_started_at = timezone.now()
        self.member.membership_expires_at = _add_months(timezone.now(), 1)
        self.member.payment_status = "unpaid"
        self.member.save()
        self.client.force_login(self.user)

        account_response = self.client.get(reverse("members:account"))
        self.assertContains(account_response, "Dokonaj płatności")

        response = self.client.post(
            reverse("members:pay_for_membership"),
            follow=True,
        )

        self.member.refresh_from_db()
        self.assertEqual("paid", self.member.payment_status)
        self.assertContains(response, "Płatność została zrealizowana.")
        self.assertContains(response, "Opłacone")
        self.assertNotContains(response, "Dokonaj płatności")

    def test_membership_can_be_removed_from_account(self):
        price = PriceItem.objects.create(
            entry_type="karnet",
            duration_months=1,
            price="50",
            payment_method="blik",
        )
        self.member.membership_plan = price
        self.member.membership_started_at = timezone.now()
        self.member.membership_expires_at = _add_months(timezone.now(), 1)
        self.member.save()
        self.client.force_login(self.user)

        account_response = self.client.get(reverse("members:account"))
        self.assertContains(account_response, "Usuń karnet")

        response = self.client.post(
            reverse("members:remove_membership"),
            follow=True,
        )

        self.member.refresh_from_db()
        self.assertIsNone(self.member.membership_plan)
        self.assertIsNone(self.member.membership_started_at)
        self.assertIsNone(self.member.membership_expires_at)
        self.assertContains(response, "Karnet został usunięty z Twojego konta.")

    def test_english_account_page_is_translated(self):
        self.client.force_login(self.user)

        with translation.override("en"):
            response = self.client.get(reverse("members:account"))

        self.assertEqual(200, response.status_code)
        self.assertContains(response, "Account details")
        self.assertContains(response, "Account status")
        self.assertContains(response, "Card number")
        self.assertContains(response, "First name")

    def test_password_change_keeps_user_logged_in(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("members:change_password"),
            {
                "old_password": "StareHaslo123!",
                "new_password1": "NoweHaslo456!",
                "new_password2": "NoweHaslo456!",
            },
            follow=True,
        )

        self.user.refresh_from_db()
        self.assertEqual(200, response.status_code)
        self.assertTrue(self.user.check_password("NoweHaslo456!"))
        self.assertIn("_auth_user_id", self.client.session)
        self.assertContains(response, "Hasło zostało pomyślnie zmienione.")

    def test_registration_generates_six_digit_hex_card(self):
        response = self.client.post(
            reverse("admin_login"),
            {
                "mode": "register",
                "next": reverse("members:home"),
                "username": "nowy_user",
                "password1": "MocneHaslo123!",
                "password2": "MocneHaslo123!",
            },
        )

        member = GymMember.objects.get(user__username="nowy_user")
        self.assertEqual(302, response.status_code)
        self.assertRegex(member.membership_card, r"^[0-9A-F]{6}$")
        self.assertEqual(
            "membershipcard",
            GymMember._meta.get_field("membership_card").db_column,
        )

    def test_account_data_can_be_edited_without_changing_card(self):
        self.client.force_login(self.user)
        original_card = self.member.membership_card

        response = self.client.post(
            reverse("members:account"),
            {
                "name": "Anna",
                "surname": "Nowak",
                "tel_no": "987654321",
                "notification_method": "both",
                "membership_card": "FFFFFF",
            },
            follow=True,
        )

        self.member.refresh_from_db()
        self.assertEqual(200, response.status_code)
        self.assertEqual("Anna", self.member.name)
        self.assertEqual("Nowak", self.member.surname)
        self.assertEqual("987654321", self.member.tel_no)
        self.assertEqual("both", self.member.notification_method)
        self.assertEqual(original_card, self.member.membership_card)

    def test_account_asks_for_notification_preference(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("members:account"))

        self.assertContains(
            response,
            "Czy chcesz otrzymywać informacje o zajęciach, płatnościach i odnowieniach?",
        )
        self.assertContains(response, "E-mail i telefon")

    def test_active_membership_is_shown_in_menu_and_account(self):
        plan = PriceItem.objects.create(
            entry_type="karnet",
            duration_months=1,
            price="50",
            payment_method="blik",
        )
        self.member.membership_plan = plan
        self.member.membership_started_at = timezone.now()
        self.member.membership_expires_at = timezone.now() + timedelta(days=30)
        self.member.save()
        self.client.force_login(self.user)

        home_response = self.client.get(reverse("members:home"))
        account_response = self.client.get(reverse("members:account"))

        self.assertContains(home_response, "Aktywny do")
        self.assertContains(account_response, "Karnet na 1 miesiąc")
        self.assertContains(account_response, "Pozostały czas")

    def test_expired_membership_is_inactive(self):
        plan = PriceItem.objects.create(
            entry_type="karnet",
            duration_months=1,
            price="50",
            payment_method="blik",
        )
        self.member.membership_plan = plan
        self.member.membership_started_at = timezone.now() - timedelta(days=40)
        self.member.membership_expires_at = timezone.now() - timedelta(days=10)
        self.member.save()
        self.client.force_login(self.user)

        response = self.client.get(reverse("members:home"))

        self.assertContains(response, "Nieaktywny")
        self.assertFalse(self.member.has_active_membership)


class AdminReportTests(TestCase):
    def test_admin_action_returns_pdf_report(self):
        GymMember.objects.create(
            name="Jan",
            surname="Kowalski",
            tel_no="123456789",
        )
        request = RequestFactory().get("/admin/members/gymmember/")
        model_admin = GymMemberAdmin(GymMember, admin.site)

        response = export_members_pdf(
            model_admin,
            request,
            GymMember.objects.all(),
        )

        self.assertEqual("application/pdf", response["Content-Type"])
        self.assertIn("raport_klubowiczow_", response["Content-Disposition"])
        self.assertTrue(response.content.startswith(b"%PDF"))
        self.assertGreater(len(response.content), 1000)


class ContactEmailTests(TestCase):
    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        DEFAULT_FROM_EMAIL="noreply@test.local",
    )
    def test_contact_form_sends_email_to_superuser(self):
        get_user_model().objects.create_superuser(
            username="admin-mail",
            email="admin@example.com",
            password="MocneHaslo123!",
        )

        response = self.client.post(
            reverse("members:contact"),
            {
                "name": "Jan Kowalski",
                "email": "jan@example.com",
                "message": "Prosze o kontakt.",
            },
            follow=True,
        )

        self.assertEqual(200, response.status_code)
        self.assertEqual(1, len(mail.outbox))
        self.assertEqual(["admin@example.com"], mail.outbox[0].to)
        self.assertIn("jan@example.com", mail.outbox[0].body)
        self.assertContains(response, "Wiadomość została wysłana do administratora!")

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_contact_form_does_not_log_personal_data_without_recipient(self):
        response = self.client.post(
            reverse("members:contact"),
            {
                "name": "Anna Nowak",
                "email": "anna@example.com",
                "message": "Wiadomosc testowa.",
            },
            follow=True,
        )

        self.assertEqual(200, response.status_code)
        self.assertEqual(0, len(mail.outbox))
        self.assertContains(
            response,
            "Nie skonfigurowano adresu odbiorcy. Wiadomość nie została wysłana.",
        )

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        CONTACT_RECIPIENTS=["kontakt@example.com"],
    )
    def test_contact_form_uses_configured_recipient(self):
        response = self.client.post(
            reverse("members:contact"),
            {
                "name": "Anna Nowak",
                "email": "anna@example.com",
                "message": "Wiadomosc testowa.",
            },
            follow=True,
        )

        self.assertEqual(200, response.status_code)
        self.assertEqual(1, len(mail.outbox))
        self.assertEqual(["kontakt@example.com"], mail.outbox[0].to)

    @override_settings(CONTACT_RECIPIENTS=["kontakt@example.com"])
    @patch("members.views.send_mail", side_effect=OSError)
    def test_contact_form_handles_email_backend_failure(self, _send_mail):
        response = self.client.post(
            reverse("members:contact"),
            {
                "name": "Anna Nowak",
                "email": "anna@example.com",
                "message": "Wiadomosc testowa.",
            },
            follow=True,
        )

        self.assertEqual(200, response.status_code)
        self.assertContains(
            response,
            "Wiadomość nie mogła zostać wysłana. Spróbuj ponownie później.",
        )
