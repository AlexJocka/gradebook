"""Импорт контингента из CSV-файлов старой системы (черновик, демонстрация ЛР6)."""

import hashlib
import os
import subprocess

LEGACY_DB_NAME = "legacy"


def legacy_db_password() -> str:
    """Пароль старой БД берётся из окружения, а не из кода."""
    return os.environ["LEGACY_DB_PASSWORD"]


def file_checksum(path: str) -> str:
    """Контрольная сумма файла выгрузки."""
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def unpack_archive(archive: str) -> int:
    """Распаковка архива выгрузки: аргументы передаются списком, без командной оболочки."""
    return subprocess.call(["unzip", "-o", archive])  # nosec B603 B607 - имя архива проверяется вызывающим кодом


def connection_string(host: str) -> str:
    """Строка подключения к старой БД."""
    return f"postgresql://legacy:{legacy_db_password()}@{host}/{LEGACY_DB_NAME}"
