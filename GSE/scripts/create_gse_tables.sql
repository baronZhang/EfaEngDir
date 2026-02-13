-- GSE Data Tables Schema (Plan Compliant)

-- 1. GSE Learning Objectives Table
CREATE TABLE IF NOT EXISTS gse_learning_objectives (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    gse_level TEXT,            -- Required: gse_level
    cefr_level TEXT,           -- Required: cefr_level
    descriptor TEXT,           -- Required: descriptor
    skill TEXT,                -- Required: skill
    audience_type TEXT,        -- Required: audience_type
    source_id TEXT,            -- Required: source_id
    source_url TEXT,           -- Required: source_url
    
    -- Additional fields from previous iteration
    descriptor_id TEXT,
    descriptive_id TEXT,
    attribution TEXT,
    syllabuses JSONB,
    tags JSONB,
    additional_information JSONB,
    payload JSONB,
    
    create_time TIMESTAMPTZ DEFAULT NOW(), -- Required: create_time
    update_time TIMESTAMPTZ DEFAULT NOW()  -- Required: update_time
);

-- 2. GSE Grammar Table
CREATE TABLE IF NOT EXISTS gse_grammar (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    gse_level TEXT,            -- Required: gse_level
    cefr_level TEXT,           -- Required: cefr_level
    grammar_topic TEXT,        -- Required: grammar_topic
    can_do_statement TEXT,     -- Required: can_do_statement
    audience_type TEXT,        -- Required: audience_type
    source_id TEXT,            -- Required: source_id
    source_url TEXT,           -- Required: source_url
    
    -- Additional fields from previous iteration
    descriptor_id TEXT,
    descriptive_id TEXT,
    descriptor TEXT,
    syllabuses JSONB,
    tags JSONB,
    additional_information JSONB,
    payload JSONB,
    
    create_time TIMESTAMPTZ DEFAULT NOW(), -- Required: create_time
    update_time TIMESTAMPTZ DEFAULT NOW()  -- Required: update_time
);

-- 3. GSE Vocabulary Table
CREATE TABLE IF NOT EXISTS gse_vocabulary (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    word TEXT,                 -- Required: word
    part_of_speech TEXT,       -- Required: part_of_speech
    gse_level TEXT,            -- Required: gse_level
    cefr_level TEXT,           -- Required: cefr_level
    definition TEXT,           -- Required: definition
    topic TEXT,                -- Required: topic
    audience_type TEXT,        -- Required: audience_type
    source_id TEXT,            -- Required: source_id
    source_url TEXT,           -- Required: source_url
    
    -- Additional fields from previous iteration
    item_id TEXT,
    expression TEXT,
    grammatical_categories JSONB,
    topics JSONB,
    payload JSONB,
    
    create_time TIMESTAMPTZ DEFAULT NOW(), -- Required: create_time
    update_time TIMESTAMPTZ DEFAULT NOW()  -- Required: update_time
);

-- Idempotent column additions for existing tables
DO $$ 
BEGIN 
    -- gse_learning_objectives
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_learning_objectives' AND column_name='gse_level') THEN
        ALTER TABLE gse_learning_objectives ADD COLUMN gse_level TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_learning_objectives' AND column_name='cefr_level') THEN
        ALTER TABLE gse_learning_objectives ADD COLUMN cefr_level TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_learning_objectives' AND column_name='descriptor') THEN
        ALTER TABLE gse_learning_objectives ADD COLUMN descriptor TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_learning_objectives' AND column_name='skill') THEN
        ALTER TABLE gse_learning_objectives ADD COLUMN skill TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_learning_objectives' AND column_name='audience_type') THEN
        ALTER TABLE gse_learning_objectives ADD COLUMN audience_type TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_learning_objectives' AND column_name='source_id') THEN
        ALTER TABLE gse_learning_objectives ADD COLUMN source_id TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_learning_objectives' AND column_name='source_url') THEN
        ALTER TABLE gse_learning_objectives ADD COLUMN source_url TEXT;
    END IF;

    -- gse_grammar
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_grammar' AND column_name='gse_level') THEN
        ALTER TABLE gse_grammar ADD COLUMN gse_level TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_grammar' AND column_name='cefr_level') THEN
        ALTER TABLE gse_grammar ADD COLUMN cefr_level TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_grammar' AND column_name='grammar_topic') THEN
        ALTER TABLE gse_grammar ADD COLUMN grammar_topic TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_grammar' AND column_name='can_do_statement') THEN
        ALTER TABLE gse_grammar ADD COLUMN can_do_statement TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_grammar' AND column_name='audience_type') THEN
        ALTER TABLE gse_grammar ADD COLUMN audience_type TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_grammar' AND column_name='source_id') THEN
        ALTER TABLE gse_grammar ADD COLUMN source_id TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_grammar' AND column_name='source_url') THEN
        ALTER TABLE gse_grammar ADD COLUMN source_url TEXT;
    END IF;

    -- gse_vocabulary
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_vocabulary' AND column_name='word') THEN
        ALTER TABLE gse_vocabulary ADD COLUMN word TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_vocabulary' AND column_name='part_of_speech') THEN
        ALTER TABLE gse_vocabulary ADD COLUMN part_of_speech TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_vocabulary' AND column_name='gse_level') THEN
        ALTER TABLE gse_vocabulary ADD COLUMN gse_level TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_vocabulary' AND column_name='cefr_level') THEN
        ALTER TABLE gse_vocabulary ADD COLUMN cefr_level TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_vocabulary' AND column_name='definition') THEN
        ALTER TABLE gse_vocabulary ADD COLUMN definition TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_vocabulary' AND column_name='topic') THEN
        ALTER TABLE gse_vocabulary ADD COLUMN topic TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_vocabulary' AND column_name='audience_type') THEN
        ALTER TABLE gse_vocabulary ADD COLUMN audience_type TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_vocabulary' AND column_name='source_id') THEN
        ALTER TABLE gse_vocabulary ADD COLUMN source_id TEXT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='gse_vocabulary' AND column_name='source_url') THEN
        ALTER TABLE gse_vocabulary ADD COLUMN source_url TEXT;
    END IF;
END $$;

-- Update/Create Timestamp Triggers
CREATE OR REPLACE FUNCTION update_timestamp_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.update_time = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Drop existing triggers to avoid duplication
DROP TRIGGER IF EXISTS update_gse_learning_objectives_modtime ON gse_learning_objectives;
DROP TRIGGER IF EXISTS update_gse_grammar_modtime ON gse_grammar;
DROP TRIGGER IF EXISTS update_gse_vocabulary_modtime ON gse_vocabulary;

CREATE TRIGGER update_gse_learning_objectives_modtime
    BEFORE UPDATE ON gse_learning_objectives
    FOR EACH ROW
    EXECUTE PROCEDURE update_timestamp_column();

CREATE TRIGGER update_gse_grammar_modtime
    BEFORE UPDATE ON gse_grammar
    FOR EACH ROW
    EXECUTE PROCEDURE update_timestamp_column();

CREATE TRIGGER update_gse_vocabulary_modtime
    BEFORE UPDATE ON gse_vocabulary
    FOR EACH ROW
    EXECUTE PROCEDURE update_timestamp_column();
