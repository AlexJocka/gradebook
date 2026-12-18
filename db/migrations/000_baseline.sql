--liquibase formatted sql

--changeset bolbot:000-baseline
--comment: Исходная схема БД версии 0.2.0 (до перехода на миграции Liquibase). На существующих БД
--comment: таблицы уже созданы приложением, поэтому изменение только отмечается как выполненное.
--preconditions onFail:MARK_RAN
--precondition-sql-check expectedResult:0 SELECT count(1) FROM information_schema.tables WHERE table_schema = 'public' AND table_name = 'student'
CREATE TABLE public.app_user (
    id integer NOT NULL,
    login character varying(64) NOT NULL,
    password_hash character varying(255) NOT NULL,
    full_name character varying(255) NOT NULL,
    role character varying(16) NOT NULL,
    is_blocked boolean NOT NULL,
    failed_attempts smallint NOT NULL,
    locked_until timestamp with time zone,
    CONSTRAINT ck_app_user_role CHECK (((role)::text = ANY ((ARRAY['admin'::character varying, 'methodist'::character varying, 'teacher'::character varying])::text[])))
);

CREATE SEQUENCE public.app_user_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

ALTER SEQUENCE public.app_user_id_seq OWNED BY public.app_user.id;

CREATE TABLE public.audit_log (
    id bigint NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    user_id integer,
    action character varying(32) NOT NULL,
    entity character varying(64),
    entity_id integer,
    details jsonb
);

CREATE SEQUENCE public.audit_log_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

ALTER SEQUENCE public.audit_log_id_seq OWNED BY public.audit_log.id;

CREATE TABLE public.curriculum_item (
    id integer NOT NULL,
    specialty_id integer NOT NULL,
    discipline_id integer NOT NULL,
    semester smallint NOT NULL,
    hours smallint NOT NULL,
    control_form character varying(8) NOT NULL,
    CONSTRAINT ck_curriculum_control_form CHECK (((control_form)::text = ANY ((ARRAY['exam'::character varying, 'credit'::character varying])::text[]))),
    CONSTRAINT ck_curriculum_hours CHECK (((hours >= 1) AND (hours <= 1000))),
    CONSTRAINT ck_curriculum_semester CHECK (((semester >= 1) AND (semester <= 12)))
);

CREATE SEQUENCE public.curriculum_item_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

ALTER SEQUENCE public.curriculum_item_id_seq OWNED BY public.curriculum_item.id;

CREATE TABLE public.discipline (
    id integer NOT NULL,
    name character varying(255) NOT NULL
);

CREATE SEQUENCE public.discipline_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

ALTER SEQUENCE public.discipline_id_seq OWNED BY public.discipline.id;

CREATE TABLE public.grade (
    id integer NOT NULL,
    academic_year character varying(9) NOT NULL,
    student_id integer NOT NULL,
    curriculum_item_id integer NOT NULL,
    result character varying(8) NOT NULL,
    graded_on date NOT NULL,
    teacher_id integer,
    CONSTRAINT ck_grade_result CHECK (((result)::text = ANY ((ARRAY['5'::character varying, '4'::character varying, '3'::character varying, '2'::character varying, 'pass'::character varying, 'fail'::character varying])::text[])))
);

CREATE SEQUENCE public.grade_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

ALTER SEQUENCE public.grade_id_seq OWNED BY public.grade.id;

CREATE TABLE public.specialty (
    id integer NOT NULL,
    code character varying(16) NOT NULL,
    name character varying(255) NOT NULL
);

CREATE SEQUENCE public.specialty_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

ALTER SEQUENCE public.specialty_id_seq OWNED BY public.specialty.id;

CREATE TABLE public.student (
    id integer NOT NULL,
    last_name character varying(100) NOT NULL,
    first_name character varying(100) NOT NULL,
    middle_name character varying(100),
    admission_year smallint NOT NULL,
    study_form character varying(16) NOT NULL,
    group_id integer NOT NULL,
    is_active boolean NOT NULL,
    CONSTRAINT ck_student_admission_year CHECK (((admission_year >= 1990) AND (admission_year <= 2100))),
    CONSTRAINT ck_student_study_form CHECK (((study_form)::text = ANY ((ARRAY['full_time'::character varying, 'evening'::character varying, 'extramural'::character varying])::text[])))
);

