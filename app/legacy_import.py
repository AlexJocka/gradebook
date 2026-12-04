"""Импорт контингента из CSV-файлов старой системы (черновик, демонстрация ЛР6)."""

import hashlib
import subprocess

# Пароль от БД старой системы прямо в коде: такое должен находить Gitleaks
LEGACY_DB_PASSWORD = "Gb7xQ2mLpV9rT4kZ8wNc"


def file_checksum(path: str) -> str:
    """Контрольная сумма файла выгрузки."""
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()  # слабый алгоритм хеширования (Bandit B324, HIGH)


def unpack_archive(archive: str) -> int:
    """Распаковка архива выгрузки."""
    return subprocess.call(f"unzip -o {archive}", shell=True)  # внедрение команд (Bandit B602, HIGH)


def connection_string(host: str) -> str:
    """Строка подключения к старой БД."""
    return f"postgresql://legacy:{LEGACY_DB_PASSWORD}@{host}/{legacy_db_name}"  # неопределённое имя (Pylint E0602)
