from flask import Flask, render_template, request, redirect, session, url_for, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps
from dotenv import load_dotenv
from datetime import datetime
import re
import os
import hmac
import smtplib
from email.message import EmailMessage
import psycopg2
from psycopg2.extras import RealDictCursor

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY")

ADMIN_BRUGER = os.environ.get("ADMIN_BRUGER")
ADMIN_HASH = os.environ.get("ADMIN_HASH")
# Grupper: (brugernavn)@(domæne).(endelse), f.eks. mor@eksempel.dk
email_monster = r"^([^@]+)@([^@]+)\.([^@]+)$"

def er_gyldig_email(email):
    return bool(re.match(email_monster, email))

# Mindst 8 tegn, ét stort bogstav og ét tal (lookahead)
adgangskode_monster = r"^(?=.*[A-Z])(?=.*\d).{8,}$"

def er_staerk_adgangskode(kode):
    return bool(re.match(adgangskode_monster, kode))

# Mailoplysninger hentes fra terminalen, så adgangskoden ikke står i koden.
MAIL_ADRESSE = os.environ.get("MAIL_ADRESSE")
MAIL_KODE = os.environ.get("MAIL_KODE")

# Databaseoplysninger hentes fra terminalen
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_NAVN = os.environ.get("DB_NAVN", "smartstok")
DB_BRUGER = os.environ.get("DB_BRUGER", "postgres")
DB_KODE = os.environ.get("DB_KODE")
API_TOKEN = os.environ.get("API_TOKEN")

# Henter data fra databasen. Værdier kan sendes med til %s i SQL'en.
def hent_data(sql, vaerdier=None):
    forbindelse = psycopg2.connect(host=DB_HOST, dbname=DB_NAVN, user=DB_BRUGER, password=DB_KODE)
    cursor = forbindelse.cursor(cursor_factory=RealDictCursor)
    cursor.execute(sql, vaerdier)
    data = cursor.fetchall()
    forbindelse.close()
    return data

# Gemmer data i databasen
def gem_data(sql, vaerdier):
    forbindelse = psycopg2.connect(host=DB_HOST, dbname=DB_NAVN, user=DB_BRUGER, password=DB_KODE)
    cursor = forbindelse.cursor()
    cursor.execute(sql, vaerdier)
    forbindelse.commit()
    forbindelse.close()

# Sender en kommando til stokken og skriver den i vedligeholdelsesloggen
def send_kommando(kommando):
    gem_data("INSERT INTO vedligehold (beskrivelse) VALUES (%s)", ["Kommando sendt: " + kommando])
    # Når MQTT er sat op på serveren, tilføjes én linje her, f.eks.:
    # mqtt_klient.publish("smartstok/kommando", kommando)

# Henter indstillinger. Bruger standardværdier, hvis intet er gemt endnu.
def hent_indstillinger():
    gemt = {"afstand": "100", "vibration": "Til", "buzzer": "Til", "styrke": "Mellem",
            "fold": "Til", "navn": "Mor", "email": "mor@eksempel.dk"}
    for raekke in hent_data("SELECT * FROM config_settings"):
        gemt[raekke["navn"]] = raekke["vaerdi"]
    return gemt

# Henter admin-hashet fra databasen, ellers fra .env
def hent_admin_hash():
    raekker = hent_data("SELECT vaerdi FROM config_settings WHERE navn = 'admin_hash'")
    if raekker:
        return raekker[0]["vaerdi"]
    return ADMIN_HASH

#  Sender en mail via Gmail
def send_mail(til, emne, tekst):
    mail = EmailMessage()
    mail["From"] = MAIL_ADRESSE
    mail["To"] = til
    mail["Subject"] = emne
    mail.set_content(tekst)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(MAIL_ADRESSE, MAIL_KODE)
        server.send_message(mail)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function

# Tjekker at forespørgslen har det rigtige bearer token
def har_gyldigt_token():
    header = request.headers.get("Authorization", "")
    return hmac.compare_digest(header, "Bearer " + API_TOKEN)

# Viser en pæn side i stedet for at crashe, hvis databasen ikke kan nås
@app.errorhandler(psycopg2.OperationalError)
def database_fejl(fejl):
    print(fejl)
    return render_template("fejl.html", besked="Databasen kan ikke nås lige nu. Prøv igen om lidt."), 503


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        if username == ADMIN_BRUGER and check_password_hash(hent_admin_hash(), password):
            session["logged_in"] = True
            return redirect(url_for("dashboard"))
        else:
            return render_template("login.html", error="Forkert brugernavn eller adgangskode")
    return render_template("login.html")

