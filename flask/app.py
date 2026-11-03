from flask import Flask, render_template, g, request, redirect, session, url_for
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
    return render_template("base.html")

@app.route("/batteri")
@login_required
def batteri():
    return render_template("batteri.html")

@app.route("/sensorer")
@login_required
def sensorer():
    return render_template("sensorer.html")

@app.route("/enheder")
@login_required
def enheder():
    return render_template("enheder.html")

@app.route("/sos-historik")
@login_required
def SOS_historik():
    return render_template("sos_historik.html")

@app.route("/fejllog")
@login_required
def fejllog():
    return render_template("fejllog.html")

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

    
