"""LearnHub sample data. It resets when the server restarts."""

courses = [
    {"id": 1, "title": "Python Basics", "instructor": "Anil Kumar"},
    {"id": 2, "title": "Web Design", "instructor": "Laura Thomas"},
    {"id": 3, "title": "SQL for Beginners", "instructor": "Farah Ali"},
]

students = [
    {"id": 1, "name": "Rohan Kapoor", "email": "rohan.kapoor@example.com"},
    {"id": 2, "name": "Divya Menon", "email": "divya.menon@example.com"},
    {"id": 3, "name": "Imran Sheikh", "email": "imran.sheikh@example.com"},
]

# Progress is a percentage from 0 to 100.
enrollments = [
    {"id": 1, "student_id": 1, "course_id": 1, "progress": 60},
    {"id": 2, "student_id": 2, "course_id": 1, "progress": 100},
    {"id": 3, "student_id": 3, "course_id": 2, "progress": 20},
]