@app.route("/dashboard")
@login_required
def dashboard():
    batteri = hent_data("SELECT * FROM battery_status ORDER BY tidspunkt DESC LIMIT 1")
    afstand = hent_data("SELECT * FROM sensor_data WHERE sensor = 'HC-SR04' ORDER BY tidspunkt DESC, id DESC LIMIT 1")
    enheder = hent_data("SELECT DISTINCT ON (enhed) * FROM device_status ORDER BY enhed, tidspunkt DESC")
    sos = hent_data("SELECT COUNT(*) AS antal FROM sos_events WHERE tidspunkt > NOW() - INTERVAL '7 days'")

    # De 5 nyeste hændelser: SOS og uløste fejl samlet i én liste
    haendelser = hent_data("""
        SELECT tidspunkt, 'SOS aktiveret' AS tekst FROM sos_events
        UNION ALL
        SELECT tidspunkt, CONCAT(komponent, ': ', besked) FROM error_logs WHERE loest = FALSE
        ORDER BY tidspunkt DESC LIMIT 5
    """)

    # Tæller hvor mange enheder der er online
    online = 0
    for enhed in enheder:
        if enhed["online"]:
            online += 1

        # de 20 seneste målinger til grafen, ældeste først
        maalinger = hent_data("SELECT tidspunkt, afstand_cm FROM sensor_data WHERE sensor = 'HC-SR04' ORDER BY tidspunkt DESC LIMIT 20")
        maalinger.reverse()

        graf_tider = []
        graf_afstande = []
        for m in maalinger:
            graf_tider.append(m["tidspunkt"].strftime("%H:%M")) # Gemmer kun klokkeslættet, f.eks. "14:05"
            graf_afstande.append(m["afstand_cm"])

    return render_template("dashboard.html",
        opdateret=datetime.now().strftime("%H:%M:%S"),
        batteri=batteri[0] if batteri else None,
        afstand=afstand[0] if afstand else None,
        enheder=enheder,
        online=online,
        sos=sos[0]["antal"],
        haendelser=haendelser,
        graf_tider=graf_tider,
        graf_afstande=graf_afstande)

@app.route("/batteri")
@login_required
def batteri():
    # Den nyeste måling
    seneste = hent_data("SELECT * FROM battery_status ORDER BY tidspunkt DESC, id DESC LIMIT 1")[0]

    # Status ud fra batteriprocenten
    if seneste["procent"] >= 20:
        status, farve = "Normal", "grøn"
    elif seneste["procent"] >= 10:
        status, farve = "Lavt", "gul"
    else:
        status, farve = "Kritisk", "rød"

    # De 5 nyeste målinger til listen
    seneste_maalinger = hent_data("SELECT * FROM battery_status ORDER BY tidspunkt DESC, id DESC LIMIT 5")

    # Målinger fra de sidste 24 timer til grafen, ældste først
    maalinger = hent_data(
        "SELECT * FROM battery_status "
        "WHERE tidspunkt > NOW() - INTERVAL '24 hours' ORDER BY tidspunkt, id"
    )
    graf_tider = []
    graf_procent = []
    for m in maalinger:
        graf_tider.append(m["tidspunkt"].strftime("%H:%M"))
        graf_procent.append(m["procent"])

    return render_template("batteri.html", seneste=seneste, status=status, farve=farve,
                           seneste_maalinger=seneste_maalinger,
                           graf_tider=graf_tider, graf_procent=graf_procent)

@app.route("/sensorer")
@login_required
def sensorer():
    # Den nyeste måling fra hver sensor
    hc = hent_data("SELECT * FROM sensor_data WHERE sensor = 'HC-SR04' ORDER BY tidspunkt DESC, id DESC LIMIT 1")
    vl = hent_data("SELECT * FROM sensor_data WHERE sensor = 'VL53L0X' ORDER BY tidspunkt DESC, id DESC LIMIT 1")

    # Advarselsafstanden fra Indstillinger
    advarselsafstand = int(hent_indstillinger()["afstand"])

    # Hvor mange gange HC-SR04 har målt under advarselsafstanden i dag
    advarsler = hent_data(
        "SELECT COUNT(*) AS antal FROM sensor_data "
        "WHERE sensor = 'HC-SR04' AND afstand_cm < %s AND tidspunkt::date = CURRENT_DATE",
        [advarselsafstand]
    )

    # De 10 nyeste målinger fra begge sensorer
    maalinger = hent_data("SELECT * FROM sensor_data ORDER BY tidspunkt DESC, id DESC LIMIT 10")

    return render_template("sensorer.html",
        hc=hc[0] if hc else None,
        vl=vl[0] if vl else None,
        advarselsafstand=advarselsafstand,
        advarsler=advarsler[0]["antal"],
        maalinger=maalinger)

