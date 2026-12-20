-- Выполнить в SQL Editor проекта Supabase.
-- Скрипт не удаляет существующие таблицы или задачи.
BEGIN;

CREATE TABLE IF NOT EXISTS public.tasks (
    id SERIAL PRIMARY KEY,
    title VARCHAR(256) NOT NULL,
    description TEXT,
    is_important BOOLEAN NOT NULL DEFAULT FALSE,
    is_urgent BOOLEAN NOT NULL DEFAULT FALSE,
    quadrant VARCHAR(2) NOT NULL,
    completed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    completed_at TIMESTAMP WITH TIME ZONE,
    CONSTRAINT ck_tasks_quadrant CHECK (quadrant IN ('Q1', 'Q2', 'Q3', 'Q4'))
);

-- Таблица не должна быть общедоступной через Data API.
ALTER TABLE public.tasks ENABLE ROW LEVEL SECURITY;

-- 4 исходные задачи проекта плюс 4 новые.
-- Повторный запуск не вставляет очередную запись с тем же названием.
WITH seed(title, description, is_important, is_urgent, quadrant, completed) AS (
    VALUES
        ('Завершить проект по FastAPI',
         'Подготовить API к сдаче практической работы', TRUE, TRUE, 'Q1', FALSE),
        ('Спланировать учебный проект',
         'Составить план работы на неделю: лекция и подготовка материалов', TRUE, FALSE, 'Q2', FALSE),
        ('Ответить на электронные письма',
         'Разобрать входящие сообщения', FALSE, TRUE, 'Q3', TRUE),
        ('Посмотреть развлекательный сериал',
         'Отдых после занятий', FALSE, FALSE, 'Q4', FALSE),
        ('Сдать отчет по интеграциям',
         'Подготовить документацию к дедлайну', TRUE, TRUE, 'Q1', FALSE),
        ('Изучить SQLAlchemy',
         'Разобраться с ORM и сессиями', TRUE, FALSE, 'Q2', FALSE),
        ('Ответить на рабочее сообщение',
         'Уточнить время встречи', FALSE, TRUE, 'Q3', TRUE),
        ('Посмотреть обзор нового фильма',
         NULL, FALSE, FALSE, 'Q4', FALSE)
)
INSERT INTO public.tasks
    (title, description, is_important, is_urgent, quadrant, completed, completed_at)
SELECT s.title, s.description, s.is_important, s.is_urgent, s.quadrant, s.completed,
       CASE WHEN s.completed THEN now() ELSE NULL END
FROM seed s
WHERE NOT EXISTS (
    SELECT 1 FROM public.tasks t WHERE t.title = s.title
);

COMMIT;

SELECT id, title, quadrant, completed, created_at, completed_at
FROM public.tasks ORDER BY id;

SELECT quadrant, COUNT(*) AS total
FROM public.tasks GROUP BY quadrant ORDER BY quadrant;

SELECT COUNT(*) AS total_tasks FROM public.tasks;
