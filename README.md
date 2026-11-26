Smart Stok

Smart Stok er en prototype af en intelligent hjælpestok til personer med nedsat syn eller blindhed. Stokken registrerer forhindringer og niveauforskelle, advarer brugeren med vibration og lyd og kan sende en SOS med GPS-position til en pårørende.

Dette repository indeholder servicehjemmesiden (Flask), databasen (PostgreSQL) og koden til ESP32-enhederne (MicroPython).

Lavet af Artin, Batul, Makhtal og Zarah, 3. semester IT-teknolog.

Indhold:
* Funktioner
* Mappestruktur
* Installation
* Start hjemmesiden
* API
* Tests
* Sikkerhed
* Funktioner

Servicehjemmesiden bruges til kontrol og vedligeholdelse af stokken. Den har følgende faner:

Fane	Beskrivelse
* Dashboard:	Overblik over batteri, enheder, forhindringer, SOS og seneste hændelser. Opdateres automatisk hvert 15. sekund.
* Batteri:	Batteriniveau, spænding, status og graf over de sidste 24 timer.
* Sensorer:	Seneste målinger fra HC-SR04 (forhindringer) og VL53L0X (niveauforskelle).
* Enheder:	Status for de fire ESP32-enheder og historik over statusændringer.
* SOS-historik:	Alle SOS-hændelser med link til GPS-positionen på Google Maps.
* Fejllog:	Fejl pr. komponent (GROUP BY), komponenter der kræver eftersyn (HAVING) og knap til at markere fejl som løst (stored procedure).
* Vedligeholdelse:	Testknapper til stokken og en log over vedligeholdelse.
* Support:	Formular, der sender en mail til support.
* Indstillinger:	Advarselsafstand, pårørende, støttefod og skift af adgangskode.
Mappestruktur:
3-Sem-Projekt/
├── .github/workflows/tests.yml   GitHub Actions: kører pytest ved hver pull request
├── database/
│   ├── schema.sql                Tabeller og stored procedure
│   └── testdata.sql              Testdata
├── esp32/                        MicroPython-kode til ESP32-enhederne
├── flask/
│   ├── app.py                    Flask-applikationen (routes, API og database)
│   ├── test_app.py               pytest-tests
│   ├── templates/                HTML-sider (Jinja)
│   └── static/                   CSS-filer
├── requirements.txt              Python-pakker
└── .env                          Adgangskoder og nøgler (ligger ikke på GitHub)
Installation
1. Python-pakker

Projektet bruger Python 3.14. Installer pakkerne:

py -3.14 -m pip install -r requirements.txt
2. Database

Opret en PostgreSQL-database, der hedder smartstok, og kør de to SQL-filer i psql:

\c smartstok
\i database/schema.sql
\i database/testdata.sql
3. .env-fil

Lav en fil, der hedder .env, i projektmappen. Den skal indeholde:

DB_HOST=localhost
DB_NAVN=smartstok
DB_BRUGER=postgres
DB_KODE=

MAIL_ADRESSE=
MAIL_KODE=

ADMIN_BRUGER=
ADMIN_HASH=''
SECRET_KEY=
API_TOKEN=
MAIL_KODE er en app-adgangskode fra Google, ikke den almindelige adgangskode.
ADMIN_HASH laves med:
py -3.14 -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('din_kode'))"
SECRET_KEY og API_TOKEN laves med:
py -3.14 -c "import secrets; print(secrets.token_hex(32))"

.env står i .gitignore og må aldrig komme på GitHub.

Start hjemmesiden
python flask/app.py

Åbn derefter https://localhost:5000 i browseren. Browseren viser en advarsel om certifikatet, fordi HTTPS kører med et selvsigneret certifikat. Vælg "Avanceret" og "Fortsæt".

Log ind med brugernavnet og adgangskoden fra .env.

API
POST /api/sos

Bruges af stokken til at sende en SOS med GPS-position. Serveren gemmer hændelsen i sos_events og sender en mail til den pårørende fra Indstillinger.

Forespørgslen skal have et bearer token i headeren:

Authorization: Bearer <API_TOKEN>

Eksempel med PowerShell:

Invoke-RestMethod -Uri https://localhost:5000/api/sos -Method Post -Headers @{Authorization="Bearer <API_TOKEN>"} -ContentType "application/json" -Body '{"lat": 55.6833, "lon": 12.5713}' -SkipCertificateCheck
Statuskode	Betydning
201	SOS modtaget og gemt
400	lat eller lon mangler
401	Ugyldigt eller manglende token
Tests

Kør testene lokalt:

py -3.14 -m pytest flask

Testene kører også automatisk på GitHub ved hver pull request via GitHub Actions (.github/workflows/tests.yml).

Sikkerhed
Adgangskoder og nøgler ligger i .env og ikke i koden.
Admin-adgangskoden gemmes kun som hash (Werkzeug).
Nye adgangskoder skal have mindst 8 tegn, ét stort bogstav og ét tal (regex med lookahead).
Alle sider kræver login, undtagen API'et, som kræver bearer token.
SQL-forespørgsler bruger parametre (%s), så de er beskyttet mod SQL-injection.
Kun kendte kommandoer kan sendes til stokken fra Vedligeholdelse.
Hvis databasen ikke kan nås, vises en fejlside i stedet for tekniske detaljer.
Hjemmesiden kører over HTTPS.