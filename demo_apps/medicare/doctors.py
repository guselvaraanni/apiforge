from demo_apps.common.data import find_item
from demo_apps.common.responses import method_not_allowed, not_found, ok
from demo_apps.medicare.data import doctors, free_slots


def summary(doctor):
    # Slots are shown only by the availability endpoint.
    return {"id": doctor["id"], "name": doctor["name"], "specialty": doctor["specialty"]}


def doctor_list(request):
    """GET /doctors"""
    if request.method != "GET":
        return method_not_allowed()
    return ok([summary(doctor) for doctor in doctors])


def doctor_detail(request, doctor_id):
    """GET /doctors/{id}"""
    if request.method != "GET":
        return method_not_allowed()

    doctor = find_item(doctors, doctor_id)
    if doctor is None:
        return not_found("Doctor")
    return ok(summary(doctor))


def doctor_availability(request, doctor_id):
    """GET /doctors/{id}/availability"""
    if request.method != "GET":
        return method_not_allowed()

    doctor = find_item(doctors, doctor_id)
    if doctor is None:
        return not_found("Doctor")
    return ok({"doctor_id": doctor_id, "available_slots": free_slots(doctor)})
