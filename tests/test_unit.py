"""Юнит-тесты: отдельные модули без HTTP и без обращения к СУБД."""

import bcrypt
import pytest

from app import errors, hooks
from app.models import Base, Student
from app.security import hash_password, verify_password
from app.services import _check_result


# ---------- app.security: хранение паролей (Ф5, п. 4.1.8 ТЗ) ----------
def test_password_is_hashed_and_verified():
    hashed = hash_password("Secret-123")
    assert hashed != "Secret-123"
    assert hashed.startswith("$2")  # формат bcrypt
    assert verify_password("Secret-123", hashed)


def test_wrong_password_is_rejected():
    hashed = bcrypt.hashpw(b"right-one", bcrypt.gensalt(rounds=4)).decode()
    assert not verify_password("wrong-one", hashed)


def test_broken_hash_does_not_raise():
    assert verify_password("anything", "not-a-bcrypt-hash") is False


# ---------- app.errors: коды пользовательских ситуаций (Ф6, таблица 5 ТЗ) ----------
@pytest.mark.parametrize(
    ("error_class", "code", "status"),
    [
        (errors.DisciplineNotInPlan, "GB-001", 422),
        (errors.InvalidResult, "GB-002", 422),
        (errors.DuplicateRecord, "GB-003", 409),
        (errors.StudentExpelled, "GB-004", 409),
        (errors.ControlFormLocked, "GB-005", 409),
        (errors.AccessDenied, "GB-006", 403),
        (errors.TooManyAttempts, "GB-007", 429),
        (errors.NotFound, "GB-008", 404),
    ],
)
def test_error_codes_match_specification(error_class, code, status):
    error = error_class("сообщение")
    assert error.code == code
    assert error.status_code == status


def test_error_serialized_for_api():
    error = errors.DuplicateRecord("Запись уже есть", grade_id=7)
    assert error.to_dict() == {"code": "GB-003", "message": "Запись уже есть", "details": {"grade_id": 7}}


# ---------- app.hooks: обработчики ситуаций (Ф6) ----------
@pytest.fixture()
def clean_hooks():
    saved = {code: list(funcs) for code, funcs in hooks._registry.items()}  # pylint: disable=protected-access
    hooks.clear()
    yield
    hooks.clear()
    hooks._registry.update(saved)  # pylint: disable=protected-access


def test_hooks_called_by_code_and_wildcard(clean_hooks):  # pylint: disable=unused-argument,redefined-outer-name
    calls = []
    hooks.on("GB-002")(lambda e, ctx: calls.append(("code", e.code)))
    hooks.on("*")(lambda e, ctx: calls.append(("any", ctx["path"])))
    hooks.on("GB-001")(lambda e, ctx: calls.append(("other", e.code)))

    hooks.fire(errors.InvalidResult("Недопустимая оценка"), {"path": "/api/grades"})

    assert calls == [("code", "GB-002"), ("any", "/api/grades")]


def test_failing_hook_does_not_break_others(clean_hooks):  # pylint: disable=unused-argument,redefined-outer-name
    calls = []

    def broken(_error, _ctx):
        raise RuntimeError("сбой обработчика")

    hooks.on("GB-007")(broken)
    hooks.on("GB-007")(lambda e, ctx: calls.append(e.code))

    hooks.fire(errors.TooManyAttempts("Блокировка"), {})

    assert calls == ["GB-007"]


# ---------- app.services: правило допустимых оценок (Ф4) ----------
class _Item:
    def __init__(self, control_form):
        self.control_form = control_form


@pytest.mark.parametrize(("form", "result"), [("exam", "5"), ("exam", "2"), ("credit", "pass"), ("credit", "fail")])
def test_allowed_results(form, result):
    _check_result(_Item(form), result)  # не должно быть исключения


@pytest.mark.parametrize(("form", "result"), [("exam", "pass"), ("credit", "5")])
def test_forbidden_results(form, result):
    with pytest.raises(errors.InvalidResult):
        _check_result(_Item(form), result)


# ---------- app.models ----------
def test_student_full_name_without_middle_name():
    assert Student(last_name="Иванов", first_name="Иван").full_name == "Иванов Иван"
    assert Student(last_name="Иванов", first_name="Иван", middle_name="Иванович").full_name == "Иванов Иван Иванович"


def test_model_matches_db_migrations():
    """Имена индексов и ограничений модели совпадают с миграциями db/migrations (001, 002)."""
    indexes = {ix.name for table in Base.metadata.tables.values() for ix in table.indexes}
    assert {"ix_grade_curriculum_item_id", "ix_student_group_id", "ix_audit_log_created_at"} <= indexes
    student = Base.metadata.tables["student"]
    assert "uq_student_record_book_no" in {c.name for c in student.constraints}
    assert student.c.record_book_no.type.length == 16 and student.c.record_book_no.nullable
