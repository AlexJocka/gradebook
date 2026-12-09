"""Интеграционные тесты Ф4 (журнал успеваемости), среднего балла, Ф6 (ошибки) и Ф7 (журнал событий)."""

from sqlalchemy import func, select

from app.models import AuditLog, Grade
from conftest import auth


def _grade(world, student=0, discipline="databases", result="5", semester=3):
    student_id = world["students"][student].id if isinstance(student, int) else student.id
    return {"academic_year": "2025/2026", "student_id": student_id, "discipline_id": world[discipline].id,
            "semester": semester, "result": result, "graded_on": "2026-01-20"}


def test_create_grade(client, world, users):
    response = client.post("/api/grades", json=_grade(world, result="4"), auth=auth("teacher"))
    assert response.status_code == 201
    body = response.json()
    assert body["curriculum_item_id"] == world["exam"].id
    assert body["result"] == "4"
    assert body["teacher_id"] == users["teacher"].id


def test_update_grade(client, world):
    grade_id = client.post("/api/grades", json=_grade(world, result="3"), auth=auth("teacher")).json()["id"]
    response = client.put(f"/api/grades/{grade_id}", json={"result": "4", "graded_on": "2026-02-02"},
                          auth=auth("admin"))
    assert response.status_code == 200
    assert response.json()["result"] == "4"


def test_grade_for_discipline_not_in_plan(client, world):
    response = client.post("/api/grades", json=_grade(world, semester=5), auth=auth("teacher"))
    assert response.status_code == 422
    assert response.json()["code"] == "GB-001"


def test_grade_not_allowed_for_control_form(client, world):
    response = client.post("/api/grades", json=_grade(world, discipline="sport", result="5"), auth=auth("teacher"))
    assert response.status_code == 422
    assert response.json()["code"] == "GB-002"


def test_duplicate_grade(client, world):
    assert client.post("/api/grades", json=_grade(world), auth=auth("teacher")).status_code == 201
    response = client.post("/api/grades", json=_grade(world, result="3"), auth=auth("teacher"))
    assert response.status_code == 409
    assert response.json()["code"] == "GB-003"


def test_grade_for_expelled_student(client, world):
    response = client.post("/api/grades", json=_grade(world, student=world["expelled"]), auth=auth("teacher"))
    assert response.status_code == 409
    assert response.json()["code"] == "GB-004"


def test_academic_year_format(client, world):
    data = {**_grade(world), "academic_year": "2025/2027"}
    assert client.post("/api/grades", json=data, auth=auth("teacher")).status_code == 422


def test_student_summary(client, world):
    """Средний балл считается только по экзаменам; «2» и «не зачтено» – задолженности."""
    ivanov, petrova = world["students"][0], world["students"][1]
    for data in (_grade(world, 0, "databases", "5"), _grade(world, 0, "sport", "pass"),
                 _grade(world, 1, "databases", "2"), _grade(world, 1, "sport", "fail")):
        assert client.post("/api/grades", json=data, auth=auth("teacher")).status_code == 201

    response = client.get(f"/api/students/{ivanov.id}/summary", auth=auth("teacher"))
    assert response.json() == {"student_id": ivanov.id, "full_name": "Иванов Иван", "group": "241-321",
                               "average": 5.0, "exams": 1, "credits_passed": 1, "debts": 0}
    response = client.get(f"/api/students/{petrova.id}/summary", auth=auth("teacher"))
    assert response.json()["average"] == 2.0
    assert response.json()["debts"] == 2


def test_summary_without_grades(client, world):
    student = world["students"][2]
    response = client.get(f"/api/students/{student.id}/summary", auth=auth("teacher"))
    assert response.json()["average"] is None
    assert response.json()["debts"] == 0


def test_error_rolls_back_and_is_logged(client, world, db):
    """Ф6: при ошибке оценка не сохраняется, а в журнал событий пишется код ситуации."""
    response = client.post("/api/grades", json=_grade(world, discipline="sport", result="5"), auth=auth("teacher"))
    assert response.json()["code"] == "GB-002"
    assert db.scalar(select(func.count()).select_from(Grade)) == 0  # pylint: disable=not-callable
    event = db.scalar(select(AuditLog).where(AuditLog.action == "error"))
    assert event.entity == "GB-002"
    assert event.details["path"] == "/api/grades"


def test_audit_log_records_changes(client, world, users):
    grade_id = client.post("/api/grades", json=_grade(world), auth=auth("teacher")).json()["id"]
    assert client.get("/api/audit", auth=auth("teacher")).status_code == 403
    events = client.get("/api/audit", auth=auth("admin")).json()
    created = [e for e in events if e["action"] == "create" and e["entity"] == "grade"]
    assert created and created[0]["entity_id"] == grade_id
    assert created[0]["user_id"] == users["teacher"].id
    assert any(e["action"] == "login" for e in events)
