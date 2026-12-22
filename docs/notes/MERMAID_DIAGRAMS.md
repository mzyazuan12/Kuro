```mermaid
graph TB
    subgraph User["👤 User"]
        Browser[Web Browser]
    end

    subgraph Frontend["🎨 Frontend Layer - React + TypeScript"]
        React[React Application<br/>TypeScript + Vite]
        Router[React Router<br/>Navigation]
        Zustand[Zustand Stores<br/>State Management]
        Components[UI Components<br/>Chat, Video, Voice, Classroom]
        Hooks[Custom Hooks<br/>useVideoProgress, useSpeechRecognition]
        
        React --> Router
        React --> Zustand
        React --> Components
        Components --> Hooks
        
        subgraph FrontendComponents["Frontend Components"]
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
        
        subgraph StateManagement["State Management"]
            ChatStore[chat-store.ts<br/>Main State]
            MCPStore[mcp-store.ts<br/>MCP Tools]
            UIStore[ui-store.ts<br/>UI State]
        end
        
        Components --> StateManagement
        StateManagement --> ChatStore
    end

    subgraph API["🔌 API Layer"]
        REST[REST API Endpoints<br/>/api/*]
        WS[WebSocket<br/>Streaming]
    end

    subgraph Backend["⚙️ Backend Layer - Flask + Python"]
        subgraph FlaskApp["Flask Application"]
            Blueprints[Route Blueprints<br/>15+ modules]
            Middleware[CORS, Auth, Utils]
        end
        
        subgraph BackendRoutes["Backend Routes"]
            GenerateRoute[generate.py<br/>Chat Generation]
            VideoRoute[video_render.py<br/>Video Rendering]
            VoiceRoute[voice.py<br/>Voice Assistant]
            AgentRoute[agent_controller.py<br/>Agent Control - 100+ endpoints]
            SessionRoute[session.py<br/>Sessions]
            ClassRoute[classrooms.py<br/>Classrooms]
            TTSRoute[tts.py<br/>Text-to-Speech]
            ASRRoute[asr.py<br/>Speech Recognition]
            ImageRoute[image.py<br/>Image Processing]
            CanvasRoute[canvas.py<br/>Canvas Integration]
        end
        
        subgraph BusinessLogic["Business Logic Services"]
            VideoGen[Video Generation Service<br/>Manim Pipeline + Code2Video]
            AgentSys[Agent System<br/>Vision + Task + Action + Verification]
            VoiceSys[Voice System<br/>TTS + ASR Processing]
            ImageProc[Image Processing Service<br/>Upload, Crop, Enhance]
            CloneSys[Clone Service<br/>Website Cloning]
            SearchSys[Search Service<br/>Web Search Integration]
            SupabaseSvc[Supabase Service<br/>Database Operations]
        end
        
        Blueprints --> BackendRoutes
        BackendRoutes --> BusinessLogic
    end

    subgraph Data["💾 Data Layer"]
        SupabaseDB[(Supabase PostgreSQL<br/>- chat_sessions<br/>- chat_messages<br/>- classrooms<br/>- classroom_items<br/>- file_attachments<br/>- video_files<br/>- animation_library)]
        FileStorage[File System<br/>Videos/Audio/Images]
        Cache[JSON Cache<br/>Fallback Storage]
    end

    subgraph External["🌐 External APIs"]
        OpenRouterAPI[OpenRouter<br/>LLM Models<br/>xiaomi/mimo-v2-flash]
        WhisperAPI[OpenAI Whisper<br/>Speech Recognition<br/>whisper-1]
        TTSAPI[TTS Services<br/>ElevenLabs/Deepgram/VoiceVox]
        GeminiAPI[Gemini API<br/>Fallback LLM]
    end

    subgraph VideoPipeline["🎬 Video Generation Pipeline"]
        ExtractPrompt[Extract Video Prompt]
        LLMGen[OpenRouter API<br/>Generate Scene JSON]
        ParseScenes[Parse JSON<br/>List of Scenes]
        Sanitize[Code Sanitization<br/>20+ fix functions]
        Validate[AST Validation<br/>Structure Checks]
        Inject[Code Injection<br/>Prelude + Polish]
        Render[Manim Render<br/>Subprocess]
        AudioGen[Audio Generation<br/>TTS per Segment]
        Mux[Per-Scene Muxing<br/>ffmpeg]
        Concat[Final Concatenation<br/>Join All Scenes]
        
        ExtractPrompt --> LLMGen
        LLMGen --> ParseScenes
        ParseScenes --> Sanitize
        Sanitize --> Validate
        Validate --> Inject
        Inject --> Render
        Render --> AudioGen
        AudioGen --> Mux
        Mux --> Concat
    end

    subgraph AgentFlow["🤖 Agent Control Flow"]
        UserCmd[User Command]
        Vision[Vision Service<br/>Screenshot Analysis]
        Identify[Identify Target Element]
        Propose[Propose Action]
        Verify[Verification Service]
        Execute[Action Executor<br/>Execute Click/Type/etc.]
        MacCmd[Mac Commands<br/>App/File/Window/Browser Control]
        
        UserCmd --> Vision
        Vision --> Identify
        Identify --> Propose
        Propose --> Verify
        Verify --> Execute
        Execute --> MacCmd
    end

    subgraph VoiceFlow["🎤 Voice Assistant Flow"]
        Speech[User Speech]
        ASRTrans[ASR Transcription<br/>Whisper]
        VoiceProcess[Voice Processing<br/>Personality Context]
        LLMResponse[LLM Response<br/>OpenRouter Stream]
        TTSGen[TTS Generation<br/>ElevenLabs/Deepgram]
        AudioPlay[Audio Playback]
        
        Speech --> ASRTrans
        ASRTrans --> VoiceProcess
        VoiceProcess --> LLMResponse
        LLMResponse --> TTSGen
        TTSGen --> AudioPlay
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
    
    ChatStore -->|API Calls| GenerateRoute
    ChatStore -->|API Calls| VideoRoute
    ChatStore -->|API Calls| VoiceRoute
    ChatStore -->|API Calls| AgentRoute
    ChatStore -->|API Calls| SessionRoute
    ChatStore -->|API Calls| ClassRoute
    
    VideoRoute --> VideoGen
    VideoGen --> VideoPipeline
    VideoPipeline --> FileStorage
    
    AgentRoute --> AgentSys
    AgentSys --> AgentFlow
    AgentFlow --> MacCmd
    
    VoiceRoute --> VoiceSys
    VoiceSys --> VoiceFlow
    VoiceFlow --> TTSAPI
    
    BusinessLogic --> SupabaseSvc
    SupabaseSvc --> SupabaseDB

    style User fill:#e1f5ff
    style Frontend fill:#e3f2fd
    style API fill:#fff3e0
    style Backend fill:#f1f8e9
    style Data fill:#e8f5e9
    style External fill:#fce4ec
    style VideoPipeline fill:#fff9c4
    style AgentFlow fill:#f3e5f5
    style VoiceFlow fill:#e0f2f1
    style FrontendComponents fill:#e3f2fd
    style StateManagement fill:#f3e5f5
    style BackendRoutes fill:#fff3e0
    style BusinessLogic fill:#e8f5e9
```
