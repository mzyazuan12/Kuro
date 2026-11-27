-- Create video_files table for storing video data in the database
CREATE TABLE IF NOT EXISTS video_files (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES chat_sessions(id) ON DELETE CASCADE,
    user_id UUID,
    video_data TEXT NOT NULL, -- Base64 encoded video data
    metadata JSONB DEFAULT '{}',
    file_size BIGINT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_video_files_session_id ON video_files(session_id);
CREATE INDEX IF NOT EXISTS idx_video_files_user_id ON video_files(user_id);
CREATE INDEX IF NOT EXISTS idx_video_files_created_at ON video_files(created_at);

-- Add RLS (Row Level Security) policies if needed
ALTER TABLE video_files ENABLE ROW LEVEL SECURITY;

-- Policy to allow users to access their own videos
CREATE POLICY "Users can access their own videos" ON video_files
    FOR ALL USING (auth.uid() = user_id);

-- Policy to allow access to videos in sessions the user owns
CREATE POLICY "Users can access videos in their sessions" ON video_files
    FOR ALL USING (
        session_id IN (
            SELECT id FROM chat_sessions WHERE user_id = auth.uid()
        )
    );