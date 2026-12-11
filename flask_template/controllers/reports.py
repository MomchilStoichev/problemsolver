from flask import (
    Blueprint,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)

from .. import uploads
from ..models import catalog, reports, votes
from .auth import login_required, verified_required

bp = Blueprint("reports", __name__, url_prefix="/reports")

MAX_DESCRIPTION = 1000

# Dobrich and the villages around it, so map points far away are refused.
LAT_RANGE = (43.40, 43.75)
LNG_RANGE = (27.60, 28.05)


def _number(value, low, high):
    """Turn form text into a number inside [low, high], or None."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if low <= number <= high else None


def _list_filters():
    """Read the list filters from the address (?status=waiting...)."""
    return {
        "kind": request.args.get("kind", ""),
        "category": request.args.get("category", ""),
        "status": request.args.get("status", ""),
        "neighborhood": request.args.get("neighborhood", ""),
    }


@bp.route("/")
def index():
    """All reports, with filters by kind, type, status and neighbourhood."""
    filters = _list_filters()
    order = "votes" if request.args.get("order") == "votes" else "newest"
    return render_template(
        "reports/index.html",
        reports=reports.get_all(filters, order=order),
        filters=filters,
        order=order,
        neighborhoods=catalog.NEIGHBORHOODS,
    )


@bp.route("/new")
@verified_required
def new():
    """The form for a new urgent signal or inquiry."""
    category = request.args.get("category", "")
    kind = request.args.get("kind", "")
    if category in catalog.CATEGORIES:
        kind = catalog.CATEGORIES[category]["kind"]
    if kind not in catalog.KINDS:
        kind = "urgent"
    return render_template(
        "reports/new.html",
        kind=kind,
        selected=category,
        choices=catalog.categories_for(kind),
        neighborhoods=catalog.NEIGHBORHOODS,
        center=catalog.CITY_CENTER,
    )


@bp.route("/new", methods=("POST",))
@verified_required
def create():
    """Save a new report from the form."""
    form = request.form
    category = form.get("category", "")
    description = form.get("description", "").strip()[:MAX_DESCRIPTION]
    address = form.get("address", "").strip()
    neighborhood = form.get("neighborhood", "")
    if category not in catalog.CATEGORIES or not description or not address:
        flash("Изберете вид на проблема и попълнете адрес и описание.")
        kind = catalog.CATEGORIES.get(category, {}).get("kind", "urgent")
        return redirect(url_for("reports.new", kind=kind, category=category))
    photo_file = request.files.get("photo")
    photo = uploads.save_photo(photo_file)
    if photo_file and photo_file.filename and photo is None:
        flash("Снимката не беше запазена: качете JPG, PNG, WEBP или GIF.")
    report_id = reports.create(
        g.user["id"],
        category,
        description,
        address,
        neighborhood if neighborhood in catalog.NEIGHBORHOODS else None,
        _number(form.get("lat"), *LAT_RANGE),
        _number(form.get("lng"), *LNG_RANGE),
        photo,
    )
    service = catalog.SERVICES[catalog.CATEGORIES[category]["service"]]
    flash(f"Благодарим! Сигналът е изпратен до {service}.")
    return redirect(url_for("reports.detail", report_id=report_id))


@bp.route("/<int:report_id>")
def detail(report_id):
    """One report with its photo, place on the map and status."""
    report = reports.get_by_id(report_id)
    if report is None:
        abort(404)
    voted = g.user is not None and votes.has_voted(report_id, g.user["id"])
    return render_template("reports/detail.html", report=report, voted=voted)


@bp.route("/<int:report_id>/vote", methods=("POST",))
@login_required
def vote(report_id):
    """Add a "this affects me too" vote."""
    if reports.get_by_id(report_id) is None:
        abort(404)
    if votes.add(report_id, g.user["id"]):
        flash("Отбелязахме, че и вас ви засяга.")
    return redirect(url_for("reports.detail", report_id=report_id))


@bp.route("/mine")
@login_required
def mine():
    """The logged-in person's own reports and their status."""
    return render_template(
        "reports/mine.html", reports=reports.get_by_user(g.user["id"])
    )


@bp.route("/map")
def map_view():
    """A map of Dobrich with every report on it."""
    return render_template("reports/map.html", center=catalog.CITY_CENTER)


@bp.route("/points.json")
def points():
    """Every report with a map point, for the map's JavaScript."""
    return jsonify(reports.map_points())


@bp.route("/photo/<name>")
def photo(name):
    """Show an uploaded photo."""
    return send_from_directory(uploads.folder(), name)
