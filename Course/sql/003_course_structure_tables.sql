-- ============================================================
-- Migration 003: Course Structure Tables
-- Task 3: 数据库 Schema 设计 + 建表
-- Idempotent: uses CREATE TABLE IF NOT EXISTS + ON CONFLICT DO NOTHING
-- ============================================================

-- ============================================================
-- 1. CEFR Levels table
-- ============================================================
CREATE TABLE IF NOT EXISTS cefr_levels (
  id SERIAL PRIMARY KEY,
  code VARCHAR(5) NOT NULL UNIQUE,
  name VARCHAR(50) NOT NULL,
  sort_order INTEGER NOT NULL,
  gse_range_low INTEGER,
  gse_range_high INTEGER,
  description TEXT
);

-- ============================================================
-- 2. CEFR Sub-levels table
-- ============================================================
CREATE TABLE IF NOT EXISTS cefr_sub_levels (
  id SERIAL PRIMARY KEY,
  code VARCHAR(10) NOT NULL UNIQUE,
  parent_level_id INTEGER REFERENCES cefr_levels(id),
  sort_order INTEGER NOT NULL,
  gse_range_low INTEGER,
  gse_range_high INTEGER
);

-- ============================================================
-- 3. Topics table (GSE L1 topics)
-- ============================================================
CREATE TABLE IF NOT EXISTS topics (
  id SERIAL PRIMARY KEY,
  name VARCHAR(200) NOT NULL,
  slug VARCHAR(200) NOT NULL UNIQUE,
  gse_topic_id INTEGER,
  sort_order INTEGER
);

