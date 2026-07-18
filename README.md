# Zaspani Kawosze - aplikacja Django

Projekt aplikacji webowej dla siłowni, przeniesiony z wcześniejszej wersji konsolowej na Django.

## Zakres aplikacji

- zarządzanie klubowiczami,
- dodawanie, edycja i usuwanie klubowiczów,
- lista klubowiczów,
- cennik z danych zapisanych w bazie,
- grafik zajęć z danych zapisanych w bazie,
- strony FAQ, kontakt i strona główna,
- panel administratora Django,
- raport klubowiczów w formacie PDF,
- import danych startowych z plików JSON i CSV.

## Modele danych

W aplikacji `members` znajdują się modele:

- `GymMember` - klubowicze,
- `PriceItem` - pozycje cennika,
- `ScheduleEntry` - wpisy grafiku według godzin i dni tygodnia.

Domyślnie projekt korzysta z bazy SQLite.

## Instalacja

1. Utwórz i aktywuj środowisko wirtualne.
2. Zainstaluj zależności:

```shell
pip install -r requirements.txt
```

3. Opcjonalnie skopiuj wartości z `.env.example` do zmiennych środowiskowych.
   Przy uruchomieniu lokalnym aplikacja utworzy ignorowany przez Git plik
   `.django-secret-key`, jeśli `DJANGO_SECRET_KEY` nie jest ustawiony.

4. Wykonaj migracje:

```shell
python manage.py migrate
```

5. Zaimportuj dane startowe:

```shell
python manage.py import_members
python manage.py import_price_list --clear
python manage.py import_schedule --clear
```

6. Uruchom serwer:

```shell
python manage.py runserver
```

Po zmianie plików `locale/*/django.po` przebuduj tłumaczenia:

```shell
python manage.py compilemessages --ignore=".venv/*"
```

Skompilowane katalogi językowe używane przez aplikację są również zapisane
w repozytorium.

## Główne adresy

- `/` - strona główna,
- `/members/` - lista klubowiczów,
- `/members/add/` - dodawanie klubowicza,
- `/cennik/` - cennik,
- `/grafik/` - grafik,
- `/faq/` - FAQ,
- `/kontakt/` - kontakt,
- `/admin/` - panel administratora.

## Panel administratora

Modele `GymMember`, `PriceItem` i `ScheduleEntry` są zarejestrowane w panelu administratora.

Aby utworzyć konto administratora:

```powershell
python manage.py createsuperuser
```

Raport PDF można pobrać z listy klubowiczów w panelu admina:

1. zaznacz wybranych klubowiczów,
2. wybierz akcję `Pobierz raport wybranych klubowiczow (PDF)`,
3. kliknij `Wykonaj`.

## Formularz kontaktowy i e-mail

Formularz wysyła wiadomość do adresów z `CONTACT_RECIPIENTS` oraz do aktywnych
superuserów, którzy mają uzupełniony adres e-mail. Jeśli nie ma żadnego odbiorcy,
wiadomość nie jest wysyłana, a jej zawartość nie trafia do logów.

Do prawdziwej wysyłki SMTP ustaw zmienne środowiskowe:

```shell
export EMAIL_HOST="smtp.example.com"
export EMAIL_PORT="587"
export EMAIL_HOST_USER="konto@example.com"
export EMAIL_HOST_PASSWORD="haslo-aplikacji"
export EMAIL_USE_TLS="true"
export DEFAULT_FROM_EMAIL="konto@example.com"
export CONTACT_RECIPIENTS="kontakt@example.com"
```

Bez `EMAIL_HOST` projekt używa backendu testowego, który nie wysyła wiadomości
i nie wypisuje danych formularza w konsoli.

## Testy i sprawdzenie

Podstawowe sprawdzenie projektu:

```powershell
python manage.py check
```

Uruchomienie testów:

```shell
python manage.py test
python -m unittest discover -s tests
```

Sprawdzenie, czy modele mają komplet migracji:

```shell
python manage.py makemigrations --check --dry-run
```

## Konfiguracja produkcyjna

Przed uruchomieniem poza komputerem lokalnym:

1. ustaw `DJANGO_DEBUG=false`,
2. ustaw losowy `DJANGO_SECRET_KEY`,
3. uzupełnij `DJANGO_ALLOWED_HOSTS` i `DJANGO_CSRF_TRUSTED_ORIGINS`,
4. skonfiguruj SMTP i `CONTACT_RECIPIENTS`,
5. sprawdź ustawienia poleceniem:

```shell
python manage.py check --deploy
```

## Starsza wersja konsolowa

W repozytorium nadal znajdują się pliki wcześniejszej wersji konsolowej, m.in. `menu.py`, `funkcje.py`, `members_storage.py` i `user.py`. Obecna wersja webowa korzysta z Django, modeli i bazy danych.
