-- Для нового проекта; для существующей БД используйте migrate_deadline.sql.
BEGIN;
CREATE TABLE IF NOT EXISTS public.tasks (
    id SERIAL PRIMARY KEY,
    title VARCHAR(256) NOT NULL,
    description TEXT,
    is_important BOOLEAN NOT NULL DEFAULT FALSE,
    quadrant VARCHAR(2) NOT NULL,
    completed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ,
    deadline_at DATE,
    CONSTRAINT ck_tasks_quadrant CHECK (quadrant IN ('Q1', 'Q2', 'Q3', 'Q4'))
);
ALTER TABLE public.tasks ADD COLUMN IF NOT EXISTS deadline_at DATE;
ALTER TABLE public.tasks ENABLE ROW LEVEL SECURITY;

-- Новые демонстрационные записи получают учебные сроки.
-- Уже существующие задачи и их сроки не изменяются.
WITH seed(title, description, important, quadrant, completed, offset_days) AS (
 VALUES
 ('Завершить проект по FastAPI','Подготовить API к сдаче практической работы',TRUE,'Q1',FALSE,2),
 ('Спланировать учебный проект','Составить план работы на неделю: лекция и подготовка материалов',TRUE,'Q2',FALSE,7),
 ('Ответить на электронные письма','Разобрать входящие сообщения',FALSE,'Q3',TRUE,1),
 ('Посмотреть развлекательный сериал','Отдых после занятий',FALSE,'Q4',FALSE,10),
 ('Сдать отчет по интеграциям','Подготовить документацию к дедлайну',TRUE,'Q1',FALSE,3),
 ('Изучить SQLAlchemy','Разобраться с ORM и сессиями',TRUE,'Q2',FALSE,6),
 ('Ответить на рабочее сообщение','Уточнить время встречи',FALSE,'Q3',TRUE,0),
 ('Посмотреть обзор нового фильма',NULL,FALSE,'Q4',FALSE,8)
)
INSERT INTO public.tasks(title,description,is_important,quadrant,completed,completed_at,deadline_at)
SELECT s.title,s.description,s.important,s.quadrant,s.completed,
       CASE WHEN s.completed THEN now() ELSE NULL END,
       (now() AT TIME ZONE 'Europe/Moscow')::date + s.offset_days
FROM seed s WHERE NOT EXISTS (SELECT 1 FROM public.tasks t WHERE t.title=s.title);
COMMIT;
SELECT id,title,deadline_at,completed FROM public.tasks ORDER BY id;
