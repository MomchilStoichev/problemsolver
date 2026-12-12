from flask import (
    Blueprint,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

from ..models import catalog, reports
from .auth import staff_required

bp = Blueprint("staff", __name__, url_prefix="/staff")

MAX_NOTE = 500


def _my_service():
    """The service whose reports this staff member sees. Municipality staff see
    everything (None)."""
    service = g.user["service"]
    return None if service == "obshtina" else service


@bp.route("/")
@staff_required
def index():
    """Staff page: the service's reports, most urgent first, with numbers."""
    service = _my_service()
    status = request.args.get("status", "open")
    filters = {"service": service}
    if status in catalog.STATUSES:
        filters["status"] = status
    rows = reports.get_all(filters, order="priority", include_rejected=True)
    if status == "open":
        rows = [row for row in rows if row["status"] in ("waiting", "accepted")]
    return render_template(
        "staff/index.html",
        reports=rows,
        status=status,
        service_name=catalog.SERVICES.get(g.user["service"], ""),
        counts=reports.count_by_status(service),
        by_category=reports.count_open_by("category", service),
        by_neighborhood=reports.count_open_by("neighborhood", service),
        avg_days=reports.average_days_to_resolve(service),
    )


@bp.route("/reports/<int:report_id>/status", methods=("POST",))
@staff_required
def set_status(report_id):
    """Change a report's status and leave a note for the resident."""
    report = reports.get_by_id(report_id)
    if report is None:
        abort(404)
    service = _my_service()
    if service and report["service"] != service:
        abort(403)
    status = request.form.get("status", "")
    if status not in catalog.STATUSES:
        flash("Изберете статус.")
        return redirect(url_for("staff.index"))
    note = request.form.get("note", "").strip()[:MAX_NOTE] or None
    reports.update_status(report_id, status, note)
    flash(f"Сигнал №{report_id} е отбелязан като „{catalog.STATUSES[status]}“.")
    back = request.form.get("back", "")
    if not back.startswith("/") or back.startswith("//"):
        back = url_for("staff.index")
    return redirect(back)
