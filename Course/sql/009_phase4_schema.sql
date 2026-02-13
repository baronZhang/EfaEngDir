-- ============================================================
-- Migration 009: Phase 4 — Course Optimization Schema
-- New tables, ALTER statements, and lesson_vocabulary backup.
-- Idempotent: uses IF NOT EXISTS / IF EXISTS guards throughout.
-- ============================================================

-- ============================================================
-- 0. BACKUP: lesson_vocabulary → lesson_vocabulary_backup_phase3
--    MUST be the FIRST operation (irreversible rebuild comes later).
--    Guard: only create if backup table does not already exist.
-- ============================================================
DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.tables
    WHERE table_schema = 'public'
      AND table_name = 'lesson_vocabulary_backup_phase3'
  ) THEN
    CREATE TABLE lesson_vocabulary_backup_phase3
      AS SELECT * FROM lesson_vocabulary;
  END IF;
END
$$;

COMMENT ON TABLE lesson_vocabulary_backup_phase3
  IS 'Snapshot of lesson_vocabulary taken before Phase 4 vocabulary redistribution (5017 rows expected).';

-- ============================================================
-- 1. FIX: user_vocabulary_mastery UUID bug
--    gse_vocabulary_id and evp_word_sense_id were created as
--    INTEGER (see live DB) but should be UUID. Table has 0 rows
--    so the cast is safe with no USING clause needed.
-- ============================================================
DO $$
BEGIN
  -- Fix gse_vocabulary_id: integer → uuid
  IF EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_name = 'user_vocabulary_mastery'
      AND column_name = 'gse_vocabulary_id'
      AND udt_name != 'uuid'
  ) THEN
    ALTER TABLE user_vocabulary_mastery
      ALTER COLUMN gse_vocabulary_id TYPE uuid USING NULL;
  END IF;

  -- Fix evp_word_sense_id: integer → uuid
  IF EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_name = 'user_vocabulary_mastery'
      AND column_name = 'evp_word_sense_id'
      AND udt_name != 'uuid'
  ) THEN
    ALTER TABLE user_vocabulary_mastery
      ALTER COLUMN evp_word_sense_id TYPE uuid USING NULL;
  END IF;
END
$$;

