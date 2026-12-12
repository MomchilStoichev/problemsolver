import functools

from flask import (
    Blueprint,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from ..models import users

bp = Blueprint("auth", __name__, url_prefix="/auth")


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
            session["next"] = request.full_path.rstrip("?")  # come back here after
            return redirect(url_for("auth.login", next=session["next"]))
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


MIN_PASSWORD = 8


def _password_problem(password, again):
    """Return what is wrong with a new password, or None if it is fine."""
    if len(password) < MIN_PASSWORD:
        return f"Паролата трябва да е поне {MIN_PASSWORD} знака."
    if password != again:
        return "Паролите не съвпадат. Напишете една и съща парола два пъти."
    return None


def _log_in(user):
    """Start the session for this person and go where they wanted to be."""
    target = session.get("next")
    session.clear()
    session["user_id"] = user["id"]
    flash(f"Здравейте, {user['name']}!")
    if user["role"] == "staff":
        return redirect(url_for("staff.index"))
    return redirect(_safe_next(target))


@bp.route("/register", methods=("GET", "POST"))
def register():
    """Create a resident account: name, surname, phone, email and password."""
    if request.method == "GET":
        # After a refused try, show what was typed again (never the password).
        typed = session.pop("register_form", {})
        return render_template("auth/register.html", typed=typed)
    form = {
        key: request.form.get(key, "").strip()
        for key in ("first_name", "last_name", "phone", "email")
    }
    password = request.form.get("password", "")
    session["register_form"] = form
    if not all(form.values()) or not password or not request.form.get("password2"):
        flash("Попълнете всички полета: име, фамилия, телефон, имейл и парола.")
        return redirect(url_for("auth.register"))
    phone = users.normalize_phone(form["phone"])
    if phone is None:
        flash("Въведете български мобилен номер, например 0888 123 456.")
        return redirect(url_for("auth.register"))
    email = users.normalize_email(form["email"])
    if email is None:
        flash("Въведете истински имейл адрес.")
        return redirect(url_for("auth.register"))
    problem = _password_problem(password, request.form.get("password2", ""))
    if problem:
        flash(problem)
        return redirect(url_for("auth.register"))
    name = f"{form['first_name']} {form['last_name']}"
    user_id = users.create(name, phone, email, password)
    if user_id is None:
        flash("Вече има профил с този имейл или телефон. Влезте в него.")
        return redirect(url_for("auth.register"))
    session.pop("register_form", None)
    return _log_in(users.get_by_id(user_id))


@bp.route("/login", methods=("GET", "POST"))
def login():
    """Log in with email or phone and password."""
    if request.method == "GET":
        if request.args.get("next"):
            session["next"] = request.args["next"]
        return render_template("auth/login.html")
    user = users.check_login(
        request.form.get("login", ""), request.form.get("password", "")
    )
    if user is None:
        flash("Грешен имейл, телефон или парола.")
        return redirect(url_for("auth.login"))
    return _log_in(user)


@bp.route("/logout", methods=("POST",))
def logout():
    """Log out and go to the home page."""
    session.clear()
    flash("Излязохте от профила си.")
    return redirect(url_for("home.index"))
