from django.conf import settings
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.forms import AuthenticationForm
from django.db import IntegrityError
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from pip._internal import req

from members.forms import GymMemberForm, MemberRegistrationForm
from members.models import GymMember, PriceItem, ScheduleEntry

from django.core.mail import send_mail
from django.contrib import messages
from .forms import ContactForm

from pathlib import Path


superuser_required = user_passes_test(
    lambda user: user.is_superuser,
    login_url="/admin/login/",
)

def home(request: HttpRequest) -> HttpResponse:
    return render(request, "home.html")


def logout_user(request: HttpRequest) -> HttpResponse:
    logout(request)
    return redirect("members:home")


def admin_login_or_register(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        if request.user.is_superuser:
            return redirect("/admin/")
        return redirect("members:home")

    next_url = request.GET.get("next") or request.POST.get("next") or "members:home"
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = "members:home"

    is_register = request.GET.get("register") == "1" or request.POST.get("mode") == "register"

    if request.method == "POST" and is_register:
        register_form = MemberRegistrationForm(request.POST)
        login_form = AuthenticationForm(request=request)

        if register_form.is_valid():
            user = register_form.save()
            try:
                GymMember.objects.create(
                    user=user,
                    name=user.username,
                    surname="-",
                    tel_no="",
                    membership_card=user.username,
                )
            except IntegrityError:
                GymMember.objects.create(
                    user=user,
                    name=user.username,
                    surname="-",
                    tel_no="",
                    membership_card=f"user-{user.pk}",
                )

            login(request, user)
            return redirect(next_url)
    elif request.method == "POST":
        login_form = AuthenticationForm(request=request, data=request.POST)
        register_form = MemberRegistrationForm()

        if login_form.is_valid():
            user = login_form.get_user()
            login(request, user)
            if user.is_superuser:
                return redirect("/admin/")
            return redirect(next_url)
    else:
        login_form = AuthenticationForm(request=request)
        register_form = MemberRegistrationForm()

    return render(
        request,
        "admin/login.html",
        {
            "form": register_form if is_register else login_form,
            "login_form": login_form,
            "register_form": register_form,
            "is_register": is_register,
            "next": next_url,
            "site_header": "Rejestracja" if is_register else "Logowanie",
            "title": "Rejestracja" if is_register else "Logowanie",
        },
    )


def faq(request: HttpRequest) -> HttpResponse:
    faq_path = settings.BASE_DIR / "Faq.txt"
    questions = _read_text_lines(faq_path)

    return render(
        request,
        "faq.html",
        {"questions": questions},
    )


def contact(request):

    if request.method == "POST":
        form = ContactForm(request.POST)

        if form.is_valid():

            name = form.cleaned_data["name"]
            email = form.cleaned_data["email"]
            message = form.cleaned_data["message"]

            send_mail(
                subject=f"Wiadomosc od {name}",
                message=f"Email: {email}\n\n{message}",
                from_email=None,
                recipient_list=["twojmail@gmail.com"],
            )

            messages.success(request, "Wiadomosc zostala wyslana!")

    else:
        form = ContactForm()

    return render(request, "contact.html", {
        "form": form
    })


def price_list(request: HttpRequest) -> HttpResponse:
    prices = PriceItem.objects.all()

    return render(
        request,
        "price_list.html",
        {"prices": prices},
    )


def schedule(request: HttpRequest) -> HttpResponse:
    entries = ScheduleEntry.objects.all()

    return render(
        request,
        "schedule.html",
        {"entries": entries},
    )


@superuser_required
def member_list(request: HttpRequest) -> HttpResponse:
    members = GymMember.objects.all().order_by("surname", "name")
    return render(
        request,
        "members/member_list.html",
        {"members": members},
    )


@superuser_required
def member_create(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = GymMemberForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Klubowicz zostal pomyslnie dodany.")
            return redirect("members:list")
    else:
        form = GymMemberForm()

    return render(
        request,
        "members/member_form.html",
        {
            "form": form,
            "page_title": "Dodaj klubowicza",
            "button_label": "Zapisz",
        },
    )


@superuser_required
def member_update(request: HttpRequest, member_id: int) -> HttpResponse:
    member = get_object_or_404(GymMember, pk=member_id)

    if request.method == "POST":
        form = GymMemberForm(request.POST, instance=member)
        if form.is_valid():
            form.save()
            messages.success(request, "Dane klubowicza zostaly pomyslnie zaktualizowane.")
            return redirect("members:list")
    else:
        form = GymMemberForm(instance=member)

    return render(
        request,
        "members/member_form.html",
        {
            "form": form,
            "page_title": "Edytuj klubowicza",
            "button_label": "Zapisz zmiany",
        },
    )


@superuser_required
def member_delete(request: HttpRequest, member_id: int) -> HttpResponse:
    member = get_object_or_404(GymMember, pk=member_id)

    if request.method == "POST":
        member.delete()
        messages.success(request, "Klubowicz zostal pomyslnie usuniety.")
        return redirect("members:list")

    return render(
        request,
        "members/member_confirm_delete.html",
        {"member": member},
    )


def _read_text_lines(file_path):
    if not file_path.exists():
        return []

    return [
        line.strip()
        for line in file_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

def index(request):
    message = _()
    return render(request, "core/home.html", {"message": message})