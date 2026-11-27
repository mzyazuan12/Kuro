# Complete Database Schema Map

This document provides a comprehensive map of all database tables, TypeScript interfaces, and data structures used in this project.

## Database Tables (Supabase/PostgreSQL)

### 1. `chat_sessions`
Stores chat conversation sessions.

**Columns:**
- `id` (UUID, PRIMARY KEY) - Unique session identifier
- `user_id` (UUID) - Foreign key to user
- `title` (TEXT) - Session title (default: "New Chat")
- `created_at` (TIMESTAMP WITH TIME ZONE) - Creation timestamp
- `updated_at` (TIMESTAMP WITH TIME ZONE) - Last update timestamp

**Indexes:**
- Index on `user_id`
- Index on `updated_at` (for ordering)

**Relationships:**
- One-to-many with `chat_messages` (via `session_id`)
- One-to-many with `video_files` (via `session_id`)
- One-to-many with `file_attachments` (via `session_id`)

---

### 2. `chat_messages`
Stores individual messages within chat sessions.

**Columns:**
- `id` (UUID, PRIMARY KEY) - Unique message identifier
- `session_id` (UUID) - Foreign key to `chat_sessions(id)` ON DELETE CASCADE
- `user_id` (UUID) - User who created the message
- `role` (TEXT) - Message role: 'user' or 'assistant'
- `content` (TEXT) - Message content/text
- `metadata` (JSONB, DEFAULT '{}') - Additional metadata (type, video_url, manim_code, flashcards, practice_exam, etc.)
- `created_at` (TIMESTAMP WITH TIME ZONE) - Creation timestamp
- `timestamp` (TIMESTAMP WITH TIME ZONE, optional) - Alternative timestamp field

**Indexes:**
- Index on `session_id`
- Index on `user_id`
- Index on `created_at` / `timestamp` (for ordering)

**Metadata Structure (JSONB):**
```json
{
  "type": "chat" | "video" | "flashcards" | "practice_exam" | "web_search" | "think",
  "video_url": "string",
  "manim_code": "string",
  "flashcards": [...],
  "questions": [...],
  "exam_title": "string",
  "passing_score_percentage": number,
  "topic": "string",
  "difficulty": "string",
  "audio_url": "string",
  ...
}
```

**Relationships:**
- Many-to-one with `chat_sessions` (via `session_id`)
- One-to-many with `file_attachments` (via `message_id`)

---

### 3. `classrooms`
Stores user-created classrooms for organizing educational content.

**Columns:**
- `id` (UUID, PRIMARY KEY) - Unique classroom identifier
- `user_id` (UUID) - User who created the classroom
- `title` (TEXT) - Classroom name/title
- `created_at` (TIMESTAMP WITH TIME ZONE) - Creation timestamp
- `updated_at` (TIMESTAMP WITH TIME ZONE) - Last update timestamp

**Indexes:**
- Index on `user_id`
- Index on `updated_at` (for ordering)

**Relationships:**
- One-to-many with `classroom_items` (via `classroom_id`)

---

### 4. `classroom_items`
Stores items (videos, flashcards, exams, graphs) within classrooms.

**Columns:**
- `id` (UUID, PRIMARY KEY) - Unique item identifier
- `classroom_id` (UUID) - Foreign key to `classrooms(id)`
- `user_id` (UUID) - User who created the item
- `type` (TEXT) - Item type: 'video', 'flashcard', 'exam', 'graph'
- `data` (JSONB) - Item data payload (contains title, summary, and type-specific data)
- `created_at` (TIMESTAMP WITH TIME ZONE) - Creation timestamp
- `updated_at` (TIMESTAMP WITH TIME ZONE) - Last update timestamp

**Indexes:**
- Index on `classroom_id`
- Index on `user_id`
- Index on `created_at` (for ordering)

**Data Structure (JSONB):**
```json
{
  "title": "string",
  "summary": "string",
  "video_url": "string",  // for type='video'
  "flashcards": [...],     // for type='flashcard'
  "questions": [...],      // for type='exam'
  "exam_title": "string",
  "passing_score_percentage": number,
  ...
}
```

**Relationships:**
- Many-to-one with `classrooms` (via `classroom_id`)

