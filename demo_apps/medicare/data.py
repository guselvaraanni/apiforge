"""MediCare sample data. It resets when the server restarts."""

from datetime import date, timedelta

# Slots are always tomorrow, so the sample data never looks out of date.
DAY = (date.today() + timedelta(days=1)).isoformat()

doctors = [
    {
        "id": 1,
        "name": "Dr. Anita Rao",
        "specialty": "Cardiology",
        "slots": [f"{DAY} 09:00", f"{DAY} 10:00", f"{DAY} 11:00"],
    },
    {
        "id": 2,
        "name": "Dr. Vikram Nair",
        "specialty": "Dermatology",
        "slots": [f"{DAY} 10:00", f"{DAY} 12:00", f"{DAY} 15:00"],
    },
    {
        "id": 3,
        "name": "Dr. Meera Das",
        "specialty": "Pediatrics",
        "slots": [f"{DAY} 09:30", f"{DAY} 11:30", f"{DAY} 16:00"],
    },
]

# Status is booked or cancelled.
appointments = [
    {"id": 1, "doctor_id": 1, "patient_name": "Rahul Verma", "slot": f"{DAY} 09:00", "status": "booked"},
    {"id": 2, "doctor_id": 2, "patient_name": "Neha Gupta", "slot": f"{DAY} 12:00", "status": "booked"},
    {"id": 3, "doctor_id": 3, "patient_name": "Kiran Joshi", "slot": f"{DAY} 16:00", "status": "cancelled"},
]


def free_slots(doctor):
    """Return the doctor's slots that have no booked appointment."""
    # Working this out from appointments means cancelling frees the slot.
    taken = [
        appointment["slot"]
        for appointment in appointments
        if appointment["doctor_id"] == doctor["id"]
        and appointment["status"] == "booked"
    ]
    return [slot for slot in doctor["slots"] if slot not in taken]
