import functools
import re

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from .. import mail
from ..models import users

bp = Blueprint("auth", __name__, url_prefix="/auth")

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD = 8


@bp.before_app_request
def load_logged_in_user():
    """Put the logged-in person (or None) in g.user for every request."""
    user_id = session.get("user_id")
    g.user = users.get_by_id(user_id) if user_id else None


def login_required(view):
    """Send people who are not logged in to the login page."""

    @functools.wraps(view)
    def wrapped(**kwargs):
        if g.user is None:
            flash("Влезте в профила си, за да продължите.")
            return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
        return view(**kwargs)

    return wrapped


def verified_required(view):
    """Only people with a confirmed email may continue."""

    @functools.wraps(view)
    @login_required
    def wrapped(**kwargs):
        if not g.user["email_verified"]:
            flash("Първо потвърдете имейла си с кода, който ви изпратихме.")
            return redirect(url_for("auth.verify"))
        return view(**kwargs)

    return wrapped


def staff_required(view):
    """Only staff of a service may continue."""

    @functools.wraps(view)
    @login_required
    def wrapped(**kwargs):
        if g.user["role"] != "staff":
            flash("Тази страница е само за служители на общината и службите.")
            return redirect(url_for("home.index"))
        return view(**kwargs)

    return wrapped


def _safe_next(target):
    """Only allow going back to a page of this site."""
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return url_for("home.index")


def _send_code(user, code):
    """Send the code; in demo mode also show it on screen."""
    mail.send_code(user["email"], user["name"], code)
    if not mail.can_send() or current_app.config.get("SHOW_CODES"):
        flash(f"Демо режим: вашият код е {code}")


@bp.route("/register", methods=("GET", "POST"))
def register():
    """Create a new resident account."""
    if request.method == "GET":
        # After a refused try, show the name and email again (not the password).
        typed = session.pop("register_form", {})
        return render_template("auth/register.html", typed=typed)
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")
    session["register_form"] = {"name": name, "email": email}
    if not name or not EMAIL_PATTERN.match(email):
        flash("Попълнете име и истински имейл адрес.")
        return redirect(url_for("auth.register"))
    if len(password) < MIN_PASSWORD:
        flash(f"Паролата трябва да е поне {MIN_PASSWORD} знака.")
        return redirect(url_for("auth.register"))
    user_id = users.create(name, email, password)
    if user_id is None:
        flash("Вече има профил с този имейл. Влезте в него.")
        return redirect(url_for("auth.login"))
    session.clear()
    session["user_id"] = user_id
    user = users.get_by_id(user_id)
    _send_code(user, user["verify_code"])
    return redirect(url_for("auth.verify"))


@bp.route("/login", methods=("GET", "POST"))
def login():
    """Log in with email and password."""
    if request.method == "GET":
        return render_template("auth/login.html", next=request.args.get("next", ""))
    user = users.check_login(
        request.form.get("email", "").strip(), request.form.get("password", "")
    )
    if user is None:
        flash("Грешен имейл или парола.")
        return redirect(url_for("auth.login"))
    session.clear()
    session["user_id"] = user["id"]
    flash(f"Здравейте, {user['name']}!")
    if user["role"] == "staff":
        return redirect(url_for("staff.index"))
    return redirect(_safe_next(request.form.get("next")))


@bp.route("/logout", methods=("POST",))
def logout():
    """Log out and go to the home page."""
    session.clear()
    flash("Излязохте от профила си.")
    return redirect(url_for("home.index"))


@bp.route("/verify", methods=("GET", "POST"))
@login_required
def verify():
    """Confirm the email with the 6-digit code."""
    if g.user["email_verified"]:
        return redirect(url_for("home.index"))
    if request.method == "GET":
        return render_template("auth/verify.html")
    if users.confirm_email(g.user["id"], request.form.get("code", "")):
        flash("Имейлът е потвърден. Вече можете да подавате сигнали.")
        return redirect(url_for("reports.new"))
    flash("Кодът не е верен. Опитайте пак.")
    return redirect(url_for("auth.verify"))


@bp.route("/verify/resend", methods=("POST",))
@login_required
def resend():
    """Send a new confirmation code."""
    if not g.user["email_verified"]:
        _send_code(g.user, users.reset_code(g.user["id"]))
        flash("Изпратихме нов код.")
    return redirect(url_for("auth.verify"))
