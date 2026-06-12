from django import forms
from django.contrib.auth.forms import UserCreationForm

from members.models import GymMember


class GymMemberForm(forms.ModelForm):
    class Meta:
        model = GymMember
        fields = ["name", "surname", "tel_no", "membership_card"]
        labels = {
            "name": "Imie",
            "surname": "Nazwisko",
            "tel_no": "Numer telefonu",
            "membership_card": "Numer karty czlonkowskiej",
        }

class ContactForm(forms.Form):
    name = forms.CharField(max_length=100)
    email = forms.EmailField()
    message = forms.CharField(widget=forms.Textarea)


class MemberRegistrationForm(UserCreationForm):
    username = forms.CharField(label="Login")
    password1 = forms.CharField(label="Haslo", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Powtorz haslo", widget=forms.PasswordInput)
