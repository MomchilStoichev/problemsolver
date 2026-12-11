"""Sending the email confirmation code.

If the app has MAIL_HOST in its config (instance/config.py), the code is sent as a
real email. Otherwise (demo mode at the hackathon) it is only written to the
terminal, and the controller shows it on screen.
"""

import smtplib
from email.message import EmailMessage

from flask import current_app


def can_send():
    """Return True if a real mail server is set up."""
    return bool(current_app.config.get("MAIL_HOST"))


def send_code(email, name, code):
    """Send the 6-digit confirmation code to the person."""
    text = (
        f"Здравей, {name}!\n\n"
        f"Твоят код за потвърждение в DobrichAlert е: {code}\n\n"
        "Ако не си се регистрирал(а), просто игнорирай това писмо."
    )
    if not can_send():
        current_app.logger.warning("Confirmation code for %s: %s", email, code)
        return
    config = current_app.config
    message = EmailMessage()
    message["Subject"] = "Код за потвърждение – DobrichAlert"
    message["From"] = config.get("MAIL_FROM", config.get("MAIL_USER"))
    message["To"] = email
    message.set_content(text)
    with smtplib.SMTP(config["MAIL_HOST"], config.get("MAIL_PORT", 587)) as smtp:
        smtp.starttls()
        if config.get("MAIL_USER"):
            smtp.login(config["MAIL_USER"], config["MAIL_PASSWORD"])
        smtp.send_message(message)