-- ============================================================
-- 2. NEW TABLE: english_courses
--    Top-level course entity (separate from `courses` which
--    holds Go/Flutter/go-zero programming courses).
-- ============================================================
CREATE TABLE IF NOT EXISTS english_courses (
  id          UUID        DEFAULT gen_random_uuid() PRIMARY KEY,
  name        VARCHAR(255) NOT NULL,
  description TEXT,
  cefr_level_range VARCHAR(20),
  created_at  TIMESTAMPTZ DEFAULT NOW(),
  updated_at  TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- 3. ALTER: modules — add english_course_id FK (nullable)
--    Nullable so existing 48 rows are unaffected until backfill.
-- ============================================================
ALTER TABLE modules
  ADD COLUMN IF NOT EXISTS english_course_id UUID REFERENCES english_courses(id);

-- ============================================================
-- 4. NEW TABLE: reading_content
--    Schema-only in Phase 4 — no content rows generated.
--    DISTINCT from extension_reading (which is GSE extension data).
-- ============================================================
CREATE TABLE IF NOT EXISTS reading_content (
  id               UUID          DEFAULT gen_random_uuid() PRIMARY KEY,
  lesson_id        INTEGER       REFERENCES lessons(id),
  unit_id          INTEGER       REFERENCES units(id),
  cefr_level_id    INTEGER       REFERENCES cefr_levels(id),
  title            VARCHAR(500),
  content_text     TEXT,
  word_count       INTEGER,
  topic_id         INTEGER       REFERENCES topics(id),
  difficulty_score NUMERIC(5,2),
  source_type      VARCHAR(50)   DEFAULT 'generated',
  created_at       TIMESTAMPTZ   DEFAULT NOW()
);

COMMENT ON TABLE reading_content
  IS 'Curated reading passages for lessons. Distinct from extension_reading (GSE raw data). Schema-only in Phase 4.';

-- ============================================================
-- 5. NEW TABLE: curriculum_paths
--    Learner path definitions (e.g. "Speak for life",
--    "Grammar for tests").
-- ============================================================
CREATE TABLE IF NOT EXISTS curriculum_paths (
  id          UUID         DEFAULT gen_random_uuid() PRIMARY KEY,
  name        VARCHAR(255) NOT NULL,
  slug        VARCHAR(100) UNIQUE NOT NULL,
  description TEXT,
  focus_type  VARCHAR(50)  NOT NULL,
  created_at  TIMESTAMPTZ  DEFAULT NOW()
);

-- ============================================================
-- 6. NEW TABLE: path_nodes
--    Ordered nodes within a curriculum path, linking to
--    lessons/units/modules.
-- ============================================================
CREATE TABLE IF NOT EXISTS path_nodes (
  id          UUID         DEFAULT gen_random_uuid() PRIMARY KEY,
  path_id     UUID         NOT NULL REFERENCES curriculum_paths(id),
  lesson_id   INTEGER      REFERENCES lessons(id),
  unit_id     INTEGER      REFERENCES units(id),
  module_id   INTEGER      REFERENCES modules(id),
  node_type   VARCHAR(50)  NOT NULL,
  order_index INTEGER      NOT NULL,
  is_optional BOOLEAN      DEFAULT FALSE,
  created_at  TIMESTAMPTZ  DEFAULT NOW()
);

-- ============================================================
-- 7. NEW TABLE: lesson_variants
--    Path-specific lesson variants (how a lesson is presented
--    within a specific curriculum path).
-- ============================================================
CREATE TABLE IF NOT EXISTS lesson_variants (
  id             UUID         DEFAULT gen_random_uuid() PRIMARY KEY,
  lesson_id      INTEGER      NOT NULL REFERENCES lessons(id),
  path_id        UUID         NOT NULL REFERENCES curriculum_paths(id),
  variant_type   VARCHAR(50)  NOT NULL,
  practice_focus VARCHAR(100),
  description    TEXT,
  created_at     TIMESTAMPTZ  DEFAULT NOW(),
  UNIQUE(lesson_id, path_id)
);

-- ============================================================
-- INDEXES on FK and query columns
-- (follows idx_<table>_<column> naming convention from 003)
-- ============================================================

-- english_courses: no FK indexes needed (UUID PK only)

-- modules.english_course_id
CREATE INDEX IF NOT EXISTS idx_modules_english_course
  ON modules(english_course_id);

-- reading_content
CREATE INDEX IF NOT EXISTS idx_reading_content_lesson
  ON reading_content(lesson_id);
CREATE INDEX IF NOT EXISTS idx_reading_content_unit
  ON reading_content(unit_id);
CREATE INDEX IF NOT EXISTS idx_reading_content_cefr_level
  ON reading_content(cefr_level_id);
CREATE INDEX IF NOT EXISTS idx_reading_content_topic
  ON reading_content(topic_id);
CREATE INDEX IF NOT EXISTS idx_reading_content_source_type
  ON reading_content(source_type);

-- curriculum_paths: slug has UNIQUE (implicit index)

-- path_nodes
CREATE INDEX IF NOT EXISTS idx_path_nodes_path
  ON path_nodes(path_id);
CREATE INDEX IF NOT EXISTS idx_path_nodes_lesson
  ON path_nodes(lesson_id);
CREATE INDEX IF NOT EXISTS idx_path_nodes_unit
  ON path_nodes(unit_id);
CREATE INDEX IF NOT EXISTS idx_path_nodes_module
  ON path_nodes(module_id);
CREATE INDEX IF NOT EXISTS idx_path_nodes_order
  ON path_nodes(path_id, order_index);

-- lesson_variants
CREATE INDEX IF NOT EXISTS idx_lesson_variants_lesson
  ON lesson_variants(lesson_id);
CREATE INDEX IF NOT EXISTS idx_lesson_variants_path
  ON lesson_variants(path_id);
