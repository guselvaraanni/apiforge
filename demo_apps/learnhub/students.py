from demo_apps.common.data import add_item, find_item
from demo_apps.common.responses import (
    created,
    error,
    method_not_allowed,
    not_found,
    ok,
    read_body,
)
from demo_apps.learnhub.data import students

FIELDS = ["name", "email"]


def student_list(request):
    """GET /students and POST /students"""
    if request.method == "GET":
        return ok(students)

    if request.method == "POST":
        data, problem = read_body(request, FIELDS)
        if problem:
            return problem

        email = str(data["email"]).strip().lower()
        if "@" not in email:
            return error("validation_error", "Enter a valid email.")
        if any(student["email"] == email for student in students):
            return error("conflict", "A student with this email exists.", status=409)

        data["email"] = email
        return created(add_item(students, data))

    return method_not_allowed()


def student_detail(request, student_id):
    """GET /students/{id}"""
    if request.method != "GET":
        return method_not_allowed()

    student = find_item(students, student_id)
    if student is None:
        return not_found("Student")
    return ok(student)
