"""Saving photos that people attach to a report.

Photos go into instance/uploads/ (not in git) under a random name.
"""

import os
import secrets

from flask import current_app

# The first bytes of each picture type we accept, and the file ending we give it.
_SIGNATURES = {
    b"\xff\xd8\xff": ".jpg",
    b"\x89PNG\r\n\x1a\n": ".png",
    b"GIF87a": ".gif",
    b"GIF89a": ".gif",
}


def folder():
    """Return the folder where photos are kept (created if missing)."""
    path = os.path.join(current_app.instance_path, "uploads")
    os.makedirs(path, exist_ok=True)
    return path


def _ending(head):
    """Return the file ending for a picture, from its first bytes, or None."""
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return ".webp"
    for signature, ending in _SIGNATURES.items():
        if head.startswith(signature):
            return ending
    return None


def save_photo(file):
    """Save an uploaded picture and return its file name.
    Return None if there is no file or it is not a picture."""
    if file is None or not file.filename:
        return None
    head = file.stream.read(16)
    file.stream.seek(0)
    ending = _ending(head)
    if ending is None:
        return None
    name = secrets.token_hex(12) + ending
    file.save(os.path.join(folder(), name))
    return name


# ---------- Profile pictures ----------
# One picture per person, kept as instance/uploads/avatars/<user id>.<ending>.

_AVATAR_ENDINGS = (".jpg", ".png", ".gif", ".webp")


def _avatar_folder():
    path = os.path.join(folder(), "avatars")
    os.makedirs(path, exist_ok=True)
    return path


def avatar_name(user_id):
    """Return the file name of this person's profile picture, or None."""
    for ending in _AVATAR_ENDINGS:
        name = f"{int(user_id)}{ending}"
        if os.path.exists(os.path.join(_avatar_folder(), name)):
            return name
    return None


def avatar_folder():
    """Folder of the profile pictures (for send_from_directory)."""
    return _avatar_folder()


def save_avatar(user_id, file):
    """Save a new profile picture. Return False if it is not a picture."""
    if file is None or not file.filename:
        return False
    head = file.stream.read(16)
    file.stream.seek(0)
    ending = _ending(head)
    if ending is None:
        return False
    old = avatar_name(user_id)
    if old:
        os.remove(os.path.join(_avatar_folder(), old))
    file.save(os.path.join(_avatar_folder(), f"{int(user_id)}{ending}"))
    return True
