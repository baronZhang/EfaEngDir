-- ============================================================
-- Migration 011: Validate reading_content Schema (Phase 4)
-- Idempotent: ensures indexes and comments exist.
-- ============================================================

-- 1. Ensure indexes exist on key FK columns
CREATE INDEX IF NOT EXISTS idx_reading_content_lesson
  ON reading_content(lesson_id);

CREATE INDEX IF NOT EXISTS idx_reading_content_unit
  ON reading_content(unit_id);

CREATE INDEX IF NOT EXISTS idx_reading_content_cefr_level
  ON reading_content(cefr_level_id);

-- 2. Ensure table comment exists clarifying separation from extension_reading
COMMENT ON TABLE reading_content
  IS 'Curated reading passages for lessons. Distinct from extension_reading (GSE raw data). Schema-only in Phase 4.';
