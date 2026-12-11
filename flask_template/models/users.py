import secrets

from werkzeug.security import check_password_hash, generate_password_hash

from ..db import get_db


def new_code():
    """Return a fresh 6-digit code for confirming an email."""
    return f"{secrets.randbelow(1_000_000):06d}"


def create(name, email, password):
    """Save a new resident (email not confirmed yet). Return their id, or None if
    the email is already taken."""
    db = get_db()
    try:
        cursor = db.execute(
            "INSERT INTO users (name, email, password_hash, verify_code)"
            " VALUES (?, ?, ?, ?)",
            (name, email.lower(), generate_password_hash(password), new_code()),
        )
    except db.IntegrityError:
        return None
    db.commit()
    return cursor.lastrowid


def create_staff(name, email, password, service):
    """Save a staff member of a service, with the email already confirmed."""
    db = get_db()
    cursor = db.execute(
        "INSERT INTO users (name, email, password_hash, role, service, email_verified)"
        " VALUES (?, ?, ?, 'staff', ?, 1)",
        (name, email.lower(), generate_password_hash(password), service),
    )
    db.commit()
    return cursor.lastrowid


def get_by_id(user_id):
    """Return one user, or None."""
    return get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def get_by_email(email):
    """Return the user with this email, or None."""
    return (
        get_db()
        .execute("SELECT * FROM users WHERE email = ?", (email.lower(),))
        .fetchone()
    )


def check_login(email, password):
    """Return the user if the email and password match, otherwise None."""
    user = get_by_email(email)
    if user and check_password_hash(user["password_hash"], password):
        return user
    return None


def reset_code(user_id):
    """Give the user a new confirmation code and return it."""
    code = new_code()
    db = get_db()
    db.execute("UPDATE users SET verify_code = ? WHERE id = ?", (code, user_id))
    db.commit()
    return code


def confirm_email(user_id, code):
    """Mark the email as confirmed if the code is right. Return True on success."""
    user = get_by_id(user_id)
    if not user or not code or user["verify_code"] != code.strip():
        return False
    db = get_db()
    db.execute(
        "UPDATE users SET email_verified = 1, verify_code = NULL WHERE id = ?",
        (user_id,),
    )
    db.commit()
    return True