CREATE SEQUENCE public.student_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

ALTER SEQUENCE public.student_id_seq OWNED BY public.student.id;

CREATE TABLE public.study_group (
    id integer NOT NULL,
    name character varying(32) NOT NULL,
    specialty_id integer NOT NULL
);

CREATE SEQUENCE public.study_group_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

ALTER SEQUENCE public.study_group_id_seq OWNED BY public.study_group.id;

ALTER TABLE ONLY public.app_user ALTER COLUMN id SET DEFAULT nextval('public.app_user_id_seq'::regclass);

ALTER TABLE ONLY public.audit_log ALTER COLUMN id SET DEFAULT nextval('public.audit_log_id_seq'::regclass);

ALTER TABLE ONLY public.curriculum_item ALTER COLUMN id SET DEFAULT nextval('public.curriculum_item_id_seq'::regclass);

ALTER TABLE ONLY public.discipline ALTER COLUMN id SET DEFAULT nextval('public.discipline_id_seq'::regclass);

ALTER TABLE ONLY public.grade ALTER COLUMN id SET DEFAULT nextval('public.grade_id_seq'::regclass);

ALTER TABLE ONLY public.specialty ALTER COLUMN id SET DEFAULT nextval('public.specialty_id_seq'::regclass);

ALTER TABLE ONLY public.student ALTER COLUMN id SET DEFAULT nextval('public.student_id_seq'::regclass);

ALTER TABLE ONLY public.study_group ALTER COLUMN id SET DEFAULT nextval('public.study_group_id_seq'::regclass);

ALTER TABLE ONLY public.app_user
    ADD CONSTRAINT app_user_login_key UNIQUE (login);

ALTER TABLE ONLY public.app_user
    ADD CONSTRAINT app_user_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.audit_log
    ADD CONSTRAINT audit_log_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.curriculum_item
    ADD CONSTRAINT curriculum_item_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.discipline
    ADD CONSTRAINT discipline_name_key UNIQUE (name);

ALTER TABLE ONLY public.discipline
    ADD CONSTRAINT discipline_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.grade
    ADD CONSTRAINT grade_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.specialty
    ADD CONSTRAINT specialty_code_key UNIQUE (code);

ALTER TABLE ONLY public.specialty
    ADD CONSTRAINT specialty_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.student
    ADD CONSTRAINT student_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.study_group
    ADD CONSTRAINT study_group_name_key UNIQUE (name);

ALTER TABLE ONLY public.study_group
    ADD CONSTRAINT study_group_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.curriculum_item
    ADD CONSTRAINT uq_curriculum_item UNIQUE (specialty_id, discipline_id, semester);

ALTER TABLE ONLY public.grade
    ADD CONSTRAINT uq_grade_student_item UNIQUE (student_id, curriculum_item_id);

ALTER TABLE ONLY public.audit_log
    ADD CONSTRAINT audit_log_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.app_user(id);

ALTER TABLE ONLY public.curriculum_item
    ADD CONSTRAINT curriculum_item_discipline_id_fkey FOREIGN KEY (discipline_id) REFERENCES public.discipline(id);

ALTER TABLE ONLY public.curriculum_item
    ADD CONSTRAINT curriculum_item_specialty_id_fkey FOREIGN KEY (specialty_id) REFERENCES public.specialty(id);

ALTER TABLE ONLY public.grade
    ADD CONSTRAINT grade_curriculum_item_id_fkey FOREIGN KEY (curriculum_item_id) REFERENCES public.curriculum_item(id);

ALTER TABLE ONLY public.grade
    ADD CONSTRAINT grade_student_id_fkey FOREIGN KEY (student_id) REFERENCES public.student(id);

ALTER TABLE ONLY public.grade
    ADD CONSTRAINT grade_teacher_id_fkey FOREIGN KEY (teacher_id) REFERENCES public.app_user(id);

ALTER TABLE ONLY public.student
    ADD CONSTRAINT student_group_id_fkey FOREIGN KEY (group_id) REFERENCES public.study_group(id);

ALTER TABLE ONLY public.study_group
    ADD CONSTRAINT study_group_specialty_id_fkey FOREIGN KEY (specialty_id) REFERENCES public.specialty(id);
