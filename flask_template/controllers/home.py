from datetime import UTC, datetime

from flask import Blueprint, render_template

from ..models import catalog, reports

bp = Blueprint("home", __name__)

MONTHS = [
    "яну",
    "фев",
    "мар",
    "апр",
    "май",
    "юни",
    "юли",
    "авг",
    "сеп",
    "окт",
    "ное",
    "дек",
]


@bp.app_context_processor
def inject_catalog():
    """Give every page the labels for categories, services, statuses and kinds."""
    return {
        "CATEGORIES": catalog.CATEGORIES,
        "SERVICES": catalog.SERVICES,
        "STATUSES": catalog.STATUSES,
        "KINDS": catalog.KINDS,
        "PHONES": catalog.PHONES,
    }


@bp.app_template_filter("bgdate")
def bgdate(value):
    """Show a date like "11 дек 2026, 14:05"."""
    if not value:
        return ""
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    # The database keeps times in UTC; show them in this computer's time zone.
    value = value.replace(tzinfo=UTC).astimezone()
    return f"{value.day} {MONTHS[value.month - 1]} {value.year}, {value:%H:%M}"


@bp.app_template_filter("decimal")
def decimal(value):
    """Show a number with one decimal and a Bulgarian comma: 9,1."""
    return f"{value:.1f}".replace(".", ",")


@bp.app_template_filter("days")
def days(value):
    """Show a number of days in words: "днес", "1 ден", "5 дни"."""
    if not value:
        return "днес"
    return "1 ден" if value == 1 else f"{value} дни"


@bp.route("/")
def index():
    """The home page: big buttons to report, numbers and the latest reports."""
    return render_template(
        "home/index.html",
        counts=reports.count_by_status(),
        latest=reports.get_all(limit=4),
        top=reports.get_all({"status": "waiting"}, order="votes", limit=3),
        urgent=catalog.categories_for("urgent"),
        inquiry=catalog.categories_for("inquiry"),
    )
