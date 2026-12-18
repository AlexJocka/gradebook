--liquibase formatted sql

--changeset bolbot:002-indexes
--comment: Версия 0.3.1: индексы для частых выборок. grade(curriculum_item_id): оценки по строке
--comment: учебного плана (запрет смены формы отчётности, справка Ф2); student(group_id): список
--comment: и справка Ф1 по группе; audit_log(created_at): журнал событий Ф7 по дате.
--preconditions onFail:MARK_RAN
--precondition-sql-check expectedResult:0 SELECT count(1) FROM pg_indexes WHERE schemaname = 'public' AND indexname IN ('ix_grade_curriculum_item_id', 'ix_student_group_id', 'ix_audit_log_created_at')
CREATE INDEX ix_grade_curriculum_item_id ON grade (curriculum_item_id);
CREATE INDEX ix_student_group_id ON student (group_id);
CREATE INDEX ix_audit_log_created_at ON audit_log (created_at);
--rollback DROP INDEX ix_audit_log_created_at;
--rollback DROP INDEX ix_student_group_id;
--rollback DROP INDEX ix_grade_curriculum_item_id;
