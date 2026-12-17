# Схема базы данных GradeBook

| Путь | Содержимое |
|---|---|
| `schema.sql` | Актуальная схема БД (только структура, без данных), выгруженная штатным средством СУБД `pg_dump --schema-only` с TEST-стенда |
| `migrations/` | SQL-скрипты изменения схемы по версиям приложения, в порядке номеров |
| `sqlcheck-allow.txt` | Антипаттерны sqlcheck уровня HIGH, принятые командой, с обоснованием |

## Правила

1. Любое изменение структуры БД оформляется новым файлом в `migrations/` с очередным номером
   (`002_...sql`, `003_...sql`), изменённые ранее файлы не правятся.
2. Скрипты пишутся в формате Liquibase formatted SQL: заголовок `--changeset`, предусловие
   (повторный запуск не ломает схему) и `--rollback` для отката. Файл остаётся обычным SQL
   и может быть выполнен вручную через `psql`.
3. После применения изменения на TEST-стенде схема выгружается заново и сохраняется в `schema.sql`:

   ```bash
   docker exec gradebook_db pg_dump -U gradebook -d gradebook --schema-only \
     --no-owner --no-privileges --restrict-key=gradebook > db/schema.sql
   ```

4. Все SQL-файлы каталога проверяются в TeamCity шагом SQL check (sqlcheck) в каждой ветке.

## Ручное применение миграции на стенде

```bash
docker exec -i gradebook_db psql -U gradebook -d gradebook -v ON_ERROR_STOP=1 \
  < db/migrations/001_student_record_book_no.sql
```
