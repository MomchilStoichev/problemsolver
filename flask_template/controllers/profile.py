"""My profile: a person's own data and their profile picture."""

from flask import (
    Blueprint,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)

from .. import uploads
from ..models import reports
from .auth import login_required

bp = Blueprint("profile", __name__, url_prefix="/profile")


@bp.app_context_processor
def inject_avatar():
    """Every page knows if the logged-in person has a profile picture."""
    has = bool(g.get("user")) and uploads.avatar_name(g.user["id"]) is not None
    return {"has_avatar": has}


@bp.route("/")
@login_required
def index():
    """Show the person's own data, their picture and how many reports they made."""
    mine = reports.get_by_user(g.user["id"])
    return render_template(
        "profile/index.html",
        report_count=len(mine),
        resolved_count=sum(1 for row in mine if row["status"] == "resolved"),
    )


@bp.route("/photo", methods=("POST",))
@login_required
def change_photo():
    """Save a new profile picture."""
    if uploads.save_avatar(g.user["id"], request.files.get("photo")):
        flash("Профилната снимка е сменена.")
    else:
        flash("Изберете снимка (JPG, PNG, GIF или WEBP).")
    return redirect(url_for("profile.index"))


@bp.route("/photo/<int:user_id>")
@login_required
def photo(user_id):
    """Send a person's profile picture."""
    name = uploads.avatar_name(user_id)
    if name is None:
        abort(404)
    response = send_from_directory(uploads.avatar_folder(), name)
    response.headers["Cache-Control"] = "no-cache"
    return response