---

### 5. `file_attachments`
Stores file attachments associated with messages or sessions.

**Columns:**
- `id` (UUID, PRIMARY KEY) - Unique attachment identifier
- `message_id` (UUID, nullable) - Foreign key to `chat_messages(id)` ON DELETE CASCADE
- `session_id` (UUID, nullable) - Foreign key to `chat_sessions(id)` ON DELETE CASCADE
- `user_id` (UUID) - User who uploaded the file
- `file_url` (TEXT, NOT NULL) - URL to stored file (S3, Cloudinary, local, etc.)
- `file_name` (TEXT, NOT NULL) - Original filename
- `file_type` (TEXT, NOT NULL) - MIME type
- `file_size` (BIGINT, NOT NULL) - File size in bytes
- `file_category` (TEXT, NOT NULL) - Category: 'image', 'pdf', 'document', 'other'
- `storage_provider` (TEXT, DEFAULT 'local') - Provider: 'local', 's3', 'cloudinary'
- `metadata` (JSONB, DEFAULT '{}') - Additional metadata (dimensions, processing results, etc.)
- `created_at` (TIMESTAMP WITH TIME ZONE) - Creation timestamp
- `updated_at` (TIMESTAMP WITH TIME ZONE) - Last update timestamp

**Constraints:**
- CHECK constraint on `file_category` IN ('image', 'pdf', 'document', 'other')
- CHECK constraint on `storage_provider` IN ('local', 's3', 'cloudinary')

**Indexes:**
- Index on `message_id`
- Index on `session_id`
- Index on `user_id`
- Index on `file_type`
- Index on `file_category`
- Index on `created_at`

**Triggers:**
- Auto-update `updated_at` on row update

**RLS Policies:**
- Users can access their own file attachments
- Users can access file attachments in their sessions

**Relationships:**
- Many-to-one with `chat_messages` (via `message_id`, optional)
- Many-to-one with `chat_sessions` (via `session_id`, optional)

---

### 6. `video_files`
Stores video files as base64-encoded data in the database.

**Columns:**
- `id` (UUID, PRIMARY KEY) - Unique video identifier
- `session_id` (UUID, nullable) - Foreign key to `chat_sessions(id)` ON DELETE CASCADE
- `user_id` (UUID, nullable) - User who owns the video
- `video_data` (TEXT, NOT NULL) - Base64-encoded video data
- `metadata` (JSONB, DEFAULT '{}') - Video metadata (file_size, original_filename, file_path, etc.)
- `file_size` (BIGINT, nullable) - File size in bytes
- `created_at` (TIMESTAMP WITH TIME ZONE) - Creation timestamp
- `updated_at` (TIMESTAMP WITH TIME ZONE) - Last update timestamp

**Indexes:**
- Index on `session_id`
- Index on `user_id`
- Index on `created_at`

**RLS Policies:**
- Users can access their own videos
- Users can access videos in their sessions

**Relationships:**
- Many-to-one with `chat_sessions` (via `session_id`, optional)

---

### 7. `animation_library`
Stores high-quality animations for few-shot prompting in video generation.

**Columns:**
- `id` (UUID, PRIMARY KEY) - Unique animation identifier
- `prompt_text` (TEXT, NOT NULL) - Original prompt that generated this animation
- `manim_code` (TEXT, NOT NULL) - Working Manim code
- `script` (TEXT, NOT NULL) - Narration script
- `tags` (TEXT[], DEFAULT '{}') - Array of tags for categorization
- `quality_score` (INTEGER, DEFAULT 5) - Quality rating (1-10, with 10 being highest)
- `subject` (VARCHAR(100), DEFAULT 'general') - Subject category (math, physics, chemistry, etc.)
- `difficulty` (VARCHAR(20), DEFAULT 'medium') - Difficulty level: 'easy', 'medium', 'hard'
- `title` (VARCHAR(255), nullable) - Animation title
- `description` (TEXT, nullable) - Animation description
- `wolfram_verified` (BOOLEAN, DEFAULT FALSE) - Whether mathematical content was verified by Wolfram Alpha
- `created_at` (TIMESTAMP WITH TIME ZONE) - Creation timestamp
- `updated_at` (TIMESTAMP WITH TIME ZONE) - Last update timestamp
- `usage_count` (INTEGER, DEFAULT 0) - How often this example is used
- `success_rate` (DECIMAL(3,2), DEFAULT 1.0) - Success rate (0.0 to 1.0)
- `code_complexity` (INTEGER, DEFAULT 0) - Code complexity metric
- `script_length` (INTEGER, DEFAULT 0) - Script length in words
- `last_used` (TIMESTAMP WITH TIME ZONE, nullable) - Last usage timestamp

