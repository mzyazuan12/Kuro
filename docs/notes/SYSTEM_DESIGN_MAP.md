# System Design Map - Frontend & Backend Architecture

**Project: Kuro - AI-Powered Educational Video Generation Platform**

This document provides a comprehensive map of the frontend and backend system architecture, including components, routes, services, and data flow.

**Last Updated:** January 19, 2026

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Frontend Architecture](#frontend-architecture)
3. [Backend Architecture](#backend-architecture)
4. [API Endpoints](#api-endpoints)
5. [Services Layer](#services-layer)
6. [External Integrations](#external-integrations)
7. [Data Flow](#data-flow)
8. [State Management](#state-management)
9. [Key Technologies](#key-technologies)
10. [Video Generation Pipeline](#video-generation-pipeline)
11. [Agent Control System](#agent-control-system)
12. [Code Generation System](#code-generation-system)

---

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER BROWSER                             │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │         Frontend (React + TypeScript + Vite)             │   │
│  │  - React Router for navigation                           │   │
│  │  - Zustand for state management                          │   │
│  │  - Supabase Auth for authentication                      │   │
│  │  - Tailwind CSS for styling                              │   │
│  └──────────────────────────────────────────────────────────┘   │
└───────────────────────────────┬─────────────────────────────────┘
                                │ HTTP/REST API
                                │ WebSocket (for streaming)
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Backend (Flask + Python)                      │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  Routes Layer (Blueprints)                               │   │
│  │  - Session management                                    │   │
│  │  - Chat generation                                       │   │
│  │  - Video rendering                                       │   │
│  │  - Voice assistant                                       │   │
│  │  - Agent controller                                      │   │
│  └──────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  Services Layer                                          │   │
│  │  - Video generation (Manim)                              │   │
│  │  - Image processing                                      │   │
│  │  - TTS/ASR                                               │   │
│  │  - Agent services                                        │   │
│  └──────────────────────────────────────────────────────────┘   │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                ┌───────────────┼───────────────┐
                ▼               ▼               ▼
        ┌───────────┐   ┌───────────┐   ┌───────────┐
        │ Supabase  │   │ OpenRouter│   │  External │
        │ (Database)│   │   (LLM)   │   │   APIs    │
        └───────────┘   └───────────┘   └───────────┘
```

---

## Mermaid System Design Diagrams

### Complete System Architecture

```mermaid
graph TB
    subgraph User["👤 User"]
        Browser[Web Browser]
    end

    subgraph Frontend["🎨 Frontend Layer"]
        React[React Application<br/>TypeScript + Vite]
        Router[React Router<br/>Navigation]
        Zustand[Zustand Stores<br/>State Management]
        Components[UI Components<br/>Chat, Video, Voice, etc.]
        Hooks[Custom Hooks<br/>useVideoProgress, etc.]
        
        React --> Router
        React --> Zustand
        React --> Components
        Components --> Hooks
    end

    subgraph API["🔌 API Layer"]
        REST[REST API Endpoints<br/>/api/*]
        WS[WebSocket<br/>Streaming]
    end

    subgraph Backend["⚙️ Backend Layer"]
        subgraph FlaskApp["Flask Application"]
            Blueprints[Route Blueprints<br/>15+ modules]
            Middleware[CORS, Auth, Utils]
        end
        
        subgraph BusinessLogic["Business Logic Services"]
            VideoGen[Video Generation<br/>Manim Pipeline]
            AgentSys[Agent System<br/>Vision + Control]
            VoiceSys[Voice System<br/>TTS + ASR]
            ImageProc[Image Processing]
            CloneSys[Clone System]
            SearchSys[Search System]
        end
    end

    subgraph Data["💾 Data Layer"]
        SupabaseDB[(Supabase<br/>PostgreSQL)]
        FileStorage[File System<br/>Videos/Audio/Images]
        Cache[JSON Cache<br/>Fallback]
    end

    subgraph External["🌐 External APIs"]
        OpenRouterAPI[OpenRouter<br/>LLM Models]
        WhisperAPI[OpenAI Whisper<br/>ASR]
        TTSAPI[TTS Services<br/>ElevenLabs/Deepgram]
        GeminiAPI[Gemini<br/>Fallback]
    end

    Browser -->|HTTPS| React
    React -->|HTTP/WS| REST
    REST -->|Request| Blueprints
    Blueprints -->|Process| BusinessLogic
    BusinessLogic -->|Query| SupabaseDB
    BusinessLogic -->|Store| FileStorage
    BusinessLogic -->|Cache| Cache
    BusinessLogic -->|Call| OpenRouterAPI
    BusinessLogic -->|Call| WhisperAPI
    BusinessLogic -->|Call| TTSAPI
    BusinessLogic -->|Call| GeminiAPI
    BusinessLogic -->|Response| Blueprints
    Blueprints -->|JSON/Stream| REST
    REST -->|Data| React

    style User fill:#e1f5ff
    style Frontend fill:#e3f2fd
    style API fill:#fff3e0
    style Backend fill:#f1f8e9
    style Data fill:#e8f5e9
    style External fill:#fce4ec
```

### Chat Message Flow

```mermaid
sequenceDiagram
    participant U as User
    participant UI as Frontend UI
    participant Store as Zustand Store
    participant API as /api/generate
    participant Route as generate.py
    participant OR as OpenRouter
    participant DB as Supabase
    participant UI2 as Frontend UI

    U->>UI: Type message
    UI->>Store: addMessage()
    Store->>API: POST /api/generate
    API->>Route: Process request
    Route->>Route: Determine mode<br/>(video/flashcard/exam/etc.)
    Route->>OR: Call LLM API
    OR-->>Route: Stream response
    Route->>Route: Process based on mode
    alt Video Mode
        Route->>Route: Generate scenes
        Route->>Route: Render with Manim
        Route->>Route: Generate audio
        Route->>Route: Mux video+audio
    else Flashcard Mode
        Route->>Route: Generate flashcards
    else Exam Mode
        Route->>Route: Generate questions
    end
    Route->>DB: Save message
    DB-->>Route: Success
    Route-->>API: Return response
    API-->>Store: Update state
    Store->>UI2: Render message
    UI2-->>U: Display result
```

### Video Generation Pipeline

```mermaid
flowchart TD
    Start([User Request:<br/>Create Video]) --> Extract[Extract Video Prompt]
    Extract --> LLM[OpenRouter API<br/>Generate Scene JSON]
    LLM --> Parse[Parse JSON<br/>List of Scenes]
    
    Parse --> Loop{For Each Scene}
    Loop --> Sanitize[Code Sanitization<br/>20+ fix functions]
    Sanitize --> Validate[AST Validation<br/>Structure Checks]
    Validate --> Inject[Code Injection<br/>Prelude + Polish]
    Inject --> Render[Manim Render<br/>Subprocess]
    
    Render --> Check{Success?}
    Check -->|Yes| VideoFile[Video File]
    Check -->|No| Retry[Retry Logic]
    Retry --> Render
    
    VideoFile --> Next{More Scenes?}
    Next -->|Yes| Loop
    Next -->|No| AudioGen[Audio Generation]
    
    AudioGen --> Segment[Script Segmentation]
    Segment --> TTS[TTS per Segment<br/>Deepgram/gTTS]
    TTS --> Timing[Extract Timing<br/>ffprobe]
    Timing --> Merge[Merge Segments]
    
    Merge --> Mux[Per-Scene Muxing<br/>ffmpeg]
    Mux --> Duration[Check Duration]
    Duration --> Pad[Padding if Needed]
    Pad --> Combine[Combine Audio+Video]
    
    Combine --> Concat[Final Concatenation<br/>Join All Scenes]
    Concat --> Store[Store Video File]
    Store --> Return([Return:<br/>video_url, audio_url])
    
    style Start fill:#e1f5ff
    style LLM fill:#fff3e0
    style Render fill:#f1f8e9
    style AudioGen fill:#fce4ec
    style Return fill:#e8f5e9
```

### Agent Control System

```mermaid
flowchart TB
    User[User Command:<br/>Click Submit Button] --> AgentZero[Agent Zero Mode<br/>/api/agent-zero/action]
    
    AgentZero --> Vision[Vision Service<br/>Screenshot Analysis]
    Vision --> Identify[Identify Target Element<br/>Button Detection]
    
    Identify --> Propose[Propose Action<br/>Click Coordinates]
    Propose --> Verify[Verification Service<br/>Action Validation]
    
    Verify --> Execute[Action Executor<br/>Execute Click]
    Execute --> Screenshot[Capture New Screenshot]
    Screenshot --> VerifyResult[Verify Result<br/>Success Check]
    
    VerifyResult -->|Success| Response[Return Success]
    VerifyResult -->|Failure| Retry{Retry?}
    Retry -->|Yes| Vision
    Retry -->|No| Error[Return Error]
    
    subgraph MacCommands["Mac Command Layer"]
        Execute --> Cmd[System Commands]
        Cmd --> AppControl[App Control<br/>Open/Close/Activate]
        Cmd --> FileOps[File Operations<br/>Create/Read/Write]
        Cmd --> WindowOps[Window Operations<br/>Resize/Move/Minimize]
        Cmd --> BrowserOps[Browser Control<br/>Navigate/Tabs]
        Cmd --> SystemOps[System Control<br/>Volume/Brightness]
    end
    
    style User fill:#e1f5ff
    style Vision fill:#fff3e0
    style Execute fill:#f1f8e9
    style MacCommands fill:#fce4ec
    style Response fill:#e8f5e9
```

### Voice Assistant Flow

```mermaid
sequenceDiagram
    participant U as User
    participant Mic as Microphone
    participant ASR as /api/whisper
    participant Voice as /api/voice/chat
    participant LLM as OpenRouter
    participant TTS as /api/tts/elevenlabs
    participant Speaker as Speaker
    participant DB as Supabase

    U->>Mic: Speak
    Mic->>ASR: Audio Data
    ASR->>ASR: Transcribe (Whisper)
    ASR-->>Mic: Text
    Mic->>Voice: POST /api/voice/chat<br/>{text, personality}
    Voice->>DB: Load personality context
    DB-->>Voice: Context
    Voice->>LLM: Stream LLM Request
    LLM-->>Voice: Stream Response Chunks
    Voice->>TTS: Generate Audio<br/>Per Chunk
    TTS-->>Voice: Audio URL
    Voice-->>Mic: Response + Audio URL
    Mic->>Speaker: Play Audio
    Speaker-->>U: Audio Output
    Voice->>DB: Save Conversation
```

### Data Flow Architecture

```mermaid
graph LR
    subgraph Client["Client Side"]
        UI[User Interface]
        LocalState[Local State<br/>Zustand]
        LocalStorage[localStorage<br/>Cache]
    end

    subgraph Network["Network Layer"]
        HTTP[HTTP Requests]
        WS[WebSocket<br/>Streaming]
    end

    subgraph Server["Server Side"]
        Routes[Route Handlers]
        Services[Business Services]
        Utils[Utility Functions]
    end

    subgraph Storage["Storage Layer"]
        Supabase[(Supabase<br/>Primary DB)]
        Files[File System<br/>Media Files]
        JSON[JSON Files<br/>Fallback]
    end

    UI --> LocalState
    LocalState --> LocalStorage
    UI --> HTTP
    UI --> WS
    HTTP --> Routes
    WS --> Routes
    Routes --> Services
    Services --> Utils
    Services --> Supabase
    Services --> Files
    Services --> JSON
    Supabase --> Services
    Files --> Services
    Services --> Routes
    Routes --> HTTP
    Routes --> WS
    HTTP --> UI
    WS --> UI

    style Client fill:#e3f2fd
    style Network fill:#fff3e0
    style Server fill:#f1f8e9
    style Storage fill:#e8f5e9
```

### Component Interaction Diagram

```mermaid
graph TB
    subgraph FrontendComponents["Frontend Components"]
        App[App.tsx]
        ChatPage[ChatPage.tsx]
        ChatLayout[ChatGPTLayout.tsx]
        ChatInput[ChatInput.tsx]
        ChatMessages[ChatMessages.tsx]
        VideoPlayer[VideoPlayer.tsx]
        VoiceUI[VoiceAssistant.tsx]
        ClassroomUI[ClassroomPage.tsx]
    end

    subgraph StateManagement["State Management"]
        ChatStore[chat-store.ts]
        MCPStore[mcp-store.ts]
    end

    subgraph BackendRoutes["Backend Routes"]
        Generate[generate.py]
        Video[video_render.py]
        Voice[voice.py]
        Agent[agent_controller.py]
        Session[session.py]
        Classroom[classrooms.py]
    end

    App --> ChatPage
    App --> ClassroomUI
    ChatPage --> ChatLayout
    ChatLayout --> ChatInput
    ChatLayout --> ChatMessages
    ChatLayout --> VideoPlayer
    ChatLayout --> VoiceUI
    
    ChatInput --> ChatStore
    ChatMessages --> ChatStore
    VideoPlayer --> ChatStore
    VoiceUI --> ChatStore
    ClassroomUI --> ChatStore
    
    ChatStore --> Generate
    ChatStore --> Video
    ChatStore --> Voice
    ChatStore --> Agent
    ChatStore --> Session
    ChatStore --> Classroom

    style FrontendComponents fill:#e3f2fd
    style StateManagement fill:#f3e5f5
    style BackendRoutes fill:#fff3e0
```

---

## Mermaid System Design Diagrams

### Complete System Architecture

```mermaid
graph TB
    subgraph User["👤 User"]
        Browser[Web Browser]
    end

    subgraph Frontend["🎨 Frontend Layer"]
        React[React Application<br/>TypeScript + Vite]
        Router[React Router<br/>Navigation]
        Zustand[Zustand Stores<br/>State Management]
        Components[UI Components<br/>Chat, Video, Voice, etc.]
        Hooks[Custom Hooks<br/>useVideoProgress, etc.]
        
        React --> Router
        React --> Zustand
        React --> Components
        Components --> Hooks
    end

    subgraph API["🔌 API Layer"]
        REST[REST API Endpoints<br/>/api/*]
        WS[WebSocket<br/>Streaming]
    end

    subgraph Backend["⚙️ Backend Layer"]
        subgraph FlaskApp["Flask Application"]
            Blueprints[Route Blueprints<br/>15+ modules]
            Middleware[CORS, Auth, Utils]
        end
        
        subgraph BusinessLogic["Business Logic Services"]
            VideoGen[Video Generation<br/>Manim Pipeline]
            AgentSys[Agent System<br/>Vision + Control]
            VoiceSys[Voice System<br/>TTS + ASR]
            ImageProc[Image Processing]
            CloneSys[Clone System]
            SearchSys[Search System]
        end
    end

    subgraph Data["💾 Data Layer"]
        SupabaseDB[(Supabase<br/>PostgreSQL)]
        FileStorage[File System<br/>Videos/Audio/Images]
        Cache[JSON Cache<br/>Fallback]
    end

    subgraph External["🌐 External APIs"]
        OpenRouterAPI[OpenRouter<br/>LLM Models]
        WhisperAPI[OpenAI Whisper<br/>ASR]
        TTSAPI[TTS Services<br/>ElevenLabs/Deepgram]
        GeminiAPI[Gemini<br/>Fallback]
    end

    Browser -->|HTTPS| React
    React -->|HTTP/WS| REST
    REST -->|Request| Blueprints
    Blueprints -->|Process| BusinessLogic
    BusinessLogic -->|Query| SupabaseDB
    BusinessLogic -->|Store| FileStorage
    BusinessLogic -->|Cache| Cache
    BusinessLogic -->|Call| OpenRouterAPI
    BusinessLogic -->|Call| WhisperAPI
    BusinessLogic -->|Call| TTSAPI
    BusinessLogic -->|Call| GeminiAPI
    BusinessLogic -->|Response| Blueprints
    Blueprints -->|JSON/Stream| REST
    REST -->|Data| React

    style User fill:#e1f5ff
    style Frontend fill:#e3f2fd
    style API fill:#fff3e0
    style Backend fill:#f1f8e9
    style Data fill:#e8f5e9
    style External fill:#fce4ec
```

### Detailed Component Architecture

```mermaid
flowchart LR
    subgraph Frontend["Frontend Components"]
        App[App.tsx<br/>Root + Routing]
        ChatPage[ChatPage.tsx<br/>Main Interface]
        ChatLayout[ChatGPTLayout.tsx<br/>Layout Wrapper]
        ChatInput[ChatInput.tsx<br/>User Input]
        ChatMessages[ChatMessages.tsx<br/>Message Display]
        VideoPlayer[VideoPlayer.tsx<br/>Video Playback]
        VoiceUI[VoiceAssistant.tsx<br/>Voice Interface]
        ClassroomUI[ClassroomPage.tsx<br/>Classroom UI]
        CodeSandbox[CodeSandbox.tsx<br/>Code Execution]
        
        App --> ChatPage
        App --> ClassroomUI
        ChatPage --> ChatLayout
        ChatLayout --> ChatInput
        ChatLayout --> ChatMessages
        ChatLayout --> VideoPlayer
        ChatLayout --> VoiceUI
        ChatLayout --> CodeSandbox
    end

    subgraph State["State Management"]
        ChatStore[chat-store.ts<br/>Main State]
        MCPStore[mcp-store.ts<br/>MCP Tools]
        UIStore[ui-store.ts<br/>UI State]
    end

    subgraph BackendRoutes["Backend Routes"]
        GenerateRoute[generate.py<br/>Chat Generation]
        VideoRoute[video_render.py<br/>Video Rendering]
        VoiceRoute[voice.py<br/>Voice Assistant]
        AgentRoute[agent_controller.py<br/>Agent Control]
        SessionRoute[session.py<br/>Sessions]
        ClassRoute[classrooms.py<br/>Classrooms]
    end

    subgraph BackendServices["Backend Services"]
        SupabaseSvc[supabase_client.py<br/>Database Operations]
        VideoSvc[video_mode_3_service.py<br/>Video Generation]
        AgentVision[agent_vision_service.py<br/>Screenshot Analysis]
        AgentTask[agent_task_manager.py<br/>Task Management]
        AgentAction[agent_action_executor.py<br/>Action Execution]
        CloneSvc[clone_service.py<br/>Website Cloning]
        ImageSvc[image_processing_service.py<br/>Image Operations]
    end

    Frontend --> State
    State -->|API Calls| BackendRoutes
    BackendRoutes --> BackendServices
    BackendServices --> SupabaseSvc

    style Frontend fill:#e3f2fd
    style State fill:#f3e5f5
    style BackendRoutes fill:#fff3e0
    style BackendServices fill:#e8f5e9
```

### Chat Message Flow

```mermaid
sequenceDiagram
    participant U as User
    participant UI as Frontend UI
    participant Store as Zustand Store
    participant API as /api/generate
    participant Route as generate.py
    participant OR as OpenRouter
    participant DB as Supabase
    participant UI2 as Frontend UI

    U->>UI: Type message
    UI->>Store: addMessage()
    Store->>API: POST /api/generate
    API->>Route: Process request
    Route->>Route: Determine mode<br/>(video/flashcard/exam/etc.)
    Route->>OR: Call LLM API
    OR-->>Route: Stream response
    Route->>Route: Process based on mode
    alt Video Mode
        Route->>Route: Generate scenes
        Route->>Route: Render with Manim
        Route->>Route: Generate audio
        Route->>Route: Mux video+audio
    else Flashcard Mode
        Route->>Route: Generate flashcards
    else Exam Mode
        Route->>Route: Generate questions
    end
    Route->>DB: Save message
    DB-->>Route: Success
    Route-->>API: Return response
    API-->>Store: Update state
    Store->>UI2: Render message
    UI2-->>U: Display result
```

### Video Generation Pipeline

```mermaid
flowchart TD
    Start([User Request:<br/>Create Video]) --> Extract[Extract Video Prompt]
    Extract --> LLM[OpenRouter API<br/>Generate Scene JSON]
    LLM --> Parse[Parse JSON<br/>List of Scenes]
    
    Parse --> Loop{For Each Scene}
    Loop --> Sanitize[Code Sanitization<br/>20+ fix functions]
    Sanitize --> Validate[AST Validation<br/>Structure Checks]
    Validate --> Inject[Code Injection<br/>Prelude + Polish]
    Inject --> Render[Manim Render<br/>Subprocess]
    
    Render --> Check{Success?}
    Check -->|Yes| VideoFile[Video File]
    Check -->|No| Retry[Retry Logic]
    Retry --> Render
    
    VideoFile --> Next{More Scenes?}
    Next -->|Yes| Loop
    Next -->|No| AudioGen[Audio Generation]
    
    AudioGen --> Segment[Script Segmentation]
    Segment --> TTS[TTS per Segment<br/>Deepgram/gTTS]
    TTS --> Timing[Extract Timing<br/>ffprobe]
    Timing --> Merge[Merge Segments]
    
    Merge --> Mux[Per-Scene Muxing<br/>ffmpeg]
    Mux --> Duration[Check Duration]
    Duration --> Pad[Padding if Needed]
    Pad --> Combine[Combine Audio+Video]
    
    Combine --> Concat[Final Concatenation<br/>Join All Scenes]
    Concat --> Store[Store Video File]
    Store --> Return([Return:<br/>video_url, audio_url])
    
    style Start fill:#e1f5ff
    style LLM fill:#fff3e0
    style Render fill:#f1f8e9
    style AudioGen fill:#fce4ec
    style Return fill:#e8f5e9
```

### Agent Control System

```mermaid
flowchart TB
    User[User Command:<br/>Click Submit Button] --> AgentZero[Agent Zero Mode<br/>/api/agent-zero/action]
    
    AgentZero --> Vision[Vision Service<br/>Screenshot Analysis]
    Vision --> Identify[Identify Target Element<br/>Button Detection]
    
    Identify --> Propose[Propose Action<br/>Click Coordinates]
    Propose --> Verify[Verification Service<br/>Action Validation]
    
    Verify --> Execute[Action Executor<br/>Execute Click]
    Execute --> Screenshot[Capture New Screenshot]
    Screenshot --> VerifyResult[Verify Result<br/>Success Check]
    
    VerifyResult -->|Success| Response[Return Success]
    VerifyResult -->|Failure| Retry{Retry?}
    Retry -->|Yes| Vision
    Retry -->|No| Error[Return Error]
    
    subgraph MacCommands["Mac Command Layer"]
        Execute --> Cmd[System Commands]
        Cmd --> AppControl[App Control<br/>Open/Close/Activate]
        Cmd --> FileOps[File Operations<br/>Create/Read/Write]
        Cmd --> WindowOps[Window Operations<br/>Resize/Move/Minimize]
        Cmd --> BrowserOps[Browser Control<br/>Navigate/Tabs]
        Cmd --> SystemOps[System Control<br/>Volume/Brightness]
    end
    
    style User fill:#e1f5ff
    style Vision fill:#fff3e0
    style Execute fill:#f1f8e9
    style MacCommands fill:#fce4ec
    style Response fill:#e8f5e9
```

### Voice Assistant Flow

```mermaid
sequenceDiagram
    participant U as User
    participant Mic as Microphone
    participant ASR as /api/whisper
    participant Voice as /api/voice/chat
    participant LLM as OpenRouter
    participant TTS as /api/tts/elevenlabs
    participant Speaker as Speaker
    participant DB as Supabase

    U->>Mic: Speak
    Mic->>ASR: Audio Data
    ASR->>ASR: Transcribe (Whisper)
    ASR-->>Mic: Text
    Mic->>Voice: POST /api/voice/chat<br/>{text, personality}
    Voice->>DB: Load personality context
    DB-->>Voice: Context
    Voice->>LLM: Stream LLM Request
    LLM-->>Voice: Stream Response Chunks
    Voice->>TTS: Generate Audio<br/>Per Chunk
    TTS-->>Voice: Audio URL
    Voice-->>Mic: Response + Audio URL
    Mic->>Speaker: Play Audio
    Speaker-->>U: Audio Output
    Voice->>DB: Save Conversation
```

### Data Flow Architecture

```mermaid
graph LR
    subgraph Client["Client Side"]
        UI[User Interface]
        LocalState[Local State<br/>Zustand]
        LocalStorage[localStorage<br/>Cache]
    end

    subgraph Network["Network Layer"]
        HTTP[HTTP Requests]
        WS[WebSocket<br/>Streaming]
    end

    subgraph Server["Server Side"]
        Routes[Route Handlers]
        Services[Business Services]
        Utils[Utility Functions]
    end

    subgraph Storage["Storage Layer"]
        Supabase[(Supabase<br/>Primary DB)]
        Files[File System<br/>Media Files]
        JSON[JSON Files<br/>Fallback]
    end

    UI --> LocalState
    LocalState --> LocalStorage
    UI --> HTTP
    UI --> WS
    HTTP --> Routes
    WS --> Routes
    Routes --> Services
    Services --> Utils
    Services --> Supabase
    Services --> Files
    Services --> JSON
    Supabase --> Services
    Files --> Services
    Services --> Routes
    Routes --> HTTP
    Routes --> WS
    HTTP --> UI
    WS --> UI

    style Client fill:#e3f2fd
    style Network fill:#fff3e0
    style Server fill:#f1f8e9
    style Storage fill:#e8f5e9
```

### Component Interaction Diagram

```mermaid
graph TB
    subgraph FrontendComponents["Frontend Components"]
        App[App.tsx]
        ChatPage[ChatPage.tsx]
        ChatLayout[ChatGPTLayout.tsx]
        ChatInput[ChatInput.tsx]
        ChatMessages[ChatMessages.tsx]
        VideoPlayer[VideoPlayer.tsx]
        VoiceUI[VoiceAssistant.tsx]
        ClassroomUI[ClassroomPage.tsx]
    end

    subgraph StateManagement["State Management"]
        ChatStore[chat-store.ts]
        MCPStore[mcp-store.ts]
    end

    subgraph BackendRoutes["Backend Routes"]
        Generate[generate.py]
        Video[video_render.py]
        Voice[voice.py]
        Agent[agent_controller.py]
        Session[session.py]
        Classroom[classrooms.py]
    end

    App --> ChatPage
    App --> ClassroomUI
    ChatPage --> ChatLayout
    ChatLayout --> ChatInput
    ChatLayout --> ChatMessages
    ChatLayout --> VideoPlayer
    ChatLayout --> VoiceUI
    
    ChatInput --> ChatStore
    ChatMessages --> ChatStore
    VideoPlayer --> ChatStore
    VoiceUI --> ChatStore
    ClassroomUI --> ChatStore
    
    ChatStore --> Generate
    ChatStore --> Video
    ChatStore --> Voice
    ChatStore --> Agent
    ChatStore --> Session
    ChatStore --> Classroom

    style FrontendComponents fill:#e3f2fd
    style StateManagement fill:#f3e5f5
    style BackendRoutes fill:#fff3e0
```

---

## Frontend Architecture

### Directory Structure

```
frontend/
├── src/
│   ├── main.tsx                 # Entry point with Supabase setup
│   ├── App.tsx                  # Root component with routing
│   ├── components/              # React components
│   │   ├── ChatPage.tsx        # Main chat interface
│   │   ├── ChatGPTLayout.tsx   # Chat layout wrapper
│   │   ├── ChatContainer.tsx   # Chat container
│   │   ├── ChatMessages.tsx    # Message list
│   │   ├── ChatInput.tsx       # Input component
│   │   ├── VideoPlayer.tsx     # Video playback
│   │   ├── VoiceAssistant.tsx  # Voice UI
│   │   ├── ClassroomPage.tsx   # Classroom management
│   │   ├── CodeSandbox.tsx     # Code execution
│   │   └── ui/                 # Reusable UI components
│   ├── store/                   # Zustand state stores
│   │   ├── chat-store.ts       # Main chat state
│   │   ├── mcp-store.ts        # MCP tool state
│   │   └── ui-store.ts         # UI state
│   ├── types/                   # TypeScript interfaces
│   │   └── index.ts            # Message, Conversation, etc.
│   ├── hooks/                   # Custom React hooks
│   │   ├── useSpeechRecognition.ts
│   │   ├── useStreamingTTS.ts
│   │   └── useVideoProgress.ts
│   ├── utils/                   # Utility functions
│   │   ├── titleGenerator.ts
│   │   └── math.ts
│   └── lib/                     # Library utilities
│       └── utils.ts
└── public/                      # Static assets
```

### Key Frontend Components

#### 1. **App.tsx** - Root Component
- Sets up React Router
- Integrates Supabase Auth
- Manages route-level authentication
- Provides theme context

**Routes:**
- `/` - Hero page
- `/chat` - Main chat interface (protected)
- `/classroom` - Classroom management (protected)
- `/courses` - Course listing (protected)
- `/schedule` - Schedule view (protected)
- `/my-videos` - Video library (protected)
- `/settings` - Settings page (protected)
- `/sign-in` - Authentication
- `/sign-up` - Registration

#### 2. **ChatGPTLayout.tsx** - Main Chat Layout
- Sidebar with conversation list
- Chat container
- Mode selector (think, video, flashcard, etc.)
- Study materials sidebar

#### 3. **ChatPage.tsx** - Chat Interface
- Message rendering
- Input handling
- Mode-specific UI (video, flashcard, exam, etc.)
- Streaming response handling

#### 4. **State Management (Zustand Stores)**

**chat-store.ts** - Main application state:
```typescript
- conversations: Conversation[]
- activeConversationId: string | null
- isLoading: boolean
- theme: 'light' | 'dark'
- videoMode, flashcardMode, practiceExamMode, etc.
- userId: string | null
- Actions: addMessage, createNewConversation, setActiveConversation, etc.
```

**mcp-store.ts** - MCP tool management:
```typescript
- tools: MCPTool[]
- executionHistory: MCPToolExecution[]
- Actions: loadTools, executeTool, etc.
```

---

## Backend Architecture

### Directory Structure

```
backend/
├── new_backend/
│   ├── app.py                   # Flask app factory
│   ├── utils.py                 # Utility functions
│   ├── storage.py               # Local JSON storage (fallback)
│   ├── routes/                  # API route blueprints
│   │   ├── session.py          # Session management
│   │   ├── conversations.py    # Conversation CRUD
│   │   ├── generate.py         # Main chat generation
│   │   ├── video_render.py     # Video rendering
│   │   ├── video_progress.py   # Video progress tracking
│   │   ├── voice.py            # Voice assistant
│   │   ├── voice_stream.py     # Streaming voice
│   │   ├── tts.py              # Text-to-speech
│   │   ├── asr.py              # Speech recognition
│   │   ├── classrooms.py       # Classroom management
│   │   ├── practice_exam.py    # Practice exams
│   │   ├── image.py            # Image upload/processing
│   │   ├── translate.py        # Translation
│   │   ├── canvas.py           # Canvas scraping
│   │   ├── agent_controller.py # Agent control (100+ endpoints)
│   │   └── debug.py            # Debug utilities
│   ├── services/                # Business logic services
│   │   ├── supabase_client.py  # Supabase wrapper
│   │   ├── video_mode_3_service.py
│   │   ├── clone_service.py
│   │   ├── agent_vision_service.py
│   │   ├── agent_task_manager.py
│   │   ├── agent_action_executor.py
│   │   ├── image_processing_service.py
│   │   ├── pdf_processing_service.py
│   │   ├── search_service.py
│   │   └── ... (20+ services)
│   ├── manim_utils/             # Manim utilities
│   │   ├── code_sanitizers.py
│   │   ├── layout_manager.py
│   │   └── manim_prelude.py
│   └── migrations/              # Database migrations
│       └── create_file_attachments_table.sql
├── supabase_service.py          # Supabase service (legacy)
└── migrations/                  # Additional migrations
    ├── create_animation_library_table.sql
    └── create_video_files_table.sql
```

### Flask Application Structure

**app.py** - Application Factory:
```python
def create_app() -> Flask:
    app = Flask(__name__)
    CORS(app, origins=["*"])
    
    # Register blueprints
    app.register_blueprint(session_bp, url_prefix="/api")
    app.register_blueprint(conversations_bp, url_prefix="/api")
    app.register_blueprint(generate_bp, url_prefix="/api")
    # ... 15+ blueprints
    
    return app
```

**Key Features:**
- Threaded server (handles long-running requests)
- CORS enabled for all origins
- Environment variable loading from `.env` files
- Health check endpoint: `/api/health`
- Route listing endpoint: `/api/debug/routes`

---

## API Endpoints

### Session Management
```
POST   /api/session                    # Create new session
```

### Conversations
```
GET    /api/conversations               # List all conversations
DELETE /api/conversations               # Delete all conversations
DELETE /api/conversations/<session_id>  # Delete specific conversation
POST   /api/conversations/<session_id>/title  # Update title
POST   /api/messages/<message_id>/graph-state  # Update graph state
```

### Chat Generation
```
POST   /api/generate                    # Main chat endpoint
       Body: {
         message: string,
         session_id: string,
         mode: string,  # 'think', 'video', 'flashcard', etc.
         language: string,
         ...
       }
```

### Video Rendering
```
POST   /api/video/render                # Render video
GET    /api/video/file/<filename>       # Get video file
GET    /api/video/progress/<session_id> # Get render progress
```

### Voice Assistant
```
POST   /api/voice/chat                  # Quick voice chat
POST   /api/voice/session               # Create voice session
GET    /api/voice/session/<id>/messages # Get session messages
DELETE /api/voice/session/<id>          # Delete session
POST   /api/voice/message               # Send voice message
POST   /api/voice/stream                # Streaming voice response
GET    /api/voice/personality           # Get personality config
```

### Text-to-Speech
```
POST   /api/tts/elevenlabs              # ElevenLabs TTS
POST   /api/tts/deepgram                # Deepgram TTS
POST   /api/tts/voicevox                # VoiceVox TTS
GET    /api/tts/file/<filename>         # Get audio file
```

### Speech Recognition
```
POST   /api/whisper                     # OpenAI Whisper transcription
```

### Classrooms
```
GET    /api/classrooms                  # List classrooms
POST   /api/classrooms                  # Create classroom
GET    /api/classrooms/<id>             # Get classroom
PUT    /api/classrooms/<id>             # Update classroom
DELETE /api/classrooms/<id>             # Delete classroom
GET    /api/classrooms/<title>/items    # Get classroom items
POST   /api/classrooms/<title>/items    # Add item to classroom
DELETE /api/classrooms/<id>/items/<item_id>  # Delete item
```

### Practice Exams
```
POST   /api/practice-exam/submit        # Submit exam answers
```

### Image Processing
```
POST   /api/upload                      # Upload image
GET    /api/uploads/<filename>          # Get uploaded image
```

### Translation
```
POST   /api/translate                   # Translate text
```

### Canvas Integration
```
POST   /api/canvas/...                  # Canvas LMS integration
```

### Agent Controller (100+ endpoints)
```
POST   /api/agent-zero/action           # Agent Zero mode
POST   /api/agent/propose               # Propose action
POST   /api/agent/verify                # Verify action
POST   /api/agent/execute-verified      # Execute verified action
POST   /api/agent/task                  # Create task
POST   /api/agent/step                  # Execute step
POST   /api/agent/stop                  # Stop agent
GET    /api/agent/status                # Get agent status

# Mac-specific commands (80+ endpoints)
POST   /api/agent/mac/command           # Execute command
POST   /api/agent/mac/app/open          # Open app
POST   /api/agent/mac/file/create       # Create file
POST   /api/agent/mac/window/resize     # Resize window
# ... and many more
```

### Debug
```
GET    /api/debug/routes                # List all routes
GET    /api/health                      # Health check
```

---

## Services Layer

### Core Services

#### 1. **SupabaseService** (`supabase_service.py`)
- Database operations for all tables
- Chat sessions and messages
- Classrooms and items
- File attachments
- Video files
- Animation library

**Key Methods:**
- `create_chat_session()`, `get_chat_sessions()`
- `add_chat_message()`, `get_chat_messages()`
- `create_classroom()`, `get_classrooms()`
- `store_video_file()`, `get_video_file()`
- `find_similar_animations()`

#### 2. **Video Generation Services**

**video_mode_3_service.py:**
- Generates educational videos using Code2Video
- Integrates with OpenRouter for scene generation
- Manages video rendering pipeline

**Manim Utilities:**
- `code_sanitizers.py` - Sanitizes Manim code
- `layout_manager.py` - Manages scene layouts
- `manim_prelude.py` - Code injection utilities

#### 3. **Agent Services**

**agent_vision_service.py:**
- Screenshot analysis
- Vision-based UI understanding
- Element detection

**agent_task_manager.py:**
- Task creation and management
- Step-by-step execution
- State tracking

**agent_action_executor.py:**
- Action execution (clicks, typing, etc.)
- Browser automation
- System command execution

**agent_verification_service.py:**
- Action verification
- Screenshot comparison
- Result validation

#### 4. **Image Processing Services**

**image_processing_service.py:**
- Image upload handling
- Format conversion
- Resizing and optimization

**image_cropper.py:**
- Smart cropping
- Region extraction

**enhanced_svg_service.py:**
- SVG generation and manipulation
- Diagram creation

#### 5. **Other Services**

**clone_service.py:**
- Website cloning
- HTML/CSS extraction
- Code generation from websites

**search_service.py:**
- Web search integration
- Result processing

**pdf_processing_service.py:**
- PDF parsing
- Text extraction

**lang_tts.py:**
- Multi-language TTS
- Voice selection

**file_storage_service.py:**
- File storage management
- Local/S3/Cloudinary integration

---

## External Integrations

### 1. **Supabase** (Database & Auth)
- **Purpose**: Primary database and authentication
- **Tables**: chat_sessions, chat_messages, classrooms, classroom_items, file_attachments, video_files, animation_library
- **Auth**: User authentication via Supabase Auth
- **RLS**: Row-level security enabled on all tables

### 2. **OpenRouter** (LLM API)
- **Purpose**: Access to multiple LLM models
- **Models Used**:
  - `xiaomi/mimo-v2-flash` - Video generation, chat
  - Configurable models for different modes
- **Endpoints**: `/api/v1/chat/completions`
- **Features**: Streaming support, reasoning mode

### 3. **OpenAI Whisper** (ASR)
- **Purpose**: Speech-to-text transcription
- **Endpoint**: `/api/whisper`
- **Model**: `whisper-1`

### 4. **TTS Services**
- **ElevenLabs**: High-quality TTS
- **Deepgram**: Aura-2 Helena voice
- **VoiceVox**: Japanese TTS
- **gTTS**: Fallback TTS

### 5. **Gemini API** (Fallback LLM)
- **Purpose**: Fallback when OpenRouter unavailable
- **Usage**: Translation, chat fallback

### 6. **Manim** (Video Rendering)
- **Purpose**: Mathematical animation generation
- **Version**: Manim CE 0.19
- **Usage**: Educational video creation

### 7. **FFmpeg** (Media Processing)
- **Purpose**: Video/audio processing
- **Operations**: Muxing, concatenation, padding, duration extraction

---

## Data Flow

### Chat Message Flow

```
User Input (Frontend)
    ↓
ChatInput.tsx → chat-store.ts
    ↓
POST /api/generate
    ↓
generate.py route handler
    ↓
Determine mode (think/video/flashcard/etc.)
    ↓
Call OpenRouter API (if needed)
    ↓
Process response based on mode
    ├─ Video Mode → video_render.py → Manim → Video file
    ├─ Flashcard Mode → Generate flashcards → Store in metadata
    ├─ Exam Mode → Generate questions → Store in metadata
    └─ Think Mode → Stream reasoning → Update message
    ↓
Save to Supabase (chat_messages table)
    ↓
Return response to frontend
    ↓
chat-store.ts → addMessage()
    ↓
ChatMessages.tsx → Render message
```

### Video Generation Flow

```
User Request: "Create a video about derivatives"
    ↓
POST /api/generate (mode: 'video')
    ↓
generate.py → Extract video prompt
    ↓
Call OpenRouter → Generate scene descriptions (JSON)
    ↓
Parse JSON → List[Scene]
    ↓
For each Scene:
    ├─ Code Sanitization (20+ fix functions)
    ├─ Validation (AST + structure checks)
    ├─ Code Injection (prelude, polish, side text)
    └─ Render (Manim subprocess)
         ├─ Success → Video file
         └─ Failure → Retry → Placeholder
    ↓
Audio Generation (Deepgram/gTTS)
    ├─ Script segmentation
    ├─ Per-segment TTS
    ├─ Timing extraction (ffprobe)
    └─ Merge segments
    ↓
Per-Scene Muxing (ffmpeg)
    ├─ Video duration check
    ├─ Padding if needed
    └─ Audio + Video mux
    ↓
Final Concatenation
    └─ Join all scenes sequentially
    ↓
Store video file
    ↓
Return: {video_url, audio_url, scenes[], total_duration}
```

### Voice Assistant Flow

```
User Audio Input
    ↓
POST /api/whisper (ASR)
    ↓
Transcribe to text
    ↓
POST /api/voice/chat or /api/voice/message
    ↓
Process with personality context
    ↓
Call OpenRouter (streaming)
    ↓
Stream response chunks
    ↓
POST /api/tts/elevenlabs (per chunk or full)
    ↓
Return audio URL
    ↓
Frontend plays audio
```

### Agent Control Flow

```
User: "Click the submit button"
    ↓
POST /api/agent-zero/action
    Body: {image_data: screenshot, prompt: "click submit"}
    ↓
agent_vision_service.py → Analyze screenshot
    ↓
Identify target element
    ↓
agent_action_executor.py → Execute click
    ↓
agent_verification_service.py → Verify result
    ↓
Return: {success: true, action: {...}, executed: true}
```

---

## State Management

### Frontend State (Zustand)

**chat-store.ts** - Main State:
```typescript
{
  // Conversations
  conversations: Conversation[]
  activeConversationId: string | null
  
  // UI State
  theme: 'light' | 'dark'
  isLoading: boolean
  isMobileSidebarOpen: boolean
  
  // Mode Flags
  videoMode: boolean
  flashcardMode: boolean
  practiceExamMode: boolean
  thinkMode: boolean
  graphMode: boolean
  codeMode: boolean
  webSearchMode: boolean
  deepResearchMode: boolean
  
  // Video State
  videoProgress: number
  videoProgressMessage: string
  
  // User
  userId: string | null
  
  // Actions
  addMessage()
  createNewConversation()
  setActiveConversation()
  loadConversationsFromBackend()
  // ... 30+ actions
}
```

**Persistence:**
- Theme, mode preferences → localStorage
- Conversations → Supabase (primary) + localStorage (cache)
- User ID → Cookie + localStorage

### Backend State

**In-Memory (JSON files - fallback):**
- `sessions_by_user.json` - Session cache
- `messages_by_session.json` - Message cache
- `voice_sessions_by_user.json` - Voice sessions
- `voice_messages_by_session.json` - Voice messages

**Primary Storage:**
- Supabase PostgreSQL database
- File system for videos/audio/images

---

## Key Technologies

### Frontend Stack
- **React 19.1.1** - UI framework
- **TypeScript 5.5.3** - Type safety
- **Vite 5.4.21** - Build tool
- **React Router 7.6.1** - Routing
- **Zustand 4.5.2** - State management
- **Tailwind CSS 3.4.19** - Styling
- **Framer Motion 11.18.2** - Animations
- **Supabase Auth Helpers** - Authentication
- **React Markdown 9.0.1** - Markdown rendering
- **KaTeX 0.16.22** - Math rendering
- **Three.js 0.164.1** - 3D graphics
- **React Three Fiber** - 3D React integration

### Backend Stack
- **Flask** - Web framework
- **Python 3.13** - Runtime
- **Flask-CORS** - CORS handling
- **Supabase Python Client** - Database client
- **Requests** - HTTP client
- **Manim CE 0.19** - Animation engine
- **FFmpeg** - Media processing
- **OpenRouter API** - LLM access
- **OpenAI API** - Whisper ASR

### Development Tools
- **ESLint** - Code linting
- **TypeScript ESLint** - TS linting
- **PostCSS** - CSS processing
- **Autoprefixer** - CSS vendor prefixes

### External Services
- **Supabase** - Database & Auth
- **OpenRouter** - LLM API gateway
- **OpenAI** - Whisper ASR
- **ElevenLabs** - TTS
- **Deepgram** - TTS
- **VoiceVox** - Japanese TTS
- **Gemini API** - Fallback LLM

---

## Environment Variables

### Backend (.env)
```bash
# Supabase
SUPABASE_URL=https://<your-project>.supabase.co
SUPABASE_SERVICE_KEY=...

# OpenRouter
OPENROUTER_API_KEY=...
OPENROUTER_VIDEO_MODEL=xiaomi/mimo-v2-flash
OPENROUTER_CHAT_MODEL=...
OPENROUTER_THINK_MODEL=...

# OpenAI
OPENAI_API_KEY=...  # For Whisper

# TTS
DEEPGRAM_API_KEY=...
ELEVENLABS_API_KEY=...

# Gemini (fallback)
GEMINI_API_KEY=...

# Video Rendering
KODISC_COMPACT=0
KODISC_SPEED=1.8
KODISC_TTS_ATEMPO=1.25
KODISC_3D_QUALITY=medium

# Server
PORT=5005
VIDEO_DEBUG=0
```

### Frontend
- Supabase URL and anon key (hardcoded in main.tsx)
- API base URL (relative paths used)

---

## Deployment Architecture

### Development
- **Frontend**: Vite dev server (localhost:5173)
- **Backend**: Flask dev server (localhost:5005)
- **Database**: Supabase cloud

### Production (Assumed)
- **Frontend**: Static build → CDN/Vercel
- **Backend**: Flask app → Server/Container
- **Database**: Supabase cloud
- **Storage**: Local filesystem or S3/Cloudinary

---

## Security Considerations

1. **Authentication**: Supabase Auth with JWT tokens
2. **Authorization**: Row-level security (RLS) on all tables
3. **CORS**: Currently open (`origins=["*"]`) - should be restricted in production
4. **API Keys**: Stored in environment variables
5. **Input Validation**: Performed in route handlers
6. **File Uploads**: Validated file types and sizes
7. **User Isolation**: All queries filtered by user_id

---

## Performance Optimizations

1. **Threaded Server**: Flask runs with `threaded=True` to handle concurrent requests
2. **Streaming**: Chat and voice responses use streaming to reduce latency
3. **Caching**: Local JSON files cache session data
4. **Lazy Loading**: Frontend components loaded on demand
5. **Video Progress**: Polling-based progress tracking for long operations
6. **Database Indexes**: Indexed on frequently queried columns

---

## Error Handling

### Frontend
- Try-catch blocks in async operations
- Error boundaries for React components
- User-friendly error messages
- Retry logic for failed requests

### Backend
- Try-catch in all route handlers
- Standardized error responses: `create_error_response()`
- Logging for debugging
- Graceful fallbacks (e.g., Gemini when OpenRouter fails)

---

## Future Architecture Considerations

1. **WebSocket Support**: Real-time updates for video progress
2. **Queue System**: Background job processing (Celery/RQ)
3. **Caching Layer**: Redis for session/data caching
4. **CDN**: Static asset delivery
5. **Microservices**: Split video rendering into separate service
6. **API Gateway**: Centralized API management
7. **Monitoring**: APM tools for performance tracking
8. **Rate Limiting**: Protect against abuse

---

## Video Generation Pipeline

### Architecture Overview

The video generation system uses **Manim (Mathematical Animation Engine)** to create educational videos from LLM-generated scene descriptions.

### Pipeline Flow

```
User Request → LLM Scene Generation → Code Sanitization → Manim Rendering → Audio Generation → Muxing → Final Video
```

### Key Components

#### 1. **KodiscRenderer** (`backend/kodisc_renderer.py`)
The core rendering engine that orchestrates the entire video generation pipeline.

**Key Methods:**
- `render_scene(manim_code, scene_name, language, background)` - Renders a single Manim scene
- `concatenate_videos(video_paths, output_path)` - Joins multiple scenes
- `mux_audio(video_path, audio_path, output_name)` - Combines video with audio
- `adjust_video_to_exact_duration(path, target_seconds)` - Speed adjustment
- `get_media_duration(path)` - Extract video duration

**Features:**
- **Prelude Injection**: Automatically injects safe wrappers for Tex/Text/MathTex
- **Code Sanitization**: 20+ fix functions for common LLM hallucinations
- **Fallback System**: Automatic retry with LaTeX/3D fallbacks on errors
- **Speed Optimization**: Clamps wait() times to prevent 5+ minute scenes
- **Error Recovery**: 3-attempt retry with progressive fallbacks

#### 2. **Code Sanitization Pipeline**

**Location:** `backend/kodisc_renderer.py` → `_sanitize_generated_code()`

**Fixes Applied:**
1. Strip markdown code fences
2. Remove hallucinated imports (manim_physics, kodisc, kodiism)
3. Fix incorrect import names (kodisc → manim_kodisc)
4. Auto-balance brackets/parentheses
5. Remove unsupported kwargs (bracket_style)
6. Fix LLM hallucination patterns:
   - `layout.left.animate(X)` → `FadeIn(X)`
   - `layout.right(content)` → `layout.add_right(content)`
   - `VGroup(self.mobjects)` → `VGroup(*self.mobjects)`
7. Strip legacy Manim imports (Colors, tex_mobject)
8. Guard bare except blocks

#### 3. **Manim Prelude System**

**Purpose:** Inject safe wrappers that prevent LaTeX/rendering crashes

**Safe Wrappers:**
- `SafeText()` - Fallback to Text() if Tex fails
- `SafeMathTex()` - Fallback to Text() if MathTex fails
- `SafeTex()` - Fallback to Text() if Tex fails
- `Safe3DText()` - 3D-compatible text rendering

**Injection Points:**
- Before class definition
- Includes all Manim imports
- Configures background color/transparency
- Sets up language-specific fonts

#### 4. **Audio Generation**

**Services:**
- **Deepgram Aura-2** (Primary) - High-quality TTS
- **ElevenLabs** (Alternative) - Premium TTS
- **gTTS** (Fallback) - Google TTS

**Process:**
1. Script segmentation by scene
2. Per-segment TTS generation
3. Timing extraction (ffprobe)
4. Segment merging
5. Duration matching with video

#### 5. **Video Muxing**

**FFmpeg Operations:**
- **Padding**: Extend video to match audio duration
- **Speed Adjustment**: Clamp to 0.75x-1.5x range
- **Concatenation**: Join scenes sequentially
- **Audio Muxing**: Combine video + audio tracks
- **Faststart**: Enable web streaming

### Error Handling

**3-Tier Fallback System:**

1. **First Attempt**: Standard Manim render
2. **LaTeX Error**: Regenerate with SafeTex fallbacks
3. **3D Error**: Switch to Cairo renderer
4. **Import Error**: Surgically remove missing module
5. **Final Attempt**: Retry with all fallbacks enabled

**Timeout Protection:**
- 600s render timeout per scene
- Speed optimization clamps wait() to 3s max
- Automatic placeholder on fatal errors

### Performance Optimizations

- **Subprocess Isolation**: Each scene renders in separate process
- **Parallel Processing**: Multiple scenes can render concurrently
- **Caching**: Reuse rendered scenes when possible
- **Fast Remux**: Use `-c:v copy` instead of re-encoding
- **Progress Tracking**: Real-time updates via `/api/video/progress`

---

## Agent Control System

### Overview

The Agent Control System provides autonomous screen control capabilities, allowing the AI to interact with the user's computer through vision-based UI understanding and action execution.

### Architecture

```
Screenshot → Vision Analysis → Action Proposal → Verification → Execution → Result
```

### Key Components

#### 1. **Agent Vision Service** (`agent_vision_service.py`)
- **Screenshot Analysis**: Identifies UI elements and their positions
- **Action Planning**: Determines best action to achieve goal
- **Duplicate Detection**: Prevents repeating failed actions
- **History Tracking**: Maintains action context

#### 2. **Agent Task Manager** (`agent_task_manager.py`)
- **Task Lifecycle**: Create, execute, complete, stop
- **Step Management**: Track individual actions within tasks
- **State Machine**: IDLE → EXECUTING → COMPLETED/FAILED/STOPPED
- **History**: Maintains completed steps to prevent loops

#### 3. **Agent Action Executor** (`agent_action_executor.py`)
- **Click Actions**: Precise coordinate-based clicking
- **Type Actions**: Keyboard input simulation
- **Scroll Actions**: Directional scrolling
- **System Commands**: Terminal, app control, volume, etc.

#### 4. **Agent Verification Service** (`agent_verification_service.py`)
- **Position Verification**: Confirms target element at coordinates
- **Cropped Verification**: Enhanced accuracy for dense UIs
- **Tab Bar Verification**: Specialized for browser tabs
- **Confidence Scoring**: High-confidence actions skip verification

### API Modes

#### **Agent Zero Mode** (`/api/agent-zero/action`)
Streamlined, near-zero latency control:
- Minimal prompt overhead
- Direct action execution
- No parseIntent complexity
- Strictly agent-only (no general chat)

**Request:**
```json
{
  "image_data": "data:image/png;base64,...",
  "prompt": "Click the submit button"
}
```

**Response:**
```json
{
  "mode": "action",
  "action": {
    "type": "click",
    "x_percent": 75.5,
    "y_percent": 42.3,
    "element_type": "button",
    "element_label": "Submit"
  },
  "executed": true
}
```

#### **Verification Loop Mode**
3-step process for high-accuracy control:

1. **Propose** (`/api/agent/propose`) - Analyze and suggest action
2. **Verify** (`/api/agent/verify`) - Confirm target position
3. **Execute** (`/api/agent/execute-verified`) - Perform action

**Enhanced Verification:**
- `/api/agent/verify-cropped` - Crop region for dense UIs
- `/api/agent/verify-tab` - Specialized tab bar verification
- `/api/agent/move-cursor` - Visual verification with cursor

### Action Types

**Screen Actions:**
- `click` - Click at coordinates
- `type` - Keyboard input
- `scroll` - Directional scrolling
- `move_cursor_only` - Position cursor without clicking

**System Actions:**
- `open_app` - Launch application
- `open_url` - Open URL in browser
- `quit_app` - Close application
- `terminal_command` - Execute in Terminal
- `run_shell` - Direct shell execution
- `volume` / `mute` / `unmute` - Audio control
- `screenshot` - Capture screen
- `say` - Text-to-speech
- `spotlight` - Spotlight search
- `brightness` - Display brightness
- `clipboard` - Clipboard operations

### Duplicate Detection

**Problem:** Agent repeating same failed action in loop

**Solution:** Action history tracking with 3-strike rule
- Records last 10 actions
- Blocks action if repeated 3+ times
- Returns `duplicate_blocked` status
- Forces agent to try different approach

### Mac Command Service

**100+ macOS-specific endpoints** for comprehensive system control:
- Window management (resize, move, minimize)
- File operations (create, delete, move)
- App control (open, quit, focus)
- System settings (volume, brightness, network)
- Finder operations (navigate, search)
- Dock management
- Mission Control / Spaces

---

## Code Generation System

### Overview

The Code Generation System enables the AI to create interactive web applications (HTML/CSS/JS) from natural language descriptions.

### Architecture

```
User Prompt → LLM Code Generation → Code Extraction → Multi-File Parsing → Preview Generation → Execution
```

### Key Components

#### 1. **Code Project Service** (`code_project_service.py`)

**Purpose:** Extract structured code artifacts from LLM responses

**Key Methods:**
- `parse_llm_response(llm_response)` - Extract all code files
- `_extract_annotated_code_blocks()` - Parse ```language file="path" blocks
- `_extract_index_html()` - Extract main HTML file
- `_ensure_full_html()` - Wrap fragments in complete HTML document

**Supported Formats:**

1. **Annotated Code Blocks:**
```markdown
```html file="index.html"
<!DOCTYPE html>
<html>...</html>
```

```css file="styles.css"
body { margin: 0; }
```
```

2. **Standard Code Blocks:**
```markdown
```html
<!DOCTYPE html>
<html>...</html>
```
```

3. **Inline HTML:**
```markdown
Here's your app:

<!DOCTYPE html>
<html>...</html>
```

#### 2. **Code Sandbox Component** (`frontend/src/components/CodeSandbox.tsx`)

**Features:**
- **Live Preview**: Real-time iframe rendering
- **Multi-File Support**: Tabs for HTML/CSS/JS files
- **Version History**: Track code iterations
- **Branch Conversations**: Fork code at specific version
- **Download**: Export as ZIP
- **Fullscreen Mode**: Expanded preview

**Code Version Tracking:**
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

#### 3. **Code Mode State Management**

**Store:** `chat-store.ts`

**State:**
```typescript
{
  codeMode: boolean,
  cloneMode: boolean,  // Sub-mode for website cloning
  codeVersions: CodeVersion[],
  codeRequestCount: number,
  maxCodeRequests: 7  // Capacity limit per conversation
}
```

**Actions:**
- `toggleCodeMode()` - Enable/disable code generation
- `toggleCloneMode()` - Enable website cloning
- `addCodeVersion()` - Save new code iteration
- `branchCodeConversation()` - Fork at specific version
- `isCodeChatAtCapacity()` - Check if limit reached

#### 4. **Website Cloning** (`clone_service.py`)

**Purpose:** Clone existing websites and generate editable code

**Process:**
1. Fetch website HTML
2. Extract inline CSS/JS
3. Download external resources
4. Generate standalone HTML
5. Return editable code

**Features:**
- Inline external stylesheets
- Embed images as data URLs
- Extract JavaScript
- Preserve layout and styling

### Code Generation Flow

```
User: "Create a todo app"
    ↓
POST /api/generate (codeMode: true)
    ↓
LLM generates HTML/CSS/JS
    ↓
code_project_service.parse_llm_response()
    ↓
Extract files: {
  "index.html": { code: "...", language: "html" },
  "styles.css": { code: "...", language: "css" },
  "script.js": { code: "...", language: "javascript" }
}
    ↓
Save to message.code_sandbox
    ↓
Frontend renders in CodeSandbox component
    ↓
User can edit, download, or branch
```

### Framework Detection

**Supported Frameworks:**
- Next.js (detected from prompt keywords)
- React (detected from code patterns)
- Vue (detected from code patterns)
- Vanilla HTML/CSS/JS (default)

**Framework-Specific Handling:**
- Next.js: Generate proper file structure
- React: Include JSX transpilation
- Vue: Include Vue runtime

### Capacity Management

**Problem:** Unlimited code requests can overwhelm system

**Solution:** 7-request limit per conversation
- `codeRequestCount` tracks requests
- `maxCodeRequests` defines limit
- `isCodeChatAtCapacity()` checks status
- UI shows "X/7 requests used"
- User must start new conversation after limit

### Preview Generation

**Iframe Sandbox:**
```html
<iframe
  sandbox="allow-scripts allow-same-origin"
  srcDoc={previewHtml}
  style={{ width: '100%', height: '100%' }}
/>
```

**Security:**
- Sandboxed execution
- No network access (unless explicitly allowed)
- Isolated from parent page
- CSP headers applied

---

## Notes

- The system uses a hybrid storage approach: Supabase (primary) + JSON files (fallback)
- Video rendering is CPU-intensive and runs in subprocesses with 600s timeout
- Agent controller has 100+ endpoints for comprehensive Mac automation
- The frontend supports multiple "modes" that change the behavior of the chat interface
- All user data is isolated using user_id filtering and RLS policies
- Code generation has a 7-request capacity limit per conversation
- Video generation uses 3-tier fallback system for error recovery
- Agent actions use duplicate detection to prevent infinite loops
