-- ============================================================
-- Migration 010: Phase 4 — Populate English Course Entity
-- Idempotent: uses WHERE NOT EXISTS and NULL guards.
-- ============================================================

BEGIN;

-- 1. Insert exactly one english course (EFA English Course, A1-C2)
--    Guard: only insert if it doesn't already exist by name.
INSERT INTO english_courses (name, description, cefr_level_range)
SELECT 'EFA English Course', 'Core English course covering all levels A1-C2.', 'A1-C2'
WHERE NOT EXISTS (
    SELECT 1 FROM english_courses WHERE name = 'EFA English Course'
);

-- 2. Update all existing modules to set english_course_id
--    Guard: only update modules where english_course_id is NULL.
UPDATE modules
SET english_course_id = (SELECT id FROM english_courses WHERE name = 'EFA English Course')
WHERE english_course_id IS NULL;

COMMIT;