@app.route("/enheder")
@login_required
def enheder():
    # Den nyeste status for hver enhed
    alle_enheder = hent_data("SELECT DISTINCT ON (enhed) * FROM device_status ORDER BY enhed, tidspunkt DESC")

    # De 10 nyeste statusændringer
    historik = hent_data("SELECT * FROM device_status ORDER BY tidspunkt DESC, id DESC LIMIT 10")

    # Tæller hvor mange enheder der er online
    online = 0
    for enhed in alle_enheder:
        if enhed["online"]:
            online += 1

    return render_template("enheder.html", enheder=alle_enheder, historik=historik, online=online)

@app.route("/sos-historik")
@login_required
def sos_historik():
    # Alle SOS-hændelser, nyeste først
    alle_sos = hent_data("SELECT * FROM sos_events ORDER BY tidspunkt DESC, id DESC")

    # Antal SOS de sidste 7 dage
    sidste_7_dage = hent_data("SELECT COUNT(*) AS antal FROM sos_events WHERE tidspunkt > NOW() - INTERVAL '7 days'")

    return render_template("sos_historik.html",
        alle_sos=alle_sos,
        sidste_7_dage=sidste_7_dage[0]["antal"],
        paaroerende=hent_indstillinger())

@app.route("/fejllog")
@login_required
def fejllog():
    data = hent_data("SELECT * FROM error_logs ORDER BY tidspunkt DESC")

    # Antal fejl pr. komponent (GROUP BY)
    pr_komponent = hent_data("SELECT komponent, COUNT(*) AS antal FROM error_logs GROUP BY komponent ORDER BY antal DESC")

    # Kun komponenter med mere end 2 fejl (HAVING)
    eftersyn = hent_data("SELECT komponent FROM error_logs GROUP BY komponent HAVING COUNT(*) > 2")

    return render_template("fejllog.html", data=data, pr_komponent=pr_komponent, eftersyn=eftersyn)

# Markerer en fejl som løst ved at kalde stored procedure i databasen
@app.route("/marker-loest", methods=["POST"])
@login_required
def marker_loest():
    fejl_id = request.form.get("fejl_id")
    gem_data("CALL marker_fejl_loest(%s)", [fejl_id])
    return redirect("/fejllog")

@app.route("/vedligeholdelse", methods=["GET", "POST"])
@login_required
def vedligeholdelse():
    # Gemmer en ny note fra teknikeren
    if request.method == "POST":
        beskrivelse = request.form.get("beskrivelse")
        if beskrivelse:
            gem_data("INSERT INTO vedligehold (beskrivelse) VALUES (%s)", [beskrivelse])
        return redirect("/vedligeholdelse")

    log = hent_data("SELECT * FROM vedligehold ORDER BY tidspunkt DESC, id DESC LIMIT 15")
    return render_template("vedligeholdelse.html", log=log)

# Modtager et tryk på en af testknapperne
@app.route("/kommando", methods=["POST"])
@login_required
def kommando():
    navn = request.form.get("kommando")
    tilladte = ["Test vibration", "Test buzzer", "Fold støttefod ud", "Fold støttefod ind"]
    if navn in tilladte:
        send_kommando(navn)
    return redirect("/vedligeholdelse")

