# Not added to config/urls.py. Only the gateway calls these routes.
from django.urls import path

from demo_apps.medicare import appointments, doctors

urlpatterns = [
    path("doctors", doctors.doctor_list),
    path("doctors/<int:doctor_id>", doctors.doctor_detail),
    path("doctors/<int:doctor_id>/availability", doctors.doctor_availability),
    path("appointments", appointments.appointment_list),
    path("appointments/<int:appointment_id>", appointments.appointment_detail),
    path("appointments/<int:appointment_id>/cancel", appointments.cancel_appointment),
]
