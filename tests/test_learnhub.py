import copy
import json

import pytest
from django.test import RequestFactory
from django.urls import resolve

from demo_apps.learnhub import data


@pytest.fixture(autouse=True)
def reset_data():
    saved = copy.deepcopy((data.courses, data.students, data.enrollments))
    yield
    # Change the lists in place, because the views hold the same lists.
    data.courses[:], data.students[:], data.enrollments[:] = saved


def call(method, path, body=None):
    """Call a LearnHub view directly, the way the gateway will."""
    request = RequestFactory().generic(
        method, path, json.dumps(body or {}), content_type="application/json"
    )
    match = resolve(path, urlconf="demo_apps.learnhub.urls")
    response = match.func(request, **match.kwargs)
    return response.status_code, json.loads(response.content)


def test_courses_and_students():
    course = {"title": "Git Basics", "instructor": "Sam Roy"}
    assert call("POST", "/courses", course)[0] == 201
    assert call("GET", "/courses/4")[1]["title"] == "Git Basics"
    assert len(call("GET", "/courses")[1]) == 4

    student = {"name": "Tara Bose", "email": "tara@example.com"}
    assert call("POST", "/students", student)[0] == 201
    assert call("POST", "/students", student)[0] == 409
    assert call("GET", "/students/4")[1]["name"] == "Tara Bose"
    assert len(call("GET", "/students")[1]) == 4


def test_enrollments():
    new = {"student_id": 1, "course_id": 2}
    status, enrollment = call("POST", "/enrollments", new)
    assert status == 201 and enrollment["progress"] == 0
    assert call("POST", "/enrollments", new)[0] == 409

    path = "/enrollments/4/progress"
    assert call("PATCH", path, {"progress": 50})[1]["progress"] == 50
    assert call("PATCH", path, {"progress": 150})[0] == 400

    assert call("DELETE", "/enrollments/4")[0] == 200
    assert call("DELETE", "/enrollments/4")[0] == 404
    assert len(call("GET", "/enrollments")[1]) == 3
