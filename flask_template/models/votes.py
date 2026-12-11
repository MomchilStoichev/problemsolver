from ..db import get_db


def add(report_id, user_id):
    """Count a "this affects me too" vote. Return False if the person already voted."""
    db = get_db()
    try:
        db.execute(
            "INSERT INTO votes (report_id, user_id) VALUES (?, ?)",
            (report_id, user_id),
        )
    except db.IntegrityError:
        return False
    db.commit()
    return True


def has_voted(report_id, user_id):
    """Return True if this person already voted for this report."""
    row = (
        get_db()
        .execute(
            "SELECT 1 FROM votes WHERE report_id = ? AND user_id = ?",
            (report_id, user_id),
        )
        .fetchone()
    )
    return row is not None


def count(report_id):
    """Return how many people voted for this report."""
    return (
        get_db()
        .execute("SELECT COUNT(*) FROM votes WHERE report_id = ?", (report_id,))
        .fetchone()[0]
    )
