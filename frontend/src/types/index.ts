export interface Flashcard {
  front: string;
  back: string;
}

export interface ExamOption {
  id: string;
  text: string;
}

// Backend response format for options (what the API actually sends)
export interface BackendExamOption {
  [key: string]: string; // e.g., "A) x^3 + x^2 + x + C"
}

// Backend response format for questions (what the API actually sends)
export interface BackendExamQuestion {
  question: string;
  options: string[] | { [key: string]: string }; // Can be array or object format
  correct_answer?: string; // e.g., "A"
  correct_answer_id?: string; // Alternative field name
  explanation?: string;
  id?: number; // Optional question ID
}

// Frontend format for questions (what the component expects)
export interface ExamQuestion {
  question_text: string;
  question_type: 'multiple_choice' | 'true_false' | 'short_answer';
  options: ExamOption[];
  correct_answer_id: string;
  explanation?: string;
}

// Backend practice exam response format
export interface BackendPracticeExam {
  exam_title: string;
  description?: string;
  questions: BackendExamQuestion[];
  time_limit?: number;
  passing_score_percentage?: number;
}

export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  type?: string; // e.g., 'think', 'video', 'practice_exam', etc.
  video_url?: string; // Optional URL for video content
  manim_code?: string; // Optional Manim code for videos
  error?: boolean; // Optional error flag
  flashcards?: Flashcard[]; // Optional flashcards array
  title?: string; // Optional title for flashcard sets or exams
  total_cards?: number; // Optional total number of cards
  usedWebSearch?: boolean; // Optional flag indicating if web search was used
  duration?: number; // Optional video duration in seconds
  think_mode?: boolean; // Mark messages originating from Think Mode (for animations only)
  is_thinking?: boolean; // Assistant placeholder bubble while waiting for response (Think Mode)
  reasoning?: string; // AI reasoning content for think mode
  thinking_time?: number; // Time spent thinking in seconds
  reasoning_tokens?: number; // Reasoning token usage (when returned by backend/OpenRouter)
  thoughts?: string[]; // Ordered list of reasoning thoughts shown to the user
  reasoning_details?: any[]; // Raw reasoning detail payload from the backend
  metadata?: any;
  // Structured web search response
  query?: string; // Web search query (when type === 'web_search')
  intent?: string; // One-line intent shown during web search loading (optional)
  queries?: string[]; // Query variants used/displayed during web search (optional)
  answer?: string; // Long-form Perplexity-style answer (when type === 'web_search')
  last_updated?: string; // ISO timestamp from backend for web search freshness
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

  // Web Search Media
  images?: Array<{
    title?: string;
    url?: string;
    image?: string;
    thumbnail?: string;
    source?: string;
  }>;
  videos?: Array<{
    title?: string;
    url?: string;
    thumbnail?: string;
    publisher?: string;
    duration?: string;
    published?: string;
  }>;

  // Fields for image uploads
  image_data?: string; // Optional base64 image data
  image_filename?: string; // Optional image filename

  // Graph mode image
  graph_image?: string; // Optional base64 graph image data

  // Generic file attachment (non-image) as base64 payload
  file_data_base64?: string; // base64 (no data URL prefix)
  file_name?: string;
  file_mime?: string;

  // Fields for Practice Exams
  exam_title?: string;
  questions?: ExamQuestion[];
  total_questions?: number;
  passing_score_percentage?: number;

  // Backend practice exam data (what we actually receive)
  practice_exam?: BackendPracticeExam;

  // Fields for MCP Tool execution
  usedMCPTool?: boolean; // Optional flag indicating if MCP tool was used
  mcpExecution?: {
    tool_name: string;
    success: boolean;
    result?: any;
    error?: string;
  };

  // Fields for Deep Research
  usedDeepResearch?: boolean;
  deepResearchData?: any; // Optional MCP execution details

  // Fields for Scroll Video Mode
  layout?: 'scroll' | 'normal'; // Video layout type
  scroll_panels?: Array<{
    title: string;
    summary?: string;
    bullets?: string[];
    duration?: number;
    diagram_plan?: any;
  }>; // Scroll video panels data
  scenes?: Array<{
    scene_index?: number;
    scene_title?: string;
    layout_profile?: string | null;
    script?: string;
    duration?: number;
    runtime_seconds?: number | null;
    has_audio?: boolean;
    teacher_extensions_count?: number;
  }>;

  // Teacher mode metadata
  teacher_mode?: boolean;
  teacher_followup?: boolean;
  teacher_extended_scene_index?: number;
  teacher_scene_index?: number;
  teacher_doubt?: string;
  teacher_session_id?: string;
  teacher_scene_checkpoints?: Array<{
    scene_index: number;
    scene_title?: string;
    start_sec: number;
    end_sec: number;
  }>;
  student_name?: string;

  // New multi-attachment support
  attachments?: Array<{
    name: string;
    type: string;
    data: string; // Base64
    isImage: boolean;
  }>;

  // Code sandbox fields
  code_sandbox?: {
    code: string;
    language: string;
    files?: { [path: string]: { code: string; language: string } };
    preview_html?: string;
    framework?: string;
    error?: string;
  };
  code_version?: number; // Version number for code artifacts in code mode
}

// Code version entry for tracking sandbox history
export interface CodeVersion {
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

export interface Certificate {
  id: string;
  userName: string;
  courseName: string;
  date: string;
  earnedAt: Date;
}

export interface Conversation {
  id: string;
  title: string;
  messages: Message[];
  createdAt: Date;
  updatedAt: Date;
  // Code mode versioning and limits
  codeVersions?: CodeVersion[];
  codeRequestCount?: number;
  maxCodeRequests?: number; // Default 7
}
