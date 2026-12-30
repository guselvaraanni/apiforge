from demo_apps.common.data import add_item, find_item
from demo_apps.common.responses import (
    created,
    error,
    method_not_allowed,
    not_found,
    ok,
    read_body,
)
from demo_apps.learnhub.data import courses

FIELDS = ["title", "instructor"]


def course_list(request):
    """GET /courses and POST /courses"""
    if request.method == "GET":
        return ok(courses)

    if request.method == "POST":
        data, problem = read_body(request, FIELDS)
        if problem:
            return problem
        for field in FIELDS:
            if not isinstance(data[field], str):
                return error("validation_error", f"{field} must be text.")
        return created(add_item(courses, data))

    return method_not_allowed()


def course_detail(request, course_id):
    """GET /courses/{id}"""
    if request.method != "GET":
        return method_not_allowed()

    course = find_item(courses, course_id)
    if course is None:
        return not_found("Course")
    return ok(course)
