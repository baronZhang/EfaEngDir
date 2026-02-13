-- ============================================================
-- Migration 008: User Progress Tracking Schema Correction
-- Repair Task 7 implementation to align with plan requirements.
-- ============================================================

-- 1. user_course_progress corrections
-- Adding required columns from the plan
ALTER TABLE user_course_progress 
  ADD COLUMN IF NOT EXISTS cefr_level_id INTEGER REFERENCES cefr_levels(id),
  ADD COLUMN IF NOT EXISTS status VARCHAR(20) DEFAULT 'in_progress',
  ADD COLUMN IF NOT EXISTS started_at TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS completed_at TIMESTAMPTZ;

-- Since the table is empty, we can safely set cefr_level_id to NOT NULL
ALTER TABLE user_course_progress ALTER COLUMN cefr_level_id SET NOT NULL;

-- Adding unique constraint as per plan: UNIQUE(user_id, cefr_level_id)
ALTER TABLE user_course_progress
  ADD CONSTRAINT user_course_progress_user_cefr_key UNIQUE (user_id, cefr_level_id);

-- Adding/Updating comments
COMMENT ON TABLE user_course_progress IS 'Tracks a user''s overall progress through units and lessons within a CEFR level.';
COMMENT ON COLUMN user_course_progress.status IS 'Current status: not_started, in_progress, completed';

-- 2. user_vocabulary_mastery corrections
-- Adding required lesson_vocabulary_id
ALTER TABLE user_vocabulary_mastery
  ADD COLUMN IF NOT EXISTS lesson_vocabulary_id INTEGER REFERENCES lesson_vocabulary(id);

COMMENT ON TABLE user_vocabulary_mastery IS 'SRS-based vocabulary tracking for individual word senses, linked to specific lesson assignments.';

-- 3. user_adaptive_events corrections
-- Adding required unit tracking columns
ALTER TABLE user_adaptive_events
  ADD COLUMN IF NOT EXISTS from_unit_id INTEGER REFERENCES units(id),
  ADD COLUMN IF NOT EXISTS to_unit_id INTEGER REFERENCES units(id);

-- Dropping extra columns to match plan more closely
ALTER TABLE user_adaptive_events DROP COLUMN IF EXISTS old_value;
ALTER TABLE user_adaptive_events DROP COLUMN IF EXISTS new_value;

COMMENT ON TABLE user_adaptive_events IS 'Log of adaptive learning events like skill jumps or remediation, tracking source and destination units.';

-- 4. Indexes for new columns
CREATE INDEX IF NOT EXISTS idx_user_course_progress_cefr ON user_course_progress(cefr_level_id);
CREATE INDEX IF NOT EXISTS idx_user_vocab_mastery_lesson_vocab ON user_vocabulary_mastery(lesson_vocabulary_id);
CREATE INDEX IF NOT EXISTS idx_user_adaptive_events_from_unit ON user_adaptive_events(from_unit_id);
CREATE INDEX IF NOT EXISTS idx_user_adaptive_events_to_unit ON user_adaptive_events(to_unit_id);
