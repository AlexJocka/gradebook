"""Интеграционные тесты справок Ф1 (количество студентов) и Ф2 (часы по дисциплине)."""

from conftest import auth


def test_count_students_by_study_form(client, world):  # pylint: disable=unused-argument
    """Отчисленный студент не учитывается: дневная форма 2, а не 3."""
    response = client.get("/api/stats/students", auth=auth("methodist"))
    assert response.status_code == 200
    assert response.json() == {"full_time": 2, "evening": 1, "extramural": 1}


def test_count_students_filters(client, world):
    response = client.get("/api/stats/students", params={"study_form": "full_time", "admission_year": 2024},
                          auth=auth("admin"))
    assert response.json() == {"full_time": 2}
    response = client.get("/api/stats/students", params={"admission_year": 2023, "group_id": world["group"].id},
                          auth=auth("admin"))
    assert response.json() == {"full_time": 0, "evening": 1, "extramural": 0}


def test_count_students_forbidden_for_teacher(client, world):  # pylint: disable=unused-argument
    assert client.get("/api/stats/students", auth=auth("teacher")).status_code == 403


def test_discipline_hours(client, world):
    response = client.get(f"/api/disciplines/{world['databases'].id}/hours", auth=auth("teacher"))
    assert response.status_code == 200
    assert response.json() == {
        "discipline": "Базы данных",
        "items": [{"specialty": "09.03.04 Программная инженерия", "semester": 3, "hours": 144,
                   "control_form": "exam"}],
        "total_hours": 144,
    }


def test_discipline_hours_not_found(client, world):  # pylint: disable=unused-argument
    response = client.get("/api/disciplines/999999/hours", auth=auth("teacher"))
    assert response.status_code == 404
    assert response.json()["code"] == "GB-008"
