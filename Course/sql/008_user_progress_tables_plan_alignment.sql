-- ============================================================
-- Migration 008: Corrective alignment of user progress tables
-- Drops and recreates all 5 user_* tables to match the
-- Task 7 plan schema exactly.
--
-- Safe: no production user data exists in this project scope.
-- ============================================================

BEGIN;

-- ============================================================
-- DROP existing tables (order matters for FK dependencies)
-- ============================================================
DROP TABLE IF EXISTS user_adaptive_events CASCADE;
DROP TABLE IF EXISTS user_grammar_mastery CASCADE;
DROP TABLE IF EXISTS user_vocabulary_mastery CASCADE;
DROP TABLE IF EXISTS user_lesson_completions CASCADE;
DROP TABLE IF EXISTS user_course_progress CASCADE;

-- ============================================================
-- 1. user_course_progress
-- ============================================================
CREATE TABLE user_course_progress (
  id SERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id),
  cefr_level_id INTEGER NOT NULL REFERENCES cefr_levels(id),
  current_unit_id INTEGER REFERENCES units(id),
  current_lesson_id INTEGER REFERENCES lessons(id),
  status VARCHAR(20) DEFAULT 'in_progress',
  started_at TIMESTAMPTZ,
  completed_at TIMESTAMPTZ,
  UNIQUE(user_id, cefr_level_id)
);

COMMENT ON TABLE user_course_progress IS 'Tracks a user''s progress through each CEFR level, including current position and completion status.';

-- ============================================================
-- 2. user_lesson_completions
-- ============================================================
CREATE TABLE user_lesson_completions (
  id SERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id),
  lesson_id INTEGER NOT NULL REFERENCES lessons(id),
  score INTEGER,
  completed_at TIMESTAMPTZ DEFAULT NOW(),
  time_spent_seconds INTEGER,
  UNIQUE(user_id, lesson_id)
);

COMMENT ON TABLE user_lesson_completions IS 'Records individual lesson completion events with scores and time spent.';

-- ============================================================
-- 3. user_vocabulary_mastery
-- ============================================================
CREATE TABLE user_vocabulary_mastery (
  id SERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id),
  lesson_vocabulary_id INTEGER REFERENCES lesson_vocabulary(id),
  gse_vocabulary_id INTEGER,
  evp_word_sense_id INTEGER,
  mastery_level INTEGER DEFAULT 0,
  next_review_at TIMESTAMPTZ,
  review_count INTEGER DEFAULT 0,
  last_reviewed_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE user_vocabulary_mastery IS 'SRS-based vocabulary mastery tracking per user, linking to lesson vocabulary and source data.';

-- ============================================================
-- 4. user_grammar_mastery
-- ============================================================
CREATE TABLE user_grammar_mastery (
  id SERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id),
  egp_grammar_item_id INTEGER,
  mastery_level INTEGER DEFAULT 0,
  next_review_at TIMESTAMPTZ,
  review_count INTEGER DEFAULT 0,
  last_reviewed_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE user_grammar_mastery IS 'SRS-based grammar mastery tracking per user for individual EGP grammar items.';

-- ============================================================
-- 5. user_adaptive_events
-- ============================================================
CREATE TABLE user_adaptive_events (
  id SERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id),
  event_type VARCHAR(30) NOT NULL,
  from_unit_id INTEGER REFERENCES units(id),
  to_unit_id INTEGER REFERENCES units(id),
  reason TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE user_adaptive_events IS 'Log of adaptive learning path events such as level skips, placement tests, and difficulty adjustments.';

-- ============================================================
-- INDEXES
-- ============================================================

-- user_course_progress
CREATE INDEX idx_ucp_user_id ON user_course_progress(user_id);
CREATE INDEX idx_ucp_cefr_level_id ON user_course_progress(cefr_level_id);

-- user_lesson_completions
CREATE INDEX idx_ulc_user_id ON user_lesson_completions(user_id);
CREATE INDEX idx_ulc_lesson_id ON user_lesson_completions(lesson_id);

-- user_vocabulary_mastery
CREATE INDEX idx_uvm_user_id ON user_vocabulary_mastery(user_id);
CREATE INDEX idx_uvm_lesson_vocabulary_id ON user_vocabulary_mastery(lesson_vocabulary_id);
CREATE INDEX idx_uvm_next_review_at ON user_vocabulary_mastery(next_review_at);
CREATE INDEX idx_uvm_gse_vocabulary_id ON user_vocabulary_mastery(gse_vocabulary_id);
CREATE INDEX idx_uvm_evp_word_sense_id ON user_vocabulary_mastery(evp_word_sense_id);

-- user_grammar_mastery
CREATE INDEX idx_ugm_user_id ON user_grammar_mastery(user_id);
CREATE INDEX idx_ugm_egp_grammar_item_id ON user_grammar_mastery(egp_grammar_item_id);
CREATE INDEX idx_ugm_next_review_at ON user_grammar_mastery(next_review_at);

-- user_adaptive_events
CREATE INDEX idx_uae_user_id ON user_adaptive_events(user_id);
CREATE INDEX idx_uae_event_type ON user_adaptive_events(event_type);
CREATE INDEX idx_uae_from_unit_id ON user_adaptive_events(from_unit_id);
CREATE INDEX idx_uae_to_unit_id ON user_adaptive_events(to_unit_id);

COMMIT;
