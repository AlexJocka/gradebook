"""Интеграционные тесты Ф5 (авторизация, роли, пользователи) и Ф8 (служебные точки API)."""

import re

from sqlalchemy import select

from app import __version__
from app.models import AppUser
from conftest import PASSWORD, auth


def test_health_reports_database(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok", "version": __version__}


def test_openapi_describes_functions(client):
    paths = client.get("/openapi.json").json()["paths"]
    for path in ("/api/stats/students", "/api/disciplines/{discipline_id}/hours", "/api/students", "/api/grades",
                 "/api/users", "/api/audit"):
        assert path in paths


def test_api_requires_login(client, users):  # pylint: disable=unused-argument
    response = client.get("/api/students")
    assert response.status_code == 401
    assert response.json()["code"] == "GB-401"


def test_basic_auth_success(client, users):  # pylint: disable=unused-argument
    assert client.get("/api/students", auth=auth("teacher")).status_code == 200


def test_wrong_password(client, users):  # pylint: disable=unused-argument
    response = client.get("/api/students", auth=("teacher", "wrong-password"))
    assert response.status_code == 401
    assert response.json()["code"] == "GB-401"


def test_lockout_after_failed_attempts(client, users, db):  # pylint: disable=unused-argument
    """После 5 неверных паролей учётная запись блокируется на 15 минут (GB-007), даже с верным паролем."""
    codes = [client.get("/api/students", auth=("teacher", f"bad-{i}")).status_code for i in range(5)]
    assert codes == [401, 401, 401, 401, 429]
    response = client.get("/api/students", auth=auth("teacher"))
    assert response.status_code == 429
    assert response.json()["code"] == "GB-007"
    db.expire_all()
    assert db.scalar(select(AppUser).where(AppUser.login == "teacher")).locked_until is not None


def test_blocked_user_cannot_login(client, users):
    client.post(f"/api/users/{users['teacher'].id}/block", auth=auth("admin"))
    response = client.get("/api/students", auth=auth("teacher"))
    assert response.status_code == 403
    assert response.json()["code"] == "GB-006"


def test_teacher_cannot_edit_students(client, world):
    data = {"last_name": "Новиков", "first_name": "Илья", "admission_year": 2025, "study_form": "full_time",
            "group_id": world["group"].id}
    response = client.post("/api/students", json=data, auth=auth("teacher"))
    assert response.status_code == 403
    assert response.json()["code"] == "GB-006"


def test_methodist_cannot_grade(client, world):
    data = {"academic_year": "2025/2026", "student_id": world["students"][0].id,
            "discipline_id": world["databases"].id, "semester": 3, "result": "5"}
    assert client.post("/api/grades", json=data, auth=auth("methodist")).status_code == 403


def test_only_admin_manages_users(client, users):  # pylint: disable=unused-argument
    new_user = {"login": "teacher2", "password": "long-password", "full_name": "Новый Преподаватель",
                "role": "teacher"}
    assert client.post("/api/users", json=new_user, auth=auth("methodist")).status_code == 403
    response = client.post("/api/users", json=new_user, auth=auth("admin"))
    assert response.status_code == 201
    assert response.json()["role"] == "teacher"
    assert "password" not in response.json()
    assert client.post("/api/users", json=new_user, auth=auth("admin")).json()["code"] == "GB-003"
    assert client.get("/api/students", auth=("teacher2", "long-password")).status_code == 200


def test_web_login_with_csrf(client, users):  # pylint: disable=unused-argument
    page = client.get("/login")
    token = re.search(r'name="csrf_token" value="([^"]+)"', page.text).group(1)
    response = client.post("/login", data={"csrf_token": token, "login": "admin", "password": PASSWORD},
                           follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/"
    assert client.get("/", follow_redirects=False).status_code == 200


def test_web_login_rejects_missing_csrf(client, users):  # pylint: disable=unused-argument
    client.get("/login")
    response = client.post("/login", data={"login": "admin", "password": PASSWORD}, follow_redirects=False)
    # форма без токена отклоняется: возврат на страницу входа с сообщением, вход не выполнен
    assert response.status_code == 303
    assert response.headers["location"] == "/login"
    assert "Форма устарела" in client.get("/login").text
    assert client.get("/", follow_redirects=False).headers["location"] == "/login"
