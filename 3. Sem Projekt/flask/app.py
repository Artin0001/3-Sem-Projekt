from flask import Flask, render_template, request, redirect, session, url_for

app = Flask(__name__)
app.secret_key = "stock"

USERNAME = "admin"
PASSWORD = "password"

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
def base():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    return render_template("base.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/logud")
def logud():

    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
    

    
