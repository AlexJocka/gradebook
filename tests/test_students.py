"""Интеграционные тесты Ф3: студенты и учебный план."""

from datetime import date

from sqlalchemy import select

from app.models import AuditLog, Grade
from conftest import auth


def _student(world, **changes):
    data = {"last_name": "Новиков", "first_name": "Илья", "middle_name": "", "admission_year": 2025,
            "study_form": "full_time", "group_id": world["group"].id}
    data.update(changes)
    return data


def test_create_student(client, world):
    response = client.post("/api/students", json=_student(world), auth=auth("methodist"))
    assert response.status_code == 201
    body = response.json()
    assert body["full_name"] == "Новиков Илья"
    assert body["middle_name"] is None  # пустое отчество сохраняется как NULL
    assert body["is_active"] is True


def test_update_student_writes_audit(client, world, db):
    student = world["students"][0]
    response = client.put(f"/api/students/{student.id}", json=_student(world, last_name="Иванов-Смирнов"),
                          auth=auth("methodist"))
    assert response.status_code == 200
    assert response.json()["last_name"] == "Иванов-Смирнов"
    event = db.scalar(select(AuditLog).where(AuditLog.action == "update", AuditLog.entity == "student"))
    assert event.entity_id == student.id
    assert event.details["last_name"] == ["Иванов", "Иванов-Смирнов"]


def test_create_student_in_unknown_group(client, world):
    response = client.post("/api/students", json=_student(world, group_id=999999), auth=auth("methodist"))
    assert response.status_code == 404
    assert response.json()["code"] == "GB-008"


def test_student_validation(client, world):
    response = client.post("/api/students", json=_student(world, admission_year=1900, study_form="online"),
                           auth=auth("methodist"))
    assert response.status_code == 422


def test_search_students_by_last_name(client, world):  # pylint: disable=unused-argument
    response = client.get("/api/students", params={"q": "Пет"}, auth=auth("teacher"))
    assert [s["full_name"] for s in response.json()] == ["Петрова Анна"]


def test_record_book_saved_and_found(client, world):
    response = client.post("/api/students", json=_student(world, record_book_no=" 2025-0417 "),
                           auth=auth("methodist"))
    assert response.status_code == 201
    assert response.json()["record_book_no"] == "2025-0417"  # пробелы по краям отбрасываются
    found = client.get("/api/students", params={"q": "2025-0417"}, auth=auth("teacher")).json()
    assert [s["full_name"] for s in found] == ["Новиков Илья"]


def test_record_book_empty_is_null(client, world):
    response = client.post("/api/students", json=_student(world, record_book_no=""), auth=auth("methodist"))
    assert response.status_code == 201
    assert response.json()["record_book_no"] is None


def test_record_book_duplicate(client, world):
    first = client.post("/api/students", json=_student(world, record_book_no="2025-0001"), auth=auth("methodist"))
    assert first.status_code == 201
    response = client.post("/api/students", json=_student(world, last_name="Зайцев", record_book_no="2025-0001"),
                           auth=auth("methodist"))
    assert response.status_code == 409
    assert response.json()["code"] == "GB-003"
    # повторное сохранение того же студента со своим номером не считается дублем
    student_id = first.json()["id"]
    response = client.put(f"/api/students/{student_id}", json=_student(world, record_book_no="2025-0001"),
                          auth=auth("methodist"))
    assert response.status_code == 200


def test_record_book_format(client, world):
    response = client.post("/api/students", json=_student(world, record_book_no="12 34;--"), auth=auth("methodist"))
    assert response.status_code == 422


def test_curriculum_duplicate(client, world):
    data = {"specialty_id": world["specialty"].id, "discipline_id": world["databases"].id, "semester": 3,
            "hours": 108, "control_form": "exam"}
    response = client.post("/api/curriculum", json=data, auth=auth("methodist"))
    assert response.status_code == 409
    assert response.json()["code"] == "GB-003"
    assert client.post("/api/curriculum", json={**data, "semester": 4}, auth=auth("methodist")).status_code == 201


def test_control_form_locked_after_grades(client, world, db, users):
    item = world["exam"]
    db.add(Grade(academic_year="2025/2026", student_id=world["students"][0].id, curriculum_item_id=item.id,
                 result="4", graded_on=date(2026, 1, 20), teacher_id=users["teacher"].id))
    db.commit()
    data = {"specialty_id": item.specialty_id, "discipline_id": item.discipline_id, "semester": 3, "hours": 144,
            "control_form": "credit"}
    response = client.put(f"/api/curriculum/{item.id}", json=data, auth=auth("methodist"))
    assert response.status_code == 409
    assert response.json()["code"] == "GB-005"
    # часы менять можно, форма отчётности остаётся прежней
    response = client.put(f"/api/curriculum/{item.id}", json={**data, "control_form": "exam", "hours": 180},
                          auth=auth("methodist"))
    assert response.status_code == 200
    assert response.json()["hours"] == 180
