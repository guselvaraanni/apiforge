import json
from pathlib import Path

DEMO_APPS_DIR = Path(__file__).resolve().parent.parent
DEMO_APPS = ["shopeasy", "medicare", "learnhub"]


def load_openapi(app_name):
    """Return a demo app's OpenAPI document, or None for an unknown app."""
    # Only known names, so this can't be used to read other files.
    if app_name not in DEMO_APPS:
        return None
    file = DEMO_APPS_DIR / app_name / "openapi.json"
    return json.loads(file.read_text(encoding="utf-8"))
