import re

from werkzeug.security import check_password_hash, generate_password_hash

from ..db import get_db

# Bulgarian mobile numbers: +359 87/88/89/98/99 and 7 more digits.
_MOBILE = re.compile(r"^\+359(8[789]|9[89])\d{7}$")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_phone(text):
    """Turn "0888 123 456", "+359888123456"... into "+359888123456".
    Return None if it is not a Bulgarian mobile number."""
    digits = re.sub(r"[\s\-().]", "", text or "")
    if digits.startswith("00359"):
        digits = "+" + digits[2:]
    elif digits.startswith("359"):
        digits = "+" + digits
    elif digits.startswith("0"):
        digits = "+359" + digits[1:]
    return digits if _MOBILE.match(digits) else None


def normalize_email(text):
    """Return the email in lower case, or None if it does not look like one."""
    email = (text or "").strip().lower()
    return email if _EMAIL.match(email) else None


def create(name, phone, email, password):
    """Save a new resident. Return their id, or None if the phone or the email
    is already taken."""
    db = get_db()
    try:
        cursor = db.execute(
            "INSERT INTO users (name, phone, email, password_hash) VALUES (?, ?, ?, ?)",
            (name, phone, email, generate_password_hash(password)),
        )
    except db.IntegrityError:
        return None
    db.commit()
    return cursor.lastrowid


def create_staff(name, phone, email, password, service):
    """Save a staff member of a service."""
    db = get_db()
    cursor = db.execute(
        "INSERT INTO users (name, phone, email, password_hash, role, service)"
        " VALUES (?, ?, ?, ?, 'staff', ?)",
        (name, phone, email, generate_password_hash(password), service),
    )
    db.commit()
    return cursor.lastrowid


def get_by_id(user_id):
    """Return one user, or None."""
    return get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def get_by_phone(phone):
    """Return the user with this (normalized) phone, or None."""
    return get_db().execute("SELECT * FROM users WHERE phone = ?", (phone,)).fetchone()


def get_by_email(email):
    """Return the user with this email, or None."""
    return (
        get_db()
        .execute("SELECT * FROM users WHERE email = ?", ((email or "").lower(),))
        .fetchone()
    )


def check_login(who, password):
    """Return the user if the email or phone and the password match, else None."""
    phone = normalize_phone(who)
    user = get_by_phone(phone) if phone else get_by_email((who or "").strip())
    if user and check_password_hash(user["password_hash"], password or ""):
        return user
    return None