**Constraints:**
- CHECK constraint on `quality_score` >= 1 AND <= 10
- CHECK constraint on `difficulty` IN ('easy', 'medium', 'hard')
- CHECK constraint on `success_rate` >= 0.0 AND <= 1.0

**Indexes:**
- Index on `subject`
- Index on `quality_score`
- Index on `difficulty`
- Index on `wolfram_verified`
- Index on `created_at`
- Index on `usage_count`
- GIN index on `tags` (array)
- GIN full-text search index on `prompt_text` and `description`

**Triggers:**
- Auto-update `updated_at` on row update

**RLS Policies:**
- Allow read access to all users (animations are shared resources)
- Allow insert for authenticated users
- Allow update for usage tracking

---

## TypeScript Interfaces (Frontend)

### Message Interface
```typescript
interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  type?: string; // 'think', 'video', 'practice_exam', 'web_search', etc.
  video_url?: string;
  manim_code?: string;
  error?: boolean;
  flashcards?: Flashcard[];
  title?: string;
  total_cards?: number;
  usedWebSearch?: boolean;
  duration?: number;
  think_mode?: boolean;
  is_thinking?: boolean;
  reasoning?: string;
  thinking_time?: number;
  reasoning_tokens?: number;
  thoughts?: string[];
  reasoning_details?: any[];
  metadata?: any;
  
  // Web search fields
  query?: string;
  intent?: string;
  queries?: string[];
  answer?: string;
  last_updated?: string;
  digest?: {
    bullets: Array<{ text: string; cite_ids: number[] }>;
    notes?: string[];
  };
  clusters?: Array<{ name: string; items: number[] }>;
  sources?: Array<{
    id: number;
    title: string;
    url: string;
    domain: string;
    date?: string | null;
    type: string; // Official | Guide | Tutorial | News | Deep dive
    summary?: string;
    evidence?: Array<{ quote: string; anchor?: string | null }>;
    score?: number;
    dedupe_group?: string;
    logo_url?: string | null;
  }>;
  images?: Array<{...}>;
  videos?: Array<{...}>;
  
  // Image/file uploads
  image_data?: string; // base64
  image_filename?: string;
  graph_image?: string; // base64
  file_data_base64?: string;
  file_name?: string;
  file_mime?: string;
  
  // Practice exams
  exam_title?: string;
  questions?: ExamQuestion[];
  total_questions?: number;
  passing_score_percentage?: number;
  practice_exam?: BackendPracticeExam;
  
  // MCP Tool execution
  usedMCPTool?: boolean;
  mcpExecution?: {
    tool_name: string;
    success: boolean;
    result?: any;
    error?: string;
  };
  
  // Deep Research
  usedDeepResearch?: boolean;
  deepResearchData?: any;
  
  // Scroll Video Mode
  layout?: 'scroll' | 'normal';
  scroll_panels?: Array<{
    title: string;
    summary?: string;
    bullets?: string[];
    duration?: number;
    diagram_plan?: any;
  }>;
  
  // Multi-attachment support
  attachments?: Array<{
    name: string;
    type: string;
    data: string; // Base64
    isImage: boolean;
  }>;
  
  // Code sandbox
  code_sandbox?: {
    code: string;
    language: string;
    files?: { [path: string]: { code: string; language: string } };
    preview_html?: string;
    framework?: string;
    error?: string;
  };
  code_version?: number;
}
```

### Conversation Interface
```typescript
interface Conversation {
  id: string;
  title: string;
  messages: Message[];
  createdAt: Date;
  updatedAt: Date;
  codeVersions?: CodeVersion[];
  codeRequestCount?: number;
  maxCodeRequests?: number; // Default 7
}
```