-- ============================================================
-- 4. Units table
-- ============================================================
CREATE TABLE IF NOT EXISTS units (
  id SERIAL PRIMARY KEY,
  cefr_level_id INTEGER NOT NULL REFERENCES cefr_levels(id),
  topic_id INTEGER REFERENCES topics(id),
  title VARCHAR(200) NOT NULL,
  description TEXT,
  sort_order INTEGER NOT NULL,
  sub_level_code VARCHAR(10),
  gse_learning_objective_id UUID,
  estimated_duration_minutes INTEGER DEFAULT 30,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- 5. Lessons table
-- ============================================================
CREATE TABLE IF NOT EXISTS lessons (
  id SERIAL PRIMARY KEY,
  unit_id INTEGER NOT NULL REFERENCES units(id),
  title VARCHAR(200) NOT NULL,
  description TEXT,
  sort_order INTEGER NOT NULL,
  lesson_type VARCHAR(20) DEFAULT 'learning',
  estimated_duration_minutes INTEGER DEFAULT 5,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- 6. Lesson-Vocabulary association table
-- ============================================================
CREATE TABLE IF NOT EXISTS lesson_vocabulary (
  id SERIAL PRIMARY KEY,
  lesson_id INTEGER NOT NULL REFERENCES lessons(id),
  evp_word_sense_id UUID,
  gse_vocabulary_id UUID,
  sort_order INTEGER NOT NULL,
  is_new BOOLEAN DEFAULT TRUE,
  UNIQUE(lesson_id, evp_word_sense_id),
  UNIQUE(lesson_id, gse_vocabulary_id)
);

-- ============================================================
-- 7. Lesson-Grammar association table
-- ============================================================
CREATE TABLE IF NOT EXISTS lesson_grammar (
  id SERIAL PRIMARY KEY,
  lesson_id INTEGER NOT NULL REFERENCES lessons(id),
  egp_grammar_item_id UUID,
  sort_order INTEGER NOT NULL,
  is_new BOOLEAN DEFAULT TRUE,
  UNIQUE(lesson_id, egp_grammar_item_id)
);

-- ============================================================
-- 8. Vocabulary Pool (supplementary vocabulary)
-- ============================================================
CREATE TABLE IF NOT EXISTS vocabulary_pool (
  id SERIAL PRIMARY KEY,
  cefr_level_id INTEGER NOT NULL REFERENCES cefr_levels(id),
  topic_id INTEGER REFERENCES topics(id),
  gse_vocabulary_id UUID,
  evp_word_sense_id UUID,
  pool_type VARCHAR(20) DEFAULT 'supplementary',
  gse_score INTEGER,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- INDEXES on FK and query columns
-- ============================================================
CREATE INDEX IF NOT EXISTS idx_cefr_sub_levels_parent ON cefr_sub_levels(parent_level_id);

CREATE INDEX IF NOT EXISTS idx_units_cefr_level ON units(cefr_level_id);
CREATE INDEX IF NOT EXISTS idx_units_topic ON units(topic_id);
CREATE INDEX IF NOT EXISTS idx_units_sort ON units(cefr_level_id, sort_order);

CREATE INDEX IF NOT EXISTS idx_lessons_unit ON lessons(unit_id);
CREATE INDEX IF NOT EXISTS idx_lessons_sort ON lessons(unit_id, sort_order);
CREATE INDEX IF NOT EXISTS idx_lessons_type ON lessons(lesson_type);

CREATE INDEX IF NOT EXISTS idx_lesson_vocab_lesson ON lesson_vocabulary(lesson_id);
CREATE INDEX IF NOT EXISTS idx_lesson_vocab_evp ON lesson_vocabulary(evp_word_sense_id);
CREATE INDEX IF NOT EXISTS idx_lesson_vocab_gse ON lesson_vocabulary(gse_vocabulary_id);

CREATE INDEX IF NOT EXISTS idx_lesson_grammar_lesson ON lesson_grammar(lesson_id);
CREATE INDEX IF NOT EXISTS idx_lesson_grammar_egp ON lesson_grammar(egp_grammar_item_id);

CREATE INDEX IF NOT EXISTS idx_vocab_pool_level ON vocabulary_pool(cefr_level_id);
CREATE INDEX IF NOT EXISTS idx_vocab_pool_topic ON vocabulary_pool(topic_id);
CREATE INDEX IF NOT EXISTS idx_vocab_pool_gse_score ON vocabulary_pool(gse_score);
CREATE INDEX IF NOT EXISTS idx_vocab_pool_type ON vocabulary_pool(pool_type);

-- ============================================================
-- SEED DATA: CEFR Levels (6 rows)
-- GSE ranges: A1=22-29, A2=30-42, B1=43-58, B2=59-75, C1=76-84, C2=85-90
-- ============================================================
INSERT INTO cefr_levels (code, name, sort_order, gse_range_low, gse_range_high, description)
VALUES
  ('A1', 'Beginner',           1, 22, 29, 'Can understand and use familiar everyday expressions and very basic phrases.'),
  ('A2', 'Elementary',         2, 30, 42, 'Can understand sentences and frequently used expressions related to areas of most immediate relevance.'),
  ('B1', 'Intermediate',       3, 43, 58, 'Can understand the main points of clear standard input on familiar matters regularly encountered.'),
  ('B2', 'Upper Intermediate', 4, 59, 75, 'Can understand the main ideas of complex text on both concrete and abstract topics.'),
  ('C1', 'Advanced',           5, 76, 84, 'Can understand a wide range of demanding, longer texts, and recognise implicit meaning.'),
  ('C2', 'Proficiency',        6, 85, 90, 'Can understand with ease virtually everything heard or read.')
ON CONFLICT (code) DO NOTHING;

-- ============================================================
-- SEED DATA: CEFR Sub-levels (10 rows)
-- ============================================================
INSERT INTO cefr_sub_levels (code, parent_level_id, sort_order, gse_range_low, gse_range_high)
VALUES
  ('<A1', (SELECT id FROM cefr_levels WHERE code='A1'), 1,  10, 21),
  ('A1',  (SELECT id FROM cefr_levels WHERE code='A1'), 2,  22, 29),
  ('A2',  (SELECT id FROM cefr_levels WHERE code='A2'), 3,  30, 35),
  ('A2+', (SELECT id FROM cefr_levels WHERE code='A2'), 4,  36, 42),
  ('B1',  (SELECT id FROM cefr_levels WHERE code='B1'), 5,  43, 50),
  ('B1+', (SELECT id FROM cefr_levels WHERE code='B1'), 6,  51, 58),
  ('B2',  (SELECT id FROM cefr_levels WHERE code='B2'), 7,  59, 66),
  ('B2+', (SELECT id FROM cefr_levels WHERE code='B2'), 8,  67, 75),
  ('C1',  (SELECT id FROM cefr_levels WHERE code='C1'), 9,  76, 84),
  ('C2',  (SELECT id FROM cefr_levels WHERE code='C2'), 10, 85, 90)
ON CONFLICT (code) DO NOTHING;

-- ============================================================
-- SEED DATA: Topics from GSE vocabulary L1 topics (all audiences)
-- Topics are a taxonomy, not audience-filtered.
-- ============================================================
INSERT INTO topics (name, slug, gse_topic_id, sort_order)
SELECT DISTINCT
  l1_topic,
  LOWER(REGEXP_REPLACE(
    REGEXP_REPLACE(l1_topic, '[^a-zA-Z0-9 -]', '', 'g'),
    ' +', '-', 'g'
  )) AS slug,
  l1_topic_id::INTEGER,
  ROW_NUMBER() OVER (ORDER BY l1_topic_id::INTEGER) AS sort_order
FROM (
  SELECT DISTINCT
    elem->>'description' AS l1_topic,
    elem->>'id' AS l1_topic_id
  FROM gse_vocabulary,
       jsonb_array_elements(topics) AS arr,
       jsonb_array_elements(arr) AS elem
  WHERE elem->>'level' = '1'
    AND topics IS NOT NULL
    AND topics::text != 'null'
) AS l1_topics
ORDER BY l1_topic_id::INTEGER
ON CONFLICT (slug) DO NOTHING;