@app.route("/indstillinger", methods=["GET", "POST"])
@login_required
def indstillinger():
    if request.method == "POST":
        indstillinger = {
            "afstand": request.form.get("afstand"),
            "vibration": request.form.get("vibration"),
            "buzzer": request.form.get("buzzer"),
            "styrke": request.form.get("styrke"),
            "fold": request.form.get("fold"),
            "navn": request.form.get("navn"),
            "email": request.form.get("email"),
        }

        if not er_gyldig_email(indstillinger["email"]):
            return render_template("indstillinger.html", gemt=hent_indstillinger(), error="Skriv en gyldig e-mail")

        # Skift adgangskode, hvis feltet "ny" er udfyldt
        ny = request.form.get("ny")
        if ny:
            if not check_password_hash(hent_admin_hash(), request.form.get("nuvaerende")):
                return render_template("indstillinger.html", gemt=hent_indstillinger(), error="Den nuværende adgangskode er forkert")
            if ny != request.form.get("gentag"):
                return render_template("indstillinger.html", gemt=hent_indstillinger(), error="De nye adgangskoder er ikke ens")
            if not er_staerk_adgangskode(ny):
                return render_template("indstillinger.html", gemt=hent_indstillinger(), error="Mindst 8 tegn, ét stort bogstav og ét tal")
            indstillinger["admin_hash"] = generate_password_hash(ny)

        # Gemmer hver indstilling som en række i config_settings
        for navn, vaerdi in indstillinger.items():
            gem_data(
                "INSERT INTO config_settings (navn, vaerdi) VALUES (%s, %s) "
                "ON CONFLICT (navn) DO UPDATE SET vaerdi = EXCLUDED.vaerdi",
                (navn, vaerdi)
            )

        return render_template("indstillinger.html", gemt=hent_indstillinger(), success="Indstillingerne er gemt")

    return render_template("indstillinger.html", gemt=hent_indstillinger())
@app.route("/skift-adgangskode", methods=["GET", "POST"])
@login_required
def skift_adgangskode():
    if request.method == "POST":
        nuvaerende = request.form.get("nuvaerende")
        ny = request.form.get("ny")
        gentag = request.form.get("gentag")

        if not check_password_hash(hent_admin_hash(), nuvaerende):
            return render_template("skift_adgangskode.html", error="Den nuværende adgangskode er forkert")
        if ny != gentag:
            return render_template("skift_adgangskode.html", error="De nye adgangskoder er ikke ens")
        if not er_staerk_adgangskode(ny):
            return render_template("skift_adgangskode.html", error="Mindst 8 tegn, ét stort bogstav og ét tal")

        gem_data(
            "INSERT INTO config_settings (navn, vaerdi) VALUES (%s, %s) "
            "ON CONFLICT (navn) DO UPDATE SET vaerdi = EXCLUDED.vaerdi",
            ("admin_hash", generate_password_hash(ny))
        )
        return render_template("skift_adgangskode.html", success="Adgangskoden er ændret")

    return render_template("skift_adgangskode.html")

@app.route("/support", methods=["GET", "POST"])
@login_required
def support():
    if request.method == "POST":
        email = request.form.get("email")
        emne = request.form.get("emne")
        besked = request.form.get("besked")

        if not er_gyldig_email(email):
            return render_template("support.html", error="Skriv en gyldig e-mail")
        if not besked:
            return render_template("support.html", error="Skriv en besked")
        try:
            send_mail("arhu0001@stud.ek.dk", "Support: " + emne, "Fra: " + email + "\n\n" + besked)
        except Exception as fejl:
            print(fejl)
            return render_template("support.html", error="Beskeden kunne ikke sendes. Prøv igen senere")

        return render_template("support.html", success="Tak for din besked")
    return render_template("support.html")

@app.route("/mobil")
def mobil():
    steder = [
        {"navn": "Nørreport Station", "lat": 55.6833, "lon": 12.5713, "besked": "Du nærmer dig Nørreport Station"},
        {"navn": "Cykelsti", "lat": 55.6824, "lon": 12.5701, "besked": "Der er registreret en cykelsti i nærheden"},
        {"navn": "Vejkryds", "lat": 55.6842, "lon": 12.5698, "besked": "Du nærmer dig et vejkryds"},
    ]
    return render_template("mobil.html", steder=steder)

# Modtager SOS fra stokken, f.eks. {"lat": 55.68, "lon": 12.57}
@app.route("/api/sos", methods=["POST"])
def api_sos():
    if not har_gyldigt_token():
        return jsonify({"fejl": "Ugyldigt token"}), 401

    data = request.get_json(silent=True) or {}
    lat = data.get("lat")
    lon = data.get("lon")
    if lat is None or lon is None:
        return jsonify({"fejl": "lat og lon mangler"}), 400

    gem_data("INSERT INTO sos_events (lat, lon, status) VALUES (%s, %s, %s)", (lat, lon, "Modtaget"))

    # Sender mail til den pårørende fra Indstillinger
    kort = "https://maps.google.com/?q=" + str(lat) + "," + str(lon)
    try:
        send_mail(hent_indstillinger()["email"], "SOS fra Smart Stok", "Brugeren har brug for hjælp.\n\nPosition: " + kort)
    except Exception as fejl:
        print(fejl)

    return jsonify({"besked": "SOS modtaget"}), 201

@app.route("/logud")
def logud():
    session.clear()
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", ssl_context="adhoc")    