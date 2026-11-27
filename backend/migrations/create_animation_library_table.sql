-- Create animation_library table for storing high-quality animations for few-shot prompting
CREATE TABLE IF NOT EXISTS animation_library (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    prompt_text TEXT NOT NULL,
    manim_code TEXT NOT NULL,
    script TEXT NOT NULL,
    tags TEXT[] DEFAULT '{}',
    quality_score INTEGER DEFAULT 5 CHECK (quality_score >= 1 AND quality_score <= 10),
    subject VARCHAR(100) DEFAULT 'general',
    difficulty VARCHAR(20) DEFAULT 'medium' CHECK (difficulty IN ('easy', 'medium', 'hard')),
    title VARCHAR(255),
    description TEXT,
    wolfram_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    usage_count INTEGER DEFAULT 0,
    success_rate DECIMAL(3,2) DEFAULT 1.0 CHECK (success_rate >= 0.0 AND success_rate <= 1.0),
    code_complexity INTEGER DEFAULT 0,
    script_length INTEGER DEFAULT 0,
    last_used TIMESTAMP WITH TIME ZONE
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_animation_library_subject ON animation_library(subject);
CREATE INDEX IF NOT EXISTS idx_animation_library_quality_score ON animation_library(quality_score);
CREATE INDEX IF NOT EXISTS idx_animation_library_difficulty ON animation_library(difficulty);
CREATE INDEX IF NOT EXISTS idx_animation_library_wolfram_verified ON animation_library(wolfram_verified);
CREATE INDEX IF NOT EXISTS idx_animation_library_created_at ON animation_library(created_at);
CREATE INDEX IF NOT EXISTS idx_animation_library_usage_count ON animation_library(usage_count);
CREATE INDEX IF NOT EXISTS idx_animation_library_tags ON animation_library USING GIN(tags);

-- Full-text search index for prompt_text and description
CREATE INDEX IF NOT EXISTS idx_animation_library_search ON animation_library USING GIN(
    to_tsvector('english', prompt_text || ' ' || COALESCE(description, ''))
);

-- Add RLS (Row Level Security) policies
ALTER TABLE animation_library ENABLE ROW LEVEL SECURITY;

-- Policy to allow read access to all users (animations are shared resources)
CREATE POLICY "Allow read access to animation library" ON animation_library
    FOR SELECT USING (true);

-- Policy to allow insert for authenticated users (for storing new animations)
CREATE POLICY "Allow insert to animation library" ON animation_library
    FOR INSERT WITH CHECK (true);

-- Policy to allow update for usage tracking
CREATE POLICY "Allow update for usage tracking" ON animation_library
    FOR UPDATE USING (true);

-- Create a function to automatically update the updated_at timestamp
CREATE OR REPLACE FUNCTION update_animation_library_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger to automatically update updated_at
CREATE TRIGGER trigger_update_animation_library_updated_at
    BEFORE UPDATE ON animation_library
    FOR EACH ROW
    EXECUTE FUNCTION update_animation_library_updated_at();