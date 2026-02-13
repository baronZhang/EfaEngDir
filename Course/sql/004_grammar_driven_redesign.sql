-- ============================================================
-- Migration 004: Grammar-Driven Redesign (Hard Fix)
-- Task: Schema support for grammar-driven model
-- Idempotent: Yes
-- ============================================================

-- ============================================================
-- 1. Create extension_reading table (Vocabulary Overflow)
-- ============================================================

-- Safely drop old version if it exists with wrong schema (content column or lesson_id)
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 
        FROM information_schema.columns 
        WHERE table_name = 'extension_reading' 
        AND (column_name = 'content' OR column_name = 'lesson_id')
    ) THEN
        DROP TABLE extension_reading;
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS extension_reading (
    id SERIAL PRIMARY KEY,
    cefr_level_id INTEGER NOT NULL REFERENCES cefr_levels(id),
    topic_id INTEGER REFERENCES topics(id),
    gse_vocabulary_id UUID,
    evp_word_sense_id UUID,
    source_type VARCHAR(30) DEFAULT 'extension_reading',
    gse_score INTEGER,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for extension_reading
CREATE INDEX IF NOT EXISTS idx_extension_reading_level ON extension_reading(cefr_level_id);
CREATE INDEX IF NOT EXISTS idx_extension_reading_topic ON extension_reading(topic_id);
CREATE INDEX IF NOT EXISTS idx_extension_reading_gse_score ON extension_reading(gse_score);
CREATE INDEX IF NOT EXISTS idx_extension_reading_source_type ON extension_reading(source_type);

-- ============================================================
-- 2. Update units table
-- Add grammar category columns
-- ============================================================
ALTER TABLE units ADD COLUMN IF NOT EXISTS grammar_super_category VARCHAR(100);
ALTER TABLE units ADD COLUMN IF NOT EXISTS grammar_sub_category VARCHAR(100);

-- ============================================================
-- 3. Update lessons table
-- Add lesson-level topic_id
-- ============================================================
ALTER TABLE lessons ADD COLUMN IF NOT EXISTS topic_id INTEGER REFERENCES topics(id);
CREATE INDEX IF NOT EXISTS idx_lessons_topic_id ON lessons(topic_id);

-- ============================================================
-- 4. Fix lesson_grammar FK target
-- Cleanup old/wrong FKs and establish correct one safely
-- ============================================================
DO $$
DECLARE
    r RECORD;
BEGIN
    -- 1. Drop any FK on lesson_grammar.egp_grammar_item_id that is NOT pointing to egp_grammar_items
    -- This handles the case where it might be pointing to 'grammar_points' or similar legacy tables
    FOR r IN
        SELECT con.conname
        FROM pg_constraint con
        JOIN pg_attribute att ON att.attnum = ANY(con.conkey) AND att.attrelid = con.conrelid
        WHERE con.contype = 'f'
          AND con.conrelid = 'lesson_grammar'::regclass
          AND att.attname = 'egp_grammar_item_id'
          AND con.confrelid != 'egp_grammar_items'::regclass
    LOOP
        EXECUTE 'ALTER TABLE lesson_grammar DROP CONSTRAINT ' || quote_ident(r.conname);
    END LOOP;

    -- 2. Add the correct FK if it doesn't exist
    -- We use NOT VALID to avoid failing on existing data (legacy compatibility)
    -- This assumes existing data might not match new constraints yet
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint 
        WHERE conname = 'fk_lesson_grammar_egp'
    ) THEN
        ALTER TABLE lesson_grammar
        ADD CONSTRAINT fk_lesson_grammar_egp
        FOREIGN KEY (egp_grammar_item_id)
        REFERENCES egp_grammar_items(id)
        NOT VALID;
    END IF;
END $$;
