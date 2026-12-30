from demo_apps.common.data import add_item, find_item
from demo_apps.common.responses import (
    created,
    error,
    method_not_allowed,
    not_found,
    ok,
    read_body,
)
from demo_apps.medicare.data import appointments, doctors, free_slots

FIELDS = ["doctor_id", "patient_name", "slot"]


def book_appointment(request):
    data, problem = read_body(request, FIELDS)
    if problem:
        return problem

    if not isinstance(data["patient_name"], str):
        return error("validation_error", "patient_name must be text.")

    # Bad values in the body get a 400, because the URL itself is valid.
    doctor = find_item(doctors, data["doctor_id"])
    if type(data["doctor_id"]) is not int or doctor is None:
        return error("validation_error", "Doctor does not exist.")
    if data["slot"] not in doctor["slots"]:
        return error("validation_error", "This doctor has no such slot.")
    if data["slot"] not in free_slots(doctor):
        return error("conflict", "This slot is already booked.", status=409)

    data["status"] = "booked"
    return created(add_item(appointments, data))


def appointment_list(request):
    """GET /appointments and POST /appointments"""
    if request.method == "GET":
        return ok(appointments)
    if request.method == "POST":
        return book_appointment(request)
    return method_not_allowed()


def appointment_detail(request, appointment_id):
    """GET /appointments/{id}"""
    if request.method != "GET":
        return method_not_allowed()

    appointment = find_item(appointments, appointment_id)
    if appointment is None:
        return not_found("Appointment")
    return ok(appointment)


def cancel_appointment(request, appointment_id):
    """POST /appointments/{id}/cancel"""
    if request.method != "POST":
        return method_not_allowed()

    appointment = find_item(appointments, appointment_id)
    if appointment is None:
        return not_found("Appointment")
    if appointment["status"] == "cancelled":
        return error("conflict", "This appointment is already cancelled.", status=409)

    appointment["status"] = "cancelled"
    return ok(appointment)
