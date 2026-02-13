-- ============================================================
-- Migration 007: User Progress Tracking Tables
-- Task 7: 用户进度追踪表 (User Progress Tracking)
-- Idempotent: uses CREATE TABLE IF NOT EXISTS
-- ============================================================

-- 1. User Course Progress
CREATE TABLE IF NOT EXISTS user_course_progress (
  id SERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id),
  current_unit_id INTEGER REFERENCES units(id),
  current_lesson_id INTEGER REFERENCES lessons(id),
  completed_units_count INTEGER DEFAULT 0,
  overall_mastery_score DECIMAL(5,2) DEFAULT 0.00,
  last_activity_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE user_course_progress IS 'Tracks a user''s overall progress through units and lessons.';
COMMENT ON COLUMN user_course_progress.overall_mastery_score IS 'Calculated mastery score across all completed content.';

-- 2. User Lesson Completions
CREATE TABLE IF NOT EXISTS user_lesson_completions (
  id SERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id),
  lesson_id INTEGER NOT NULL REFERENCES lessons(id),
  completion_status VARCHAR(20) DEFAULT 'completed',
  score INTEGER,
  time_spent_seconds INTEGER,
  completed_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(user_id, lesson_id)
);

COMMENT ON TABLE user_lesson_completions IS 'Records individual lesson completion events and scores.';

-- 3. User Vocabulary Mastery
CREATE TABLE IF NOT EXISTS user_vocabulary_mastery (
  id SERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id),
  evp_word_sense_id UUID,
  gse_vocabulary_id UUID,
  mastery_level INTEGER DEFAULT 0,
  retention_score DECIMAL(5,2),
  last_reviewed_at TIMESTAMPTZ,
  next_review_at TIMESTAMPTZ,
  review_count INTEGER DEFAULT 0,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE user_vocabulary_mastery IS 'SRS-based vocabulary tracking for individual word senses.';

-- 4. User Grammar Mastery
CREATE TABLE IF NOT EXISTS user_grammar_mastery (
  id SERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id),
  egp_grammar_item_id UUID,
  mastery_level INTEGER DEFAULT 0,
  last_reviewed_at TIMESTAMPTZ,
  next_review_at TIMESTAMPTZ,
  review_count INTEGER DEFAULT 0,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE user_grammar_mastery IS 'SRS-based grammar tracking for individual grammar items.';

-- 5. User Adaptive Events
CREATE TABLE IF NOT EXISTS user_adaptive_events (
  id SERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id),
  event_type VARCHAR(50) NOT NULL,
  old_value TEXT,
  new_value TEXT,
  reason TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE user_adaptive_events IS 'Log of adaptive learning events like skill jumps or remediation.';

-- ============================================================
-- INDEXES
-- ============================================================

-- user_course_progress indexes
CREATE INDEX IF NOT EXISTS idx_user_course_progress_user ON user_course_progress(user_id);

-- user_lesson_completions indexes
CREATE INDEX IF NOT EXISTS idx_user_lesson_completions_user ON user_lesson_completions(user_id);
CREATE INDEX IF NOT EXISTS idx_user_lesson_completions_lesson ON user_lesson_completions(lesson_id);

-- user_vocabulary_mastery indexes
CREATE INDEX IF NOT EXISTS idx_user_vocab_mastery_user ON user_vocabulary_mastery(user_id);
CREATE INDEX IF NOT EXISTS idx_user_vocab_mastery_evp ON user_vocabulary_mastery(evp_word_sense_id);
CREATE INDEX IF NOT EXISTS idx_user_vocab_mastery_gse ON user_vocabulary_mastery(gse_vocabulary_id);
CREATE INDEX IF NOT EXISTS idx_user_vocab_mastery_next_review ON user_vocabulary_mastery(next_review_at);

-- user_grammar_mastery indexes
CREATE INDEX IF NOT EXISTS idx_user_grammar_mastery_user ON user_grammar_mastery(user_id);
CREATE INDEX IF NOT EXISTS idx_user_grammar_mastery_egp ON user_grammar_mastery(egp_grammar_item_id);
CREATE INDEX IF NOT EXISTS idx_user_grammar_mastery_next_review ON user_grammar_mastery(next_review_at);

-- user_adaptive_events indexes
CREATE INDEX IF NOT EXISTS idx_user_adaptive_events_user ON user_adaptive_events(user_id);
CREATE INDEX IF NOT EXISTS idx_user_adaptive_events_type ON user_adaptive_events(event_type);
