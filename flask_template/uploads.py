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
