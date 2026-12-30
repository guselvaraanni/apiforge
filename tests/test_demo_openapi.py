import importlib
import re

import pytest
from django.test import RequestFactory
from django.urls import resolve

from demo_apps.common.openapi import DEMO_APPS, load_openapi


@pytest.mark.parametrize("app_name", DEMO_APPS)
def test_openapi_matches_routes(app_name):
    urlconf = f"demo_apps.{app_name}.urls"
    paths = load_openapi(app_name)["paths"]

    # Every route is documented.
    routes = importlib.import_module(urlconf).urlpatterns
    expected = {"/" + re.sub(r"<int:\w+>", "{id}", str(r.pattern)) for r in routes}
    assert set(paths) == expected

    # Every documented method is accepted.
    for path, operations in paths.items():
        url = path.replace("{id}", "999")
        match = resolve(url, urlconf=urlconf)
        for method in operations:
            # An unknown id and an empty body leave the sample data unchanged.
            request = RequestFactory().generic(method.upper(), url)
            response = match.func(request, **match.kwargs)
            assert response.status_code != 405, f"{method} {path}"
