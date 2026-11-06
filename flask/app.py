from flask import Flask, render_template, request, redirect, session, url_for
from functools import wraps
import re
import os
import smtplib
from email.message import EmailMessage
import psycopg2
from psycopg2.extras import RealDictCursor

app = Flask(__name__)
app.secret_key = "stok"

USERNAME = "admin"
PASSWORD = "password"

# Mailoplysninger hentes fra terminalen, så adgangskoden ikke står i koden.
MAIL_ADRESSE = os.environ.get("MAIL_ADRESSE")
MAIL_KODE = os.environ.get("MAIL_KODE")

# Databaseoplysninger hentes fra terminalen
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_NAVN = os.environ.get("DB_NAVN", "smartstok")
DB_BRUGER = os.environ.get("DB_BRUGER", "postgres")
DB_KODE = os.environ.get("DB_KODE")

# Henter data fra databasen
def hent_data(sql):
    forbindelse = psycopg2.connect(host=DB_HOST, dbname=DB_NAVN, user=DB_BRUGER, password=DB_KODE)
    cursor = forbindelse.cursor(cursor_factory=RealDictCursor)
    cursor.execute(sql)
    data = cursor.fetchall()
    forbindelse.close()
    return data

#Sender en mail via Gmail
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

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        if username == USERNAME and password == PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("base"))
        else:
            return render_template("login.html", error="Forkert brugernavn eller adgangskode")
    return render_template("login.html")

@app.route("/base")
@login_required
def base():
    batteri = hent_data("SELECT * FROM battery_status ORDER BY tidspunkt DESC LIMIT 1")
    sensorer = hent_data("SELECT * FROM sensor_data ORDER BY tidspunkt DESC LIMIT 10")
    enheder = hent_data("SELECT DISTINCT ON (enhed) * FROM device_status ORDER BY enhed, tidspunkt DESC")
    sos = hent_data("SELECT * FROM sos_events ORDER BY tidspunkt DESC LIMIT 5")
    fejl = hent_data("SELECT * FROM error_logs WHERE loest = FALSE")
    return render_template("base.html", batteri=batteri, sensorer=sensorer, enheder=enheder, sos=sos, fejl=fejl)

@app.route("/batteri")
@login_required
def batteri():
    data = hent_data("SELECT * FROM battery_status ORDER BY tidspunkt DESC")
    return render_template("batteri.html", data=data)

@app.route("/sensorer")
@login_required
def sensorer():
    data = hent_data("SELECT * FROM sensor_data ORDER BY tidspunkt DESC")
    return render_template("sensorer.html", data=data)

@app.route("/enheder")
@login_required
def enheder():
    data = hent_data("SELECT * FROM device_status")
    return render_template("enheder.html", data=data)

@app.route("/sos-historik")
@login_required
def SOS_historik():
    data = hent_data("SELECT * FROM sos_events ORDER BY tidspunkt DESC")
    return render_template("sos_historik.html", data=data)

@app.route("/fejllog")
@login_required
def fejllog():
    data = hent_data("SELECT * FROM error_logs ORDER BY tidspunkt DESC")
    return render_template("fejllog.html", data=data)

@app.route("/vedligeholdelse")
@login_required
def vedligeholdelse():
    return render_template("vedligeholdelse.html")

@app.route("/indstillinger")
@login_required
def indstillinger():
    return render_template("indstillinger.html")

@app.route("/support", methods=["GET", "POST"])
@login_required
def support():
    if request.method == "POST":
        email = request.form.get("email")
        emne = request.form.get("emne")
        besked = request.form.get("besked")
        email_monster = r"[^@]+@[^@]+\.[^@]+"

        if not re.match(email_monster, email):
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

@app.route("/logud")
def logud():
    session.clear()
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", ssl_context="adhoc")    

    
