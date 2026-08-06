from app.main import app


def test_learning_workflow_api_surface() -> None:
    paths = {route.path for route in app.routes}
    expected = {
        "/api/v1/auth/me",
        "/api/v1/public/courses/{course_id}",
        "/api/v1/auth/users/{user_id}",
        "/api/v1/users/{user_id}/detail",
        "/api/v1/courses/{course_id}/workspace",
        "/api/v1/courses/{course_id}/enrollments",
        "/api/v1/courses/{course_id}/educators",
        "/api/v1/courses/{course_id}/educators/{educator_id}",
        "/api/v1/schedules/{schedule_id}",
        "/api/v1/schedules/{schedule_id}/attendance",
        "/api/v1/assignments/{assignment_id}",
        "/api/v1/assignments/{assignment_id}/gradebook",
        "/api/v1/assignments/{assignment_id}/grades",
        "/api/v1/submissions/{submission_id}/grade",
        "/api/v1/attendance",
        "/api/v1/attendance/{attendance_id}",
        "/api/v1/notifications/{notification_id}/read",
    }
    assert expected.issubset(paths)