### Flashcard Interface
```typescript
interface Flashcard {
  front: string;
  back: string;
}
```

### ExamQuestion Interface
```typescript
interface ExamQuestion {
  question_text: string;
  question_type: 'multiple_choice' | 'true_false' | 'short_answer';
  options: ExamOption[];
  correct_answer_id: string;
  explanation?: string;
}

interface ExamOption {
  id: string;
  text: string;
}
```

### BackendPracticeExam Interface
```typescript
interface BackendPracticeExam {
  exam_title: string;
  description?: string;
  questions: BackendExamQuestion[];
  time_limit?: number;
  passing_score_percentage?: number;
}
```

### MCPTool Interface
```typescript
interface MCPTool {
  id: string;
  name: string;
  description: string;
  endpoint_url: string;
  auth_config?: Record<string, any>;
  parameters?: Record<string, any>;
  enabled?: boolean;
  created_at: string;
  updated_at: string;
}

interface MCPToolExecution {
  id: string;
  tool_id: string;
  parameters: Record<string, any>;
  result?: any;
  executed_at: string;
  error_message?: string;
}
```

### Certificate Interface
```typescript
interface Certificate {
  id: string;
  userName: string;
  courseName: string;
  date: string;
  earnedAt: Date;
}
```

### CodeVersion Interface
```typescript
interface CodeVersion {
  version: number;
  title: string;
  code: string;
  language: string;
  timestamp: Date;
  messageId: string;
  files?: { [path: string]: { code: string; language: string } };
  preview_html?: string;
  framework?: string;
}
```

---

## In-Memory Storage Structures (JSON Files)

### File-Based Storage (cache/)
These are JSON files used for local/fallback storage:

1. **`sessions_by_user.json`**
   - Structure: `{ "user_id": [session1, session2, ...] }`
   - Session structure:
     ```json
     {
       "id": "uuid",
       "user_id": "uuid",
       "title": "string",
       "created_at": "ISO timestamp",
       "updated_at": "ISO timestamp"
     }
     ```

2. **`messages_by_session.json`**
   - Structure: `{ "session_id": [message1, message2, ...] }`
   - Message structure:
     ```json
     {
       "id": "uuid",
       "role": "user" | "assistant",
       "content": "string",
       "metadata": {},
       "created_at": "ISO timestamp"
     }
     ```

3. **`voice_sessions_by_user.json`**
   - Similar structure to `sessions_by_user.json` but for voice assistant sessions

4. **`voice_messages_by_session.json`**
   - Similar structure to `messages_by_session.json` but for voice assistant messages

5. **`video_progress_by_session.json`**
   - Structure: `{ "session_id": { progress_data } }`
   - Tracks video generation progress per session

---

## Data Flow Relationships

```
User
  ├── chat_sessions (1:N)
  │     ├── chat_messages (1:N)
  │     │     └── file_attachments (1:N, optional)
  │     ├── video_files (1:N, optional)
  │     └── file_attachments (1:N, optional)
  │
  └── classrooms (1:N)
        └── classroom_items (1:N)

animation_library (shared resource, no user ownership)
```

---

## Key Notes

1. **Primary Storage**: Supabase (PostgreSQL) is the primary database
2. **Fallback Storage**: JSON files in `cache/` directory serve as local fallback
3. **RLS (Row Level Security)**: Enabled on all tables for user data isolation
4. **Cascading Deletes**: Messages and attachments are deleted when sessions are deleted
5. **Metadata Flexibility**: Most tables use JSONB for flexible metadata storage
6. **Timestamp Fields**: Both `created_at` and `updated_at` are maintained, with auto-update triggers where applicable
7. **Full-Text Search**: Animation library supports full-text search on prompts and descriptions
8. **Array Support**: Tags in animation_library use PostgreSQL array type with GIN indexing

---

## Migration Files

1. `backend/migrations/create_animation_library_table.sql`
2. `backend/migrations/create_video_files_table.sql`
3. `backend/new_backend/migrations/create_file_attachments_table.sql`

Note: Core tables (`chat_sessions`, `chat_messages`, `classrooms`, `classroom_items`) are assumed to be created via Supabase dashboard or other migration tools, as no SQL files were found for them.
