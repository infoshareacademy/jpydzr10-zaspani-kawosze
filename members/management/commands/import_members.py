import hashlib
import json

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils.translation import gettext_lazy as _

from members.models import GymMember


def normalize_membership_card(value):
    raw_value = str(value).strip().upper()
    if len(raw_value) == 6 and all(character in "0123456789ABCDEF" for character in raw_value):
        return raw_value
    return hashlib.sha256(raw_value.encode("utf-8")).hexdigest()[:6].upper()


class Command(BaseCommand):
    help = _("Importuje klubowiczow z lokalnego pliku members.json do bazy Django.")

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            default=settings.BASE_DIR / "members.json",
            help=_("Sciezka do pliku JSON z klubowiczami."),
        )

    def handle(self, *args, **options):
        file_path = options["file"]

        try:
            with open(file_path, encoding="utf-8") as json_file:
                members_data = json.load(json_file)
        except FileNotFoundError as exc:
            raise CommandError(_("Nie znaleziono pliku: %(file_path)s") % {"file_path": file_path}) from exc
        except json.JSONDecodeError as exc:
            raise CommandError(_("Niepoprawny JSON w pliku: %(file_path)s") % {"file_path": file_path}) from exc

        created_count = 0
        updated_count = 0

        for member_data in members_data:
            source_card = member_data.get("membership_card")

            if not source_card:
                self.stdout.write(
                    self.style.WARNING(_("Pominieto rekord bez numeru karty."))
                )
                continue

            membership_card = normalize_membership_card(source_card)

            _member, created = GymMember.objects.update_or_create(
                membership_card=membership_card,
                defaults={
                    "name": member_data.get("name", ""),
                    "surname": member_data.get("surname", ""),
                    "tel_no": member_data.get("tel_no", ""),
                },
            )

            if created:
                created_count += 1
            else:
                updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                _(
                    "Import zakonczony. Dodano: %(created_count)s, "
                    "zaktualizowano: %(updated_count)s."
                )
                % {
                    "created_count": created_count,
                    "updated_count": updated_count,
                }
            )
        )
