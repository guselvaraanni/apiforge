"""Serve the dashboard's HTML, CSS and JS files."""

from pathlib import Path

from django.core.exceptions import SuspiciousFileOperation
from django.http import FileResponse, Http404
from django.utils._os import safe_join

ROOT = Path(__file__).resolve().parent

# Only these types are served. Windows sometimes reports .js as plain text.
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
}


def dashboard(request, path="index.html"):
    try:
        file = Path(safe_join(ROOT, path))
    except SuspiciousFileOperation:
        raise Http404

    content_type = CONTENT_TYPES.get(file.suffix)
    if content_type is None or not file.is_file():
        raise Http404
    return FileResponse(file.open("rb"), content_type=content_type)
