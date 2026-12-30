# Not added to config/urls.py. Only the gateway calls these routes.
from django.urls import path

from demo_apps.learnhub import courses, enrollments, students

urlpatterns = [
    path("courses", courses.course_list),
    path("courses/<int:course_id>", courses.course_detail),
    path("students", students.student_list),
    path("students/<int:student_id>", students.student_detail),
    path("enrollments", enrollments.enrollment_list),
    path("enrollments/<int:enrollment_id>", enrollments.drop_enrollment),
    path("enrollments/<int:enrollment_id>/progress", enrollments.update_progress),
]
