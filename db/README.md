# Схема базы данных GradeBook

| Путь | Содержимое |
|---|---|
| `schema.sql` | Актуальная схема БД (только структура, без данных), выгруженная штатным средством СУБД `pg_dump --schema-only` с TEST-стенда |
| `changelog.yaml` | Главный журнал изменений Liquibase: подключает все скрипты каталога `migrations/` в порядке имён |
| `migrations/` | SQL-скрипты изменения схемы по версиям приложения (`000_baseline.sql` описывает схему версии 0.2.0) |
| `sqlcheck-allow.txt` | Антипаттерны sqlcheck уровня HIGH, принятые командой, с обоснованием |

## Правила

1. Любое изменение структуры БД оформляется новым файлом в `migrations/` с очередным номером
   (`002_...sql`, `003_...sql`), изменённые ранее файлы не правятся: Liquibase хранит их
   контрольные суммы в таблице `databasechangelog`.
2. Скрипты пишутся в формате Liquibase formatted SQL: заголовок `--changeset`, предусловие
   (повторный запуск не ломает схему, изменение, внесённое вручную, отмечается как выполненное)
   и `--rollback` для отката. Файл остаётся обычным SQL и может быть выполнен вручную через `psql`.
3. После применения изменения на TEST-стенде схема выгружается заново и сохраняется в `schema.sql`:

   ```bash
   docker exec gradebook_db pg_dump -U gradebook -d gradebook --schema-only --no-owner \
     --no-privileges --restrict-key=gradebook --exclude-table='databasechangelog*' > db/schema.sql
   ```

4. Все SQL-файлы каталога проверяются в TeamCity шагом SQL check (sqlcheck) в каждой ветке.

## Применение изменений схемы

- **Ветка dev** (конфигурация GradeBook_Build, шаг «DB schema: test → stage»): Liquibase применяет
  журнал к БД TEST-стенда, сверяет схемы TEST и STAGE, применяет недостающие изменения к STAGE
  и повторной сверкой проверяет, что схемы идентичны. Только после этого обновляется приложение.
- **Ветка prod** (конфигурация GradeBook_Prod): перед изменениями делается резервная копия БД
  PROD (`pg_dump`, каталог `~/gradebook-deploy/backups` на стенде), затем схема PROD
  приводится к схеме STAGE тем же способом.

Ручное применение одного скрипта на стенде:

```bash
docker exec -i gradebook_db psql -U gradebook -d gradebook -v ON_ERROR_STOP=1 \
  < db/migrations/001_student_record_book_no.sql
```
