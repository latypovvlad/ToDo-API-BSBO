-- Выполнить в SQL Editor существующего проекта Supabase.
-- Без удаления данных, старые сроки неизвестны, поэтому остаются NULL.
BEGIN;
ALTER TABLE public.tasks ADD COLUMN IF NOT EXISTS deadline_at DATE;
COMMIT;
SELECT id, title, deadline_at FROM public.tasks ORDER BY id;
