from demo_apps.common.data import add_item, find_item
from demo_apps.common.responses import (
    created,
    error,
    method_not_allowed,
    not_found,
    ok,
    read_body,
)
from demo_apps.learnhub.data import courses, enrollments, students

FIELDS = ["student_id", "course_id"]


def enroll(request):
    data, problem = read_body(request, FIELDS)
    if problem:
        return problem

    for field in FIELDS:
        if type(data[field]) is not int:
            return error("validation_error", f"{field} must be a whole number.")

    # Bad ids in the body get a 400, because the URL itself is valid.
    if find_item(students, data["student_id"]) is None:
        return error("validation_error", "Student does not exist.")
    if find_item(courses, data["course_id"]) is None:
        return error("validation_error", "Course does not exist.")

    for enrollment in enrollments:
        if (
            enrollment["student_id"] == data["student_id"]
            and enrollment["course_id"] == data["course_id"]
        ):
            return error("conflict", "This student is already enrolled.", status=409)

    data["progress"] = 0
    return created(add_item(enrollments, data))


def enrollment_list(request):
    """GET /enrollments and POST /enrollments"""
    if request.method == "GET":
        return ok(enrollments)
    if request.method == "POST":
        return enroll(request)
    return method_not_allowed()


def update_progress(request, enrollment_id):
    """PATCH /enrollments/{id}/progress"""
    if request.method != "PATCH":
        return method_not_allowed()

    enrollment = find_item(enrollments, enrollment_id)
    if enrollment is None:
        return not_found("Enrollment")

    data, problem = read_body(request, ["progress"])
    if problem:
        return problem

    progress = data["progress"]
    if type(progress) is not int or not 0 <= progress <= 100:
        return error("validation_error", "progress must be a whole number from 0 to 100.")

    enrollment["progress"] = progress
    return ok(enrollment)


def drop_enrollment(request, enrollment_id):
    """DELETE /enrollments/{id}"""
    if request.method != "DELETE":
        return method_not_allowed()

    enrollment = find_item(enrollments, enrollment_id)
    if enrollment is None:
        return not_found("Enrollment")

    enrollments.remove(enrollment)
    return ok({"message": "Enrollment dropped."})
