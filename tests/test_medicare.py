import copy
import json

import pytest
from django.test import RequestFactory
from django.urls import resolve

from demo_apps.medicare import data


@pytest.fixture(autouse=True)
def reset_data():
    saved = copy.deepcopy(data.appointments)
    yield
    # Change the list in place, because the views hold the same list.
    data.appointments[:] = saved


def call(method, path, body=None):
    """Call a MediCare view directly, the way the gateway will."""
    request = RequestFactory().generic(
        method, path, json.dumps(body or {}), content_type="application/json"
    )
    match = resolve(path, urlconf="demo_apps.medicare.urls")
    response = match.func(request, **match.kwargs)
    return response.status_code, json.loads(response.content)


def available():
    return call("GET", "/doctors/1/availability")[1]["available_slots"]


def test_doctors():
    assert len(call("GET", "/doctors")[1]) == 3
    assert call("GET", "/doctors/1")[1]["specialty"] == "Cardiology"
    assert call("GET", "/doctors/99")[0] == 404
    assert len(available()) == 2


def test_book_and_cancel():
    slot = available()[0]
    new = {"doctor_id": 1, "patient_name": "Asha Pillai", "slot": slot}

    assert call("POST", "/appointments", new)[0] == 201
    assert call("POST", "/appointments", new)[0] == 409
    assert call("POST", "/appointments", {**new, "slot": "midnight"})[0] == 400
    assert slot not in available()
    assert len(call("GET", "/appointments")[1]) == 4

    assert call("POST", "/appointments/4/cancel")[0] == 200
    assert call("GET", "/appointments/4")[1]["status"] == "cancelled"
    assert call("POST", "/appointments/4/cancel")[0] == 409
    assert slot in available()
