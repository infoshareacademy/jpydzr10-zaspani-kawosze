from urllib.parse import urlsplit, urlunsplit

from django import template
from django.conf import settings
from django.utils.translation import gettext as _


register = template.Library()


@register.filter
def language_path(current_path, language_code):
    split_url = urlsplit(current_path or "/")
    path = split_url.path or "/"
    query = split_url.query
    language_codes = {code for code, _name in settings.LANGUAGES}
    default_language = settings.LANGUAGE_CODE.split("-")[0]

    path_parts = [part for part in path.split("/") if part]
    if path_parts and path_parts[0] in language_codes:
        path_parts = path_parts[1:]

    if language_code != default_language:
        path_parts.insert(0, language_code)

    translated_path = "/" + "/".join(path_parts)
    if path.endswith("/") or translated_path == "/":
        translated_path = translated_path.rstrip("/") + "/"

    return urlunsplit(("", "", translated_path, query, split_url.fragment))


@register.filter
def translate_schedule_value(value):
    schedule_value = (value or "").strip()
    translations = {
        "Sala treningowa": _("Sala treningowa"),
        "fitness": _("fitness"),
        "kawa": _("kawa"),
        "streching": _("streching"),
        "yoga": _("yoga"),
        "zdrowy kręgosłup": _("zdrowy kręgosłup"),
    }
    return translations.get(schedule_value, value)
