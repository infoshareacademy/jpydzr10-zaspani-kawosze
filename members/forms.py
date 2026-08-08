from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils.translation import gettext_lazy as _

from members.models import GymMember


class GymMemberForm(forms.ModelForm):
    class Meta:
        model = GymMember
        fields = ["name", "surname", "tel_no"]
        labels = {
            "name": _("Imię"),
            "surname": _("Nazwisko"),
            "tel_no": _("Numer telefonu"),
        }


class AccountDetailsForm(forms.ModelForm):
    class Meta:
        model = GymMember
        fields = ["name", "surname", "tel_no", "notification_method"]
        labels = {
            "name": _("Imię"),
            "surname": _("Nazwisko"),
            "tel_no": _("Numer telefonu"),
            "notification_method": _(
                "Czy chcesz otrzymywać informacje o zajęciach, płatnościach "
                "i odnowieniach?"
            ),
        }


class ContactForm(forms.Form):
    name = forms.CharField(label=_("Imię i nazwisko"), max_length=100)
    email = forms.EmailField(label=_("Adres e-mail"))
    message = forms.CharField(
        label=_("Wiadomość"),
        max_length=5000,
        widget=forms.Textarea,
    )


class MemberRegistrationForm(UserCreationForm):
    username = forms.CharField(label=_("Login"))
    password1 = forms.CharField(label=_("Hasło"), widget=forms.PasswordInput)
    password2 = forms.CharField(
        label=_("Powtórz hasło"),
        widget=forms.PasswordInput,
    )
