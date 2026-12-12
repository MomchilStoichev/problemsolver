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
from markupsafe import Markup

from .. import uploads
from ..models import catalog, reports, router, votes
from .auth import login_required

bp = Blueprint("reports", __name__, url_prefix="/reports")

MAX_DESCRIPTION = 1000

# Protection against fake and spam signals.
MAX_PER_DAY = 5
MIN_SECONDS_BETWEEN = 120
MAX_REJECTED = 3  # after this many fake reports the person cannot report anymore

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


GROUP_TITLES = {"waiting": "Чакат", "accepted": "Приети", "resolved": "Решени"}


def _group(rows, by):
    """Split reports into [(title, rows)], in a fixed order, without empty groups."""
    if by == "neighborhood":
        keys = [*catalog.NEIGHBORHOODS, None]
        titles = {name: name for name in catalog.NEIGHBORHOODS} | {None: "Без квартал"}
    else:
        keys = list(GROUP_TITLES)
        titles = GROUP_TITLES
    groups = []
    for key in keys:
        members = [row for row in rows if row[by] == key]
        if members:
            groups.append((titles[key], members))
    return groups


@bp.route("/")
def index():
    """All reports, with filters, grouped by status or by neighbourhood."""
    filters = _list_filters()
    order = "votes" if request.args.get("order") == "votes" else "newest"
    group = "neighborhood" if request.args.get("group") == "neighborhood" else "status"
    rows = reports.get_all(filters, order=order)
    return render_template(
        "reports/index.html",
        reports=rows,
        groups=_group(rows, group),
        filters=filters,
        order=order,
        group=group,
        neighborhoods=catalog.NEIGHBORHOODS,
    )


@bp.route("/new")
@login_required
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


def _spam_problem(user_id):
    """Return why this person may not report right now, or None."""
    if reports.count_rejected_by_user(user_id) >= MAX_REJECTED:
        return (
            "Няколко ваши сигнала бяха отхвърлени като неверни, затова профилът"
            " не може да подава нови сигнали. Свържете се с общината."
        )
    seconds = reports.seconds_since_last(user_id)
    if seconds is not None and seconds < MIN_SECONDS_BETWEEN:
        return "Изчакайте 2 минути между два сигнала."
    if reports.count_recent_by_user(user_id) >= MAX_PER_DAY:
        return f"Може да подадете най-много {MAX_PER_DAY} сигнала на ден."
    return None


@bp.route("/new", methods=("POST",))
@login_required
def create():
    """Save a new report from the form."""
    form = request.form
    category = form.get("category", "")
    description = form.get("description", "").strip()[:MAX_DESCRIPTION]
    if category not in catalog.CATEGORIES:
        # No type chosen: the routing bot picks it from the description.
        guessed = router.guess(description)
        category = guessed["category"] if guessed else category
    address = form.get("address", "").strip()
    neighborhood = form.get("neighborhood", "")
    lat = _number(form.get("lat"), *LAT_RANGE)
    lng = _number(form.get("lng"), *LNG_RANGE)
    has_point = lat is not None and lng is not None
    back = redirect(url_for("reports.new", category=category))
    if form.get("website"):  # hidden field: only bots fill it in
        return back
    problem = _spam_problem(g.user["id"])
    if problem:
        flash(problem)
        return back
    if has_point and category in catalog.CATEGORIES:
        same = reports.find_nearby_open(category, lat, lng)
        if same:
            link = url_for("reports.detail", report_id=same["id"])
            flash(
                Markup(
                    "Вече има такъв сигнал наблизо. Вместо нов, натиснете"
                    f' „И мен ме засяга“ на <a href="{link}">'
                    f"сигнал №{same['id']}</a>."
                )
            )
            return back
    if not address and has_point:
        address = "Точка на картата"
    if category not in catalog.CATEGORIES or not description or not address:
        flash("Изберете вид на проблема, място (адрес или „Къде съм“) и описание.")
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
        lat,
        lng,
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
    own = g.user is not None and report["user_id"] == g.user["id"]
    staff = g.user is not None and g.user["role"] == "staff"
    # Staff change the status only of their own service (the municipality: all).
    can_manage = staff and g.user["service"] in ("obshtina", report["service"])
    return render_template(
        "reports/detail.html",
        report=report,
        voted=voted,
        own=own,
        staff=staff,
        can_manage=can_manage,
    )


@bp.route("/<int:report_id>/vote", methods=("POST",))
@login_required
def vote(report_id):
    """Add a "this affects me too" vote."""
    report = reports.get_by_id(report_id)
    if report is None:
        abort(404)
    if report["user_id"] == g.user["id"]:
        flash("Това е ваш сигнал, затова не може да гласувате за него.")
    elif g.user["role"] == "staff":
        flash("Служителите не гласуват за сигнали.")
    elif votes.add(report_id, g.user["id"]):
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


@bp.route("/route.json")
def route_guess():
    """The routing bot for the report form: which type and service fit this text."""
    return jsonify(router.guess(request.args.get("text", "")[:MAX_DESCRIPTION]))


@bp.route("/points.json")
def points():
    """Every report with a map point, for the map's JavaScript."""
    return jsonify(reports.map_points())


@bp.route("/photo/<name>")
def photo(name):
    """Show an uploaded photo."""
    return send_from_directory(uploads.folder(), name)
