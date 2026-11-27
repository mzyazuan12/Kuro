-- Create file_attachments table for storing file attachments in messages
CREATE TABLE IF NOT EXISTS file_attachments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id UUID REFERENCES chat_messages(id) ON DELETE CASCADE,
    session_id UUID REFERENCES chat_sessions(id) ON DELETE CASCADE,
    user_id UUID,
    file_url TEXT NOT NULL, -- URL to the stored file (S3, Cloudinary, etc.)
    file_name TEXT NOT NULL, -- Original filename
    file_type TEXT NOT NULL, -- MIME type
    file_size BIGINT NOT NULL, -- File size in bytes
    file_category TEXT NOT NULL CHECK (file_category IN ('image', 'pdf', 'document', 'other')), -- File category
    storage_provider TEXT DEFAULT 'local' CHECK (storage_provider IN ('local', 's3', 'cloudinary')), -- Storage provider
    metadata JSONB DEFAULT '{}', -- Additional metadata (dimensions, processing results, etc.)
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_file_attachments_message_id ON file_attachments(message_id);
CREATE INDEX IF NOT EXISTS idx_file_attachments_session_id ON file_attachments(session_id);
CREATE INDEX IF NOT EXISTS idx_file_attachments_user_id ON file_attachments(user_id);
CREATE INDEX IF NOT EXISTS idx_file_attachments_file_type ON file_attachments(file_type);
CREATE INDEX IF NOT EXISTS idx_file_attachments_file_category ON file_attachments(file_category);
CREATE INDEX IF NOT EXISTS idx_file_attachments_created_at ON file_attachments(created_at);

-- Add RLS (Row Level Security) policies
ALTER TABLE file_attachments ENABLE ROW LEVEL SECURITY;

-- Policy to allow users to access their own file attachments
CREATE POLICY "Users can access their own file attachments" ON file_attachments
    FOR ALL USING (auth.uid() = user_id);

-- Policy to allow access to file attachments in sessions the user owns
CREATE POLICY "Users can access file attachments in their sessions" ON file_attachments
    FOR ALL USING (
        session_id IN (
            SELECT id FROM chat_sessions WHERE user_id = auth.uid()
        )
    );

-- Add trigger to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_file_attachments_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_file_attachments_updated_at
    BEFORE UPDATE ON file_attachments
    FOR EACH ROW
    EXECUTE FUNCTION update_file_attachments_updated_at();
