import math

from ..db import get_db
from .catalog import CATEGORIES

# Every report row comes with its author's name, its vote count and how many days
# it has been open.
_SELECT = """
    SELECT r.*, u.name AS author_name,
        (SELECT COUNT(*) FROM votes v WHERE v.report_id = r.id) AS votes,
        CAST(julianday('now') - julianday(r.created_at) AS INTEGER) AS days_open
    FROM reports r JOIN users u ON u.id = r.user_id
"""

# Filters a list can use, and the column each one checks.
_FILTERS = {
    "kind": "r.kind",
    "category": "r.category",
    "status": "r.status",
    "neighborhood": "r.neighborhood",
    "service": "r.service",
}

_ORDERS = {
    "newest": "r.created_at DESC, r.id DESC",
    "votes": "votes DESC, r.created_at DESC",
    # For staff: urgent first, then the most supported, then the oldest.
    "priority": "r.kind = 'urgent' DESC, votes DESC, r.created_at ASC",
}


def create(
    user_id,
    category,
    description,
    address,
    neighborhood=None,
    lat=None,
    lng=None,
    photo=None,
    created_at=None,
):
    """Save a new report. Kind and service come from the category.
    Return the new id, or None if the category is unknown."""
    info = CATEGORIES.get(category)
    if info is None:
        return None
    db = get_db()
    cursor = db.execute(
        "INSERT INTO reports (user_id, kind, category, service, description,"
        " address, neighborhood, lat, lng, photo, created_at, updated_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?,"
        " COALESCE(?, CURRENT_TIMESTAMP), COALESCE(?, CURRENT_TIMESTAMP))",
        (
            user_id,
            info["kind"],
            category,
            info["service"],
            description,
            address,
            neighborhood,
            lat,
            lng,
            photo,
            created_at,
            created_at,
        ),
    )
    db.commit()
    return cursor.lastrowid


def get_by_id(report_id):
    """Return one report (with author name, votes and days open), or None."""
    return get_db().execute(_SELECT + " WHERE r.id = ?", (report_id,)).fetchone()


def get_all(filters=None, order="newest", limit=None, include_rejected=False):
    """Return reports matching the filters, e.g. {"status": "waiting"}.
    Unknown filters and empty values are ignored. Rejected (fake) reports are
    left out unless include_rejected is True."""
    where, values = [], []
    if not include_rejected:
        where.append("r.status != 'rejected'")
    for name, value in (filters or {}).items():
        if name in _FILTERS and value:
            where.append(f"{_FILTERS[name]} = ?")
            values.append(value)
    sql = _SELECT
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY " + _ORDERS.get(order, _ORDERS["newest"])
    if limit:
        sql += " LIMIT ?"
        values.append(int(limit))
    return get_db().execute(sql, values).fetchall()


def get_by_user(user_id):
    """Return one person's reports, newest first."""
    return (
        get_db()
        .execute(
            _SELECT + " WHERE r.user_id = ? ORDER BY r.created_at DESC, r.id DESC",
            (user_id,),
        )
        .fetchall()
    )


def update_status(report_id, status, staff_note=None):
    """Change the status (waiting / accepted / resolved) and the staff note."""
    db = get_db()
    db.execute(
        "UPDATE reports SET status = ?, staff_note = ?,"
        " updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (status, staff_note, report_id),
    )
    db.commit()


def count_by_status(service=None):
    """Return {"waiting": n, "accepted": n, "resolved": n, "total": n}."""
    sql = "SELECT status, COUNT(*) AS n FROM reports"
    values = []
    if service:
        sql += " WHERE service = ?"
        values.append(service)
    sql += " GROUP BY status"
    counts = {"waiting": 0, "accepted": 0, "resolved": 0, "rejected": 0}
    for row in get_db().execute(sql, values).fetchall():
        counts[row["status"]] = row["n"]
    counts["total"] = counts["waiting"] + counts["accepted"] + counts["resolved"]
    return counts


def count_open_by(column, service=None):
    """Return [(value, number of unresolved reports)] grouped by "category" or
    "neighborhood", biggest first."""
    if column not in ("category", "neighborhood"):
        return []
    sql = (
        f"SELECT {column} AS name, COUNT(*) AS n FROM reports"
        " WHERE status NOT IN ('resolved', 'rejected')"
    )
    values = []
    if service:
        sql += " AND service = ?"
        values.append(service)
    sql += f" GROUP BY {column} ORDER BY n DESC"
    return [(row["name"], row["n"]) for row in get_db().execute(sql, values)]


def average_days_to_resolve(service=None):
    """Return the average number of days from report to "resolved", or None."""
    sql = (
        "SELECT AVG(julianday(updated_at) - julianday(created_at)) FROM reports"
        " WHERE status = 'resolved'"
    )
    values = []
    if service:
        sql += " AND service = ?"
        values.append(service)
    value = get_db().execute(sql, values).fetchone()[0]
    return None if value is None else round(value, 1)


def map_points():
    """Return every report that has a point on the map, as plain dicts."""
    rows = (
        get_db()
        .execute(
            _SELECT + " WHERE r.lat IS NOT NULL AND r.lng IS NOT NULL"
            " AND r.status != 'rejected' ORDER BY r.created_at DESC"
        )
        .fetchall()
    )
    return [
        {
            "id": row["id"],
            "kind": row["kind"],
            "category": row["category"],
            "label": CATEGORIES[row["category"]]["label"],
            "status": row["status"],
            "address": row["address"],
            "lat": row["lat"],
            "lng": row["lng"],
            "votes": row["votes"],
        }
        for row in rows
    ]


# ---------- Protection against fake and spam signals ----------


def count_recent_by_user(user_id, hours=24):
    """How many reports this person made in the last `hours`."""
    return (
        get_db()
        .execute(
            "SELECT COUNT(*) FROM reports WHERE user_id = ?"
            " AND created_at > datetime('now', ?)",
            (user_id, f"-{hours} hours"),
        )
        .fetchone()[0]
    )


def seconds_since_last(user_id):
    """Seconds since this person's last report, or None if they have none."""
    return (
        get_db()
        .execute(
            "SELECT (julianday('now') - julianday(MAX(created_at))) * 86400"
            " FROM reports WHERE user_id = ?",
            (user_id,),
        )
        .fetchone()[0]
    )


def count_rejected_by_user(user_id):
    """How many of this person's reports staff rejected as fake."""
    return (
        get_db()
        .execute(
            "SELECT COUNT(*) FROM reports WHERE user_id = ? AND status = 'rejected'",
            (user_id,),
        )
        .fetchone()[0]
    )


def _metres(lat1, lng1, lat2, lng2):
    """Distance in metres between two points (good enough inside a city)."""
    x = math.radians(lng2 - lng1) * math.cos(math.radians((lat1 + lat2) / 2))
    y = math.radians(lat2 - lat1)
    return 6_371_000 * math.hypot(x, y)


def find_nearby_open(category, lat, lng, metres=100, hours=48):
    """Return an open report of the same problem within `metres` made in the
    last `hours`, or None."""
    rows = get_db().execute(
        "SELECT id, lat, lng FROM reports WHERE category = ?"
        " AND status IN ('waiting', 'accepted') AND lat IS NOT NULL"
        " AND created_at > datetime('now', ?) ORDER BY created_at DESC",
        (category, f"-{hours} hours"),
    )
    for row in rows:
        if _metres(lat, lng, row["lat"], row["lng"]) <= metres:
            return row
    return None
