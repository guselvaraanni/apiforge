import os
from pathlib import Path

import rest_framework

from dashboard.views import ROOT


def test_dashboard_is_served(client):
    assert client.get("/").url == "/dashboard/"
    page = b"".join(client.get("/dashboard/").streaming_content)
    assert b"APIForge" in page and b"login-form" in page

    script = client.get("/dashboard/js/api.js")
    assert script["Content-Type"].startswith("text/javascript")
    b"".join(script.streaming_content)

    # Python files and anything outside the folder stay private.
    assert client.get("/dashboard/views.py").status_code == 404
    outside = Path(rest_framework.__file__).parent / "templates/rest_framework/base.html"
    assert outside.is_file()
    assert client.get("/dashboard/" + Path(os.path.relpath(outside, ROOT)).as_posix()).status_code == 404
