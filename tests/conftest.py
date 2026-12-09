"""Общие фикстуры тестов GradeBook.

Интеграционные тесты работают с настоящей СУБД: адрес берётся из TEST_DATABASE_URL
(в TeamCity это временный контейнер PostgreSQL 16). Без переменной используется
SQLite во временном каталоге, чтобы тесты можно было запустить на машине разработчика.
"""

import os
import tempfile
from pathlib import Path

import bcrypt
import pytest

_TMP = Path(tempfile.mkdtemp(prefix="gradebook-tests-"))
# Настройки читаются при импорте приложения, поэтому окружение задаётся до импорта app.*
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{_TMP / 'test.db'}"
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["APP_ENV"] = "test"
os.environ["LOG_DIR"] = ""

# pylint: disable=wrong-import-position
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.db import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import (  # noqa: E402
    AppUser,
    Base,
    CurriculumItem,
    Discipline,
    Specialty,
    Student,
    StudyGroup,
)

PASSWORD = "test-pass-1"
# Хеш с минимальной стоимостью bcrypt: проверка пароля в каждом запросе не замедляет тесты
_HASH = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(rounds=4)).decode()


@pytest.fixture(scope="session", autouse=True)
def schema():
    """Схема БД создаётся один раз на весь прогон и удаляется в конце."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture()
def db() -> Session:
    """Сессия БД; после каждого теста все таблицы очищаются, тесты не зависят друг от друга."""
    session = SessionLocal()
    yield session
    session.close()
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())


@pytest.fixture()
def users(db) -> dict[str, AppUser]:
    """Пользователи всех трёх ролей из таблицы 4 ТЗ."""
    result = {}
    for role in ("admin", "methodist", "teacher"):
        user = AppUser(login=role, password_hash=_HASH, full_name=f"Тестовый {role}", role=role)
        db.add(user)
        result[role] = user
    db.commit()
    return result


@pytest.fixture()
def world(db, users) -> dict:
    """Справочники и учебный план: специальность, группа, экзамен и зачёт в 3 семестре, студенты."""
    spec = Specialty(code="09.03.04", name="Программная инженерия")
    db.add(spec)
    db.flush()
    group = StudyGroup(name="241-321", specialty_id=spec.id)
    databases = Discipline(name="Базы данных")
    sport = Discipline(name="Физическая культура")
    db.add_all([group, databases, sport])
    db.flush()
    exam = CurriculumItem(specialty_id=spec.id, discipline_id=databases.id, semester=3, hours=144, control_form="exam")
    credit = CurriculumItem(specialty_id=spec.id, discipline_id=sport.id, semester=3, hours=72, control_form="credit")
    students = [
        Student(last_name="Иванов", first_name="Иван", admission_year=2024, study_form="full_time", group_id=group.id),
        Student(last_name="Петрова", first_name="Анна", admission_year=2024, study_form="full_time", group_id=group.id),
        Student(last_name="Сидоров", first_name="Олег", admission_year=2023, study_form="evening", group_id=group.id),
        Student(last_name="Козлова", first_name="Мария", admission_year=2024, study_form="extramural", group_id=group.id),
        Student(
            last_name="Орлов", first_name="Пётр", admission_year=2024, study_form="full_time",
            group_id=group.id, is_active=False,
        ),
    ]
    db.add_all([exam, credit, *students])
    db.commit()
    return {
        "specialty": spec, "group": group, "databases": databases, "sport": sport,
        "exam": exam, "credit": credit, "students": students, "expelled": students[4],
    }


@pytest.fixture()
def client(db) -> TestClient:  # pylint: disable=redefined-outer-name,unused-argument
    """HTTP-клиент приложения; зависит от db, чтобы данные теста очищались после него."""
    with TestClient(app) as c:
        yield c


def auth(role: str) -> tuple[str, str]:
    """Учётные данные для заголовка Basic (REST API)."""
    return role, PASSWORD
