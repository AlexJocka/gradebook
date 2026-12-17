--liquibase formatted sql

--changeset bolbot:001-student-record-book-no
--comment: Версия 0.3.0: номер зачётной книжки студента (уникальный, необязательный)
--preconditions onFail:MARK_RAN
--precondition-sql-check expectedResult:0 SELECT count(1) FROM information_schema.columns WHERE table_name = 'student' AND column_name = 'record_book_no'
ALTER TABLE student ADD COLUMN record_book_no varchar(16);
ALTER TABLE student ADD CONSTRAINT uq_student_record_book_no UNIQUE (record_book_no);
--rollback ALTER TABLE student DROP CONSTRAINT uq_student_record_book_no;
--rollback ALTER TABLE student DROP COLUMN record_book_no;
