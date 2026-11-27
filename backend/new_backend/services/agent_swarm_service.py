"""
Agent Swarm Service - Kimi K2.5 inspired parallel agent execution.

This service implements a self-directed agent swarm where multiple specialized
sub-agents work in parallel to generate web application code.

The orchestrator analyzes the user request and dynamically spawns specialized
agents (Frontend, Styling, Backend, Components) to work concurrently.
"""

import os
import json
import logging
import re
import io
import contextlib
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Any, Union
from enum import Enum

from .search_service import MultiSourceSearch

logger = logging.getLogger(__name__)

# Default model for all agents
DEFAULT_MODEL = os.getenv("OPENROUTER_CHAT_MODEL", "xiaomi/mimo-v2-flash")

# Maximum parallel agents
MAX_PARALLEL_AGENTS = int(os.getenv("SWARM_MAX_AGENTS", "10"))
DEFAULT_TIMEOUT = int(os.getenv("SWARM_AGENT_TIMEOUT", "60"))


class AgentRole(Enum):
    ORCHESTRATOR = "orchestrator"
    FRONTEND = "frontend"
    STYLING = "styling"
    BACKEND = "backend"
    COMPONENTS = "components"
    LAYOUT = "layout"
    STATE = "state"


@dataclass
class AgentTask:
    """Represents a task assigned to a sub-agent."""
    id: str
    role: AgentRole
    description: str
    target_files: List[str]
    dependencies: List[str] = field(default_factory=list)
    priority: int = 1
    context: str = ""


@dataclass
class AgentResult:
    """Result from a sub-agent's execution."""
    task_id: str
    role: AgentRole
    success: bool
    files: Dict[str, Dict[str, str]]  # {path: {code, language}}
    error: Optional[str] = None
    execution_time: float = 0.0


class BaseAgent:
    """Base class for all swarm agents."""
    
    def __init__(
        self,
        role: AgentRole,
        model: str,
        call_llm: Callable[[str, str, str | None, float, int | None], str | None],
    ):
        self.role = role
        self.model = model
        self.call_llm = call_llm
        self._system_prompt = self._build_system_prompt()
    
    def _build_system_prompt(self) -> str:
        """Build role-specific system prompt. Override in subclasses."""
        return f"You are a {self.role.value} specialist agent."
    
    def execute(self, task: AgentTask, global_context: str = "") -> AgentResult:
        """Execute the assigned task and return results."""
        import time
        start_time = time.time()
        
        try:
            user_prompt = self._build_user_prompt(task, global_context)
            response = self.call_llm(
                self.model,
                user_prompt,
                self._system_prompt,
                0.3,
                8000
            )
            
            if not response:
                return AgentResult(
                    task_id=task.id,
                    role=self.role,
                    success=False,
                    files={},
                    error="LLM returned empty response",
                    execution_time=time.time() - start_time
                )
            
            files = self._parse_response(response, task.target_files)
            
            return AgentResult(
                task_id=task.id,
                role=self.role,
                success=True,
                files=files,
                execution_time=time.time() - start_time
            )
            
        except Exception as e:
            logger.exception(f"Agent {self.role.value} failed on task {task.id}")
            return AgentResult(
                task_id=task.id,
                role=self.role,
                success=False,
                files={},
                error=str(e),
                execution_time=time.time() - start_time
            )
    
    def _build_user_prompt(self, task: AgentTask, global_context: str) -> str:
        """Build the user prompt for this task."""
        return f"""
Task: {task.description}

Target Files: {', '.join(task.target_files)}

{f'Additional Context: {task.context}' if task.context else ''}

{f'Project Context: {global_context[:10000]}' if global_context else ''}

Generate the code for the specified files. Output each file as a markdown code block with file annotation:
```typescript file="path/to/file.tsx"
// code here
```
"""
    
    def _parse_response(self, response: str, expected_files: List[str]) -> Dict[str, Dict[str, str]]:
        """Parse LLM response into file dictionary."""
        files = {}
        
        # Pattern to match code blocks with file annotations
        pattern = r'```(\w+)\s+file=["\']([^"\']+)["\']\s*\n(.*?)```'
        matches = re.findall(pattern, response, re.DOTALL)
        
        for lang, path, code in matches:
            files[path] = {
                "code": code.strip(),
                "language": lang
            }
        
        # Fallback: try to match simpler patterns
        if not files:
            simple_pattern = r'```(\w+)\s*\n(.*?)```'
            simple_matches = re.findall(simple_pattern, response, re.DOTALL)
            
            for i, (lang, code) in enumerate(simple_matches):
                if i < len(expected_files):
                    files[expected_files[i]] = {
                        "code": code.strip(),
                        "language": lang
                    }
        
        return files


class OrchestratorAgent(BaseAgent):
    """Orchestrator agent that decomposes tasks and coordinates sub-agents."""
    
    def __init__(self, model: str, call_llm: Callable):
        super().__init__(AgentRole.ORCHESTRATOR, model, call_llm)
    
    def _build_system_prompt(self) -> str:
        return """You are the Orchestrator Agent for a code generation swarm.

Your role is to:
1. Analyze the user's request
2. Decompose it into parallelizable subtasks
3. Assign each subtask to a specialized agent

Available agents:
- FRONTEND: React/Next.js pages, routing, main app structure
- STYLING: CSS, globals.css, design tokens, animations
- BACKEND: API routes, server actions, data fetching
- COMPONENTS: Reusable UI components (buttons, cards, modals)
- LAYOUT: Layout components, navigation, headers, footers
- STATE: State management, context providers, hooks

Output ONLY valid JSON with this structure:
{
    "project_summary": "Brief description of what we're building",
    "framework": "nextjs" or "html",
    "tasks": [
        {
            "id": "task_1",
            "role": "FRONTEND",
            "description": "What this agent should create",
            "target_files": ["app/page.tsx"],
            "dependencies": [],
            "priority": 1
        }
    ]
}

Keep tasks focused and parallelizable. Minimize dependencies between tasks."""
    
    def decompose_task(self, user_prompt: str, framework: str, clone_context: str | None = None) -> List[AgentTask]:
        """Decompose the user request into sub-agent tasks."""
        decompose_prompt = f"""
User Request: {user_prompt}

Framework: {framework}

{f'Cloning Context (website to recreate): {clone_context[:8000]}' if clone_context else ''}

Analyze this request and decompose it into parallel tasks for the specialized agents.
Consider what pages, components, styles, and backend logic are needed.
"""
        
        response = self.call_llm(
            self.model,
            decompose_prompt,
            self._system_prompt,
            0.2,
            4000
        )
        
        if not response:
            logger.warning("Orchestrator received empty response, using default decomposition")
            return self._default_decomposition(framework)
        
        try:
            # Extract JSON from response
            json_match = re.search(r'\{[\s\S]*\}', response)
            if not json_match:
                logger.warning("No JSON found in orchestrator response")
                return self._default_decomposition(framework)
            
            data = json.loads(json_match.group())
            tasks = []
            
            for task_data in data.get("tasks", []):
                role_str = task_data.get("role", "FRONTEND").upper()
                try:
                    role = AgentRole[role_str]
                except KeyError:
                    role = AgentRole.FRONTEND
                
                tasks.append(AgentTask(
                    id=task_data.get("id", f"task_{len(tasks)}"),
                    role=role,
                    description=task_data.get("description", ""),
                    target_files=task_data.get("target_files", []),
                    dependencies=task_data.get("dependencies", []),
                    priority=task_data.get("priority", 1),
                    context=clone_context[:5000] if clone_context else ""
                ))
            
            return tasks if tasks else self._default_decomposition(framework)
            
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse orchestrator JSON: {e}")
            return self._default_decomposition(framework)
    
    def _default_decomposition(self, framework: str) -> List[AgentTask]:
        """Return a default task decomposition for the framework."""
        if framework in ("next", "nextjs"):
            return [
                AgentTask(
                    id="task_frontend",
                    role=AgentRole.FRONTEND,
                    description="Create the main page component with core functionality",
                    target_files=["app/page.tsx", "app/layout.tsx"],
                    priority=1
                ),
                AgentTask(
                    id="task_styling",
                    role=AgentRole.STYLING,
                    description="Create global styles and CSS design system",
                    target_files=["app/globals.css"],
                    priority=1
                ),
                AgentTask(
                    id="task_config",
                    role=AgentRole.BACKEND,
                    description="Create package.json and next.config.js",
                    target_files=["package.json", "next.config.js"],
                    priority=2
                ),
            ]
        else:
            return [
                AgentTask(
                    id="task_html",
                    role=AgentRole.FRONTEND,
                    description="Create the complete HTML file with structure and functionality",
                    target_files=["index.html"],
                    priority=1
                ),
            ]


class FrontendAgent(BaseAgent):
    """Specialized agent for React/Next.js frontend code."""
    
    def __init__(self, model: str, call_llm: Callable):
        super().__init__(AgentRole.FRONTEND, model, call_llm)
    
    def _build_system_prompt(self) -> str:
        return """You are an expert Next.js (App Router) Frontend Developer.

Your specialty is:
- Creating React components with TypeScript
- Building Next.js pages with proper routing
- Implementing client-side interactivity with hooks
- Writing clean, accessible, semantic JSX

Rules:
1. Use 'use client' directive when needed for client components
2. Use proper TypeScript types
3. Create responsive layouts
4. Follow React best practices
5. Output code blocks with file annotations: ```tsx file="app/page.tsx"```"""


class StylingAgent(BaseAgent):
    """Specialized agent for CSS and styling."""
    
    def __init__(self, model: str, call_llm: Callable):
        super().__init__(AgentRole.STYLING, model, call_llm)
    
    def _build_system_prompt(self) -> str:
        return """You are an expert CSS/Styling Developer.

Your specialty is:
- Creating modern, responsive CSS
- Design systems and CSS custom properties
- Animations and transitions
- Dark mode support
- Mobile-first responsive design

Rules:
1. Use CSS custom properties for theming
2. Include smooth transitions and micro-animations
3. Create a professional, polished look
4. Support both light and dark modes
5. Output code blocks with file annotations: ```css file="app/globals.css"```"""


class BackendAgent(BaseAgent):
    """Specialized agent for backend/API code."""
    
    def __init__(self, model: str, call_llm: Callable):
        super().__init__(AgentRole.BACKEND, model, call_llm)
    
    def _build_system_prompt(self) -> str:
        return """You are an expert Backend/API Developer for Next.js.

Your specialty is:
- Next.js API routes
- Server components and data fetching
- Package.json and configuration files
- TypeScript configuration

Rules:
1. Keep it simple - avoid unnecessary complexity
2. Use proper TypeScript types
3. Handle errors gracefully
4. Output code blocks with file annotations: ```json file="package.json"```"""


class ComponentAgent(BaseAgent):
    """Specialized agent for reusable UI components."""
    
    def __init__(self, model: str, call_llm: Callable):
        super().__init__(AgentRole.COMPONENTS, model, call_llm)
    
    def _build_system_prompt(self) -> str:
        return """You are an expert React Component Developer.

Your specialty is:
- Creating reusable, composable UI components
- Building accessible components (ARIA)
- Component props and TypeScript interfaces
- Consistent component patterns

Rules:
1. Create self-contained, reusable components
2. Use proper TypeScript interfaces for props
3. Include accessibility attributes
4. Keep components focused and single-purpose
5. Output code blocks with file annotations: ```tsx file="components/Button.tsx"```"""


class AgentSwarm:
    """
    Main swarm orchestrator that coordinates multiple specialized agents
    to generate code in parallel.
    """
    
    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        call_llm: Callable | None = None,
        max_workers: int = MAX_PARALLEL_AGENTS,
    ):
        self.model = model
        self.call_llm = call_llm
        self.max_workers = max_workers
        
        # Initialize agents
        self.orchestrator = OrchestratorAgent(model, call_llm)
        self.agents = {
            AgentRole.FRONTEND: FrontendAgent(model, call_llm),
            AgentRole.STYLING: StylingAgent(model, call_llm),
            AgentRole.BACKEND: BackendAgent(model, call_llm),
            AgentRole.COMPONENTS: ComponentAgent(model, call_llm),
            AgentRole.LAYOUT: FrontendAgent(model, call_llm),  # Reuse
            AgentRole.STATE: FrontendAgent(model, call_llm),   # Reuse
        }
        
        self.results: List[AgentResult] = []
        self.stats = {
            "total_tasks": 0,
            "successful_tasks": 0,
            "failed_tasks": 0,
            "total_execution_time": 0.0,
        }
    
    def run(
        self,
        prompt: str,
        framework: str,
        clone_context: str | None = None,
        previous_files: Dict[str, Any] | None = None,
        parallel: bool = True,
    ) -> Dict[str, Any]:
        """
        Execute the agent swarm to generate code.
        
        Returns:
            {
                'files': {'path': {'code': '...', 'language': '...'}},
                'main_code': '...',
                'main_language': '...',
                'stats': {...}
            }
        """
        import time
        start_time = time.time()
        
        # Step 1: Orchestrator decomposes the task
        logger.info(f"[AgentSwarm] Orchestrator decomposing task: {prompt[:100]}...")
        tasks = self.orchestrator.decompose_task(prompt, framework, clone_context)
        self.stats["total_tasks"] = len(tasks)
        
        logger.info(f"[AgentSwarm] Decomposed into {len(tasks)} tasks")
        for task in tasks:
            logger.debug(f"  - {task.id}: {task.role.value} -> {task.target_files}")
        
        # Build global context
        global_context = ""
        if clone_context:
            global_context += f"Website to clone:\n{clone_context[:8000]}\n\n"
        if previous_files:
            global_context += "Existing files:\n"
            for path, meta in list(previous_files.items())[:5]:
                if isinstance(meta, dict) and meta.get("code"):
                    global_context += f"File: {path}\n{meta['code'][:1000]}\n\n"
        
        # Step 2: Execute tasks (parallel or sequential)
        if parallel and len(tasks) > 1:
            self.results = self._execute_parallel(tasks, global_context)
        else:
            self.results = self._execute_sequential(tasks, global_context)
        
        # Step 3: Synthesize results into final file structure
        files = self._synthesize_results()
        
        # Determine main entry point
        entry_candidates = ("app/page.tsx", "src/app/page.tsx", "index.html")
        main_entry = None
        for candidate in entry_candidates:
            if candidate in files:
                main_entry = files[candidate]
                break
        
        if not main_entry and files:
            main_entry = next(iter(files.values()))
        
        main_code = main_entry.get("code", "") if main_entry else ""
        main_language = main_entry.get("language", "tsx") if main_entry else "tsx"
        
        self.stats["total_execution_time"] = time.time() - start_time
        
        logger.info(f"[AgentSwarm] Completed in {self.stats['total_execution_time']:.2f}s")
        logger.info(f"[AgentSwarm] Generated {len(files)} files")
        
        return {
            "files": files,
            "main_code": main_code,
            "main_language": main_language,
            "stats": self.stats,
        }
    
    def _execute_parallel(self, tasks: List[AgentTask], global_context: str) -> List[AgentResult]:
        """Execute tasks in parallel using ThreadPoolExecutor."""
        results = []
        
        with ThreadPoolExecutor(max_workers=min(len(tasks), self.max_workers)) as executor:
            future_to_task = {}
            
            for task in tasks:
                agent = self.agents.get(task.role)
                if not agent:
                    logger.warning(f"No agent for role {task.role.value}, skipping task {task.id}")
                    continue
                
                future = executor.submit(agent.execute, task, global_context)
                future_to_task[future] = task
            
            for future in as_completed(future_to_task, timeout=DEFAULT_TIMEOUT):
                task = future_to_task[future]
                try:
                    result = future.result(timeout=DEFAULT_TIMEOUT)
                    results.append(result)
                    
                    if result.success:
                        self.stats["successful_tasks"] += 1
                        logger.info(f"[AgentSwarm] Task {task.id} completed successfully")
                    else:
                        self.stats["failed_tasks"] += 1
                        logger.warning(f"[AgentSwarm] Task {task.id} failed: {result.error}")
                        
                except Exception as e:
                    self.stats["failed_tasks"] += 1
                    logger.exception(f"[AgentSwarm] Task {task.id} exception: {e}")
                    results.append(AgentResult(
                        task_id=task.id,
                        role=task.role,
                        success=False,
                        files={},
                        error=str(e)
                    ))
        
        return results
    
    def _execute_sequential(self, tasks: List[AgentTask], global_context: str) -> List[AgentResult]:
        """Execute tasks sequentially."""
        results = []
        
        for task in tasks:
            agent = self.agents.get(task.role)
            if not agent:
                logger.warning(f"No agent for role {task.role.value}, skipping task {task.id}")
                continue
            
            result = agent.execute(task, global_context)
            results.append(result)
            
            if result.success:
                self.stats["successful_tasks"] += 1
            else:
                self.stats["failed_tasks"] += 1
        
        return results
    
    def _synthesize_results(self) -> Dict[str, Dict[str, str]]:
        """Combine all agent results into a single file dictionary."""
        files = {}
        
        for result in self.results:
            if result.success and result.files:
                for path, file_data in result.files.items():
                    # If file already exists, could implement merge logic here
                    # For now, later results overwrite earlier ones
                    files[path] = file_data
        
        return files


class StreamingAgentSwarm(AgentSwarm):
    """
    Enhanced AgentSwarm with real-time SSE streaming support.
    
    This swarm emits events during execution for real-time progress visualization,
    similar to the Kimi K2.5 Agent Swarm paradigm.
    
    Events emitted:
    - SWARM_STARTED: When the swarm begins execution
    - AGENT_CREATED: When a sub-agent is created for a task
    - AGENT_WORKING: When an agent begins working on a task
    - AGENT_PROGRESS: Periodic progress updates during task execution
    - FILE_CHUNK: When a chunk of code is generated for a file
    - FILE_COMPLETE: When a file is fully generated
    - AGENT_COMPLETE: When an agent finishes its task
    - SWARM_COMPLETE: When all agents have finished
    """
    
    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        call_llm: Callable | None = None,
        max_workers: int = MAX_PARALLEL_AGENTS,
        session_id: str | None = None,
        event_callback: Callable | None = None,
    ):
        super().__init__(model, call_llm, max_workers)
        self.session_id = session_id
        self.event_callback = event_callback
        self._stream_manager = None
        
        # Try to import stream manager
        try:
            from .swarm_streaming_service import stream_manager, SwarmEvent, SwarmEventType
            self._stream_manager = stream_manager
            self._SwarmEvent = SwarmEvent
            self._SwarmEventType = SwarmEventType
            self._SwarmEventType = SwarmEventType
        except ImportError:
            logger.warning("[StreamingAgentSwarm] swarm_streaming_service not available, events will be callback-only")
            
        # Initialize tools
        self.search_service = MultiSourceSearch()
    
    def _emit_event(self, event_type: str, **kwargs):
        """Emit an event to the stream manager and/or callback."""
        event_data = {"type": event_type, **kwargs}
        
        # Emit to stream manager if available and session_id is set
        if self._stream_manager and self.session_id:
            try:
                self._stream_manager.emit_dict(self.session_id, event_data)
            except Exception as e:
                logger.debug(f"[StreamingAgentSwarm] Failed to emit to stream manager: {e}")
        
        # Emit to callback if provided
        if self.event_callback:
            try:
                self.event_callback(event_data)
            except Exception as e:
                logger.debug(f"[StreamingAgentSwarm] Event callback error: {e}")
    
    def run(
        self,
        prompt: str,
        framework: str,
        clone_context: str | None = None,
        previous_files: Dict[str, Any] | None = None,
        parallel: bool = True,
    ) -> Dict[str, Any]:
        """
        Execute the agent swarm with streaming events.
        """
        import time
        start_time = time.time()
        
        # Emit swarm started event
        self._emit_event(
            "swarm_started",
            metadata={"prompt": prompt[:200], "framework": framework}
        )
        
        # Step 1: Orchestrator decomposes the task
        logger.info(f"[StreamingAgentSwarm] Orchestrator decomposing task: {prompt[:100]}...")
        tasks = self.orchestrator.decompose_task(prompt, framework, clone_context)
        self.stats["total_tasks"] = len(tasks)
        
        # Emit agent_created events for each task
        for task in tasks:
            self._emit_event(
                "agent_created",
                agent_id=task.id,
                agent_role=task.role.value,
                task_description=task.description,
                metadata={"target_files": task.target_files}
            )
        
        logger.info(f"[StreamingAgentSwarm] Decomposed into {len(tasks)} tasks")
        
        # Build global context
        global_context = ""
        if clone_context:
            global_context += f"Website to clone:\n{clone_context[:8000]}\n\n"
        if previous_files:
            global_context += "Existing files:\n"
            for path, meta in list(previous_files.items())[:5]:
                if isinstance(meta, dict) and meta.get("code"):
                    global_context += f"File: {path}\n{meta['code'][:1000]}\n\n"
        
        # Step 2: Execute tasks with streaming
        if parallel and len(tasks) > 1:
            self.results = self._execute_parallel_streaming(tasks, global_context)
        else:
            self.results = self._execute_sequential_streaming(tasks, global_context)
        
        # Step 3: Synthesize results
        files = self._synthesize_results()
        
        # Determine main entry point
        entry_candidates = ("app/page.tsx", "src/app/page.tsx", "index.html")
        main_entry = None
        for candidate in entry_candidates:
            if candidate in files:
                main_entry = files[candidate]
                break
        
        if not main_entry and files:
            main_entry = next(iter(files.values()))
        
        main_code = main_entry.get("code", "") if main_entry else ""
        main_language = main_entry.get("language", "tsx") if main_entry else "tsx"
        
        self.stats["total_execution_time"] = time.time() - start_time
        
        # Emit swarm complete event
        self._emit_event(
            "swarm_complete",
            status="complete",
            metadata={
                "total_agents": len(tasks),
                "total_files": len(files),
                "execution_time_seconds": self.stats["total_execution_time"],
                "successful_tasks": self.stats["successful_tasks"],
                "failed_tasks": self.stats["failed_tasks"],
            }
        )
        
        logger.info(f"[StreamingAgentSwarm] Completed in {self.stats['total_execution_time']:.2f}s")
        logger.info(f"[StreamingAgentSwarm] Generated {len(files)} files")
        
        return {
            "files": files,
            "main_code": main_code,
            "main_language": main_language,
            "stats": self.stats,
        }
    
    def _execute_parallel_streaming(self, tasks: List[AgentTask], global_context: str) -> List[AgentResult]:
        """Execute tasks in parallel with streaming events."""
        results = []
        
        with ThreadPoolExecutor(max_workers=min(len(tasks), self.max_workers)) as executor:
            future_to_task = {}
            
            for task in tasks:
                agent = self.agents.get(task.role)
                if not agent:
                    logger.warning(f"No agent for role {task.role.value}, skipping task {task.id}")
                    continue
                
                # Emit working event when task starts
                self._emit_event(
                    "agent_working",
                    agent_id=task.id,
                    agent_role=task.role.value,
                    status="working"
                )
                
                future = executor.submit(
                    self._execute_agent_with_events,
                    agent, task, global_context
                )
                future_to_task[future] = task
            
            for future in as_completed(future_to_task, timeout=DEFAULT_TIMEOUT):
                task = future_to_task[future]
                try:
                    result = future.result(timeout=DEFAULT_TIMEOUT)
                    results.append(result)
                    
                    if result.success:
                        self.stats["successful_tasks"] += 1
                        # Emit completion event with files generated
                        self._emit_event(
                            "agent_complete",
                            agent_id=task.id,
                            agent_role=task.role.value,
                            status="complete",
                            metadata={"files": list(result.files.keys())}
                        )
                    else:
                        self.stats["failed_tasks"] += 1
                        self._emit_event(
                            "agent_error",
                            agent_id=task.id,
                            agent_role=task.role.value,
                            status="error",
                            error_message=result.error
                        )
                        
                except Exception as e:
                    self.stats["failed_tasks"] += 1
                    logger.exception(f"[StreamingAgentSwarm] Task {task.id} exception: {e}")
                    self._emit_event(
                        "agent_error",
                        agent_id=task.id,
                        agent_role=task.role.value,
                        status="error",
                        error_message=str(e)
                    )
                    results.append(AgentResult(
                        task_id=task.id,
                        role=task.role,
                        success=False,
                        files={},
                        error=str(e)
                    ))
        
        return results
    
    def _execute_sequential_streaming(self, tasks: List[AgentTask], global_context: str) -> List[AgentResult]:
        """Execute tasks sequentially with streaming events."""
        results = []
        
        for task in tasks:
            agent = self.agents.get(task.role)
            if not agent:
                logger.warning(f"No agent for role {task.role.value}, skipping task {task.id}")
                continue
            
            # Emit working event
            self._emit_event(
                "agent_working",
                agent_id=task.id,
                agent_role=task.role.value,
                status="working"
            )
            
            result = self._execute_agent_with_events(agent, task, global_context)
            results.append(result)
            
            if result.success:
                self.stats["successful_tasks"] += 1
                self._emit_event(
                    "agent_complete",
                    agent_id=task.id,
                    agent_role=task.role.value,
                    status="complete",
                    metadata={"files": list(result.files.keys())}
                )
            else:
                self.stats["failed_tasks"] += 1
                self._emit_event(
                    "agent_error",
                    agent_id=task.id,
                    agent_role=task.role.value,
                    status="error",
                    error_message=result.error
                )
        
        return results
    
    def _execute_agent_with_events(
        self,
        agent: BaseAgent,
        task: AgentTask,
        global_context: str
    ) -> AgentResult:
        """Execute an agent with tool support and emit events."""
        import time
        start_time = time.time()
        
        # Tool prompt injection
        tool_prompt = """
You have access to the following tools:

1. Web Search: Use [SEARCH: query] to search the web for information, libraries, or documentation.
2. Python Execution: Use [PYTHON: code] to execute Python code for calculations or testing snippets.

Example:
[SEARCH: latest next.js routing patterns]
[PYTHON: print(15 * 4)]

If you use a tool, the result will be provided to you. You can use multiple tools in sequence.
Do not use tools if you already have the answer.
"""
        
        # Combine system prompt with tool instructions
        system_prompt = agent._system_prompt + "\n" + tool_prompt
        
        messages = [agent._build_user_prompt(task, global_context)]
        max_turns = 5
        current_turn = 0
        
        try:
            final_response = ""
            
            while current_turn < max_turns:
                current_turn += 1
                
                # Construct conversation from messages (mocking history by appending)
                # Since call_llm takes a single string, we append history
                conversation_text = "\n\n".join(messages)
                
                # Emit agent working event
                self._emit_event(
                    "agent_working",
                    agent_id=task.id,
                    agent_role=agent.role.value,
                    step=f"Processing (Turn {current_turn}/{max_turns})"
                )
                
                response = agent.call_llm(
                    agent.model,
                    conversation_text,
                    system_prompt,
                    0.3,
                    8000
                )
                
                if not response:
                    if current_turn == 1:
                        return AgentResult(
                            task_id=task.id,
                            role=agent.role,
                            success=False,
                            files={},
                            error="LLM returned empty response",
                            execution_time=time.time() - start_time
                        )
                    break 
                
                # Check for tool calls
                tool_calls = self._parse_tool_calls(response)
                
                if not tool_calls:
                    final_response = response
                    break # No tools used, this is the final answer
                
                # Handle tool calls
                messages.append(f"assistant: {response}")
                
                tool_outputs = []
                for tool_name, tool_arg in tool_calls:
                    output = self._execute_tool(tool_name, tool_arg, task.id)
                    tool_outputs.append(f"Tool '{tool_name}' Output:\n{output}")
                
                tool_result_text = "\n\n".join(tool_outputs)
                messages.append(f"system: {tool_result_text}")
                
                # If we hit max turns, check if we have a partial response to use
                if current_turn == max_turns:
                   logger.warning(f"Agent {agent.role.value} reached max turns.")
                   final_response = response # Use the last response
            
            if not final_response:
                 final_response = messages[-1] if messages else ""

            # Parse response and emit file events
            files = self._parse_response_with_events(
                final_response, task.target_files, task.id, agent.role.value
            )
            
            return AgentResult(
                task_id=task.id,
                role=agent.role,
                success=True,
                files=files,
                execution_time=time.time() - start_time
            )
            
        except Exception as e:
            logger.exception(f"Agent {agent.role.value} failed on task {task.id}")
            return AgentResult(
                task_id=task.id,
                role=agent.role,
                success=False,
                files={},
                error=str(e),
                execution_time=time.time() - start_time
            )

    def _parse_tool_calls(self, text: str) -> List[tuple]:
        """Parse tool calls from text."""
        calls = []
        # Match [TOOL: arg]
        pattern = r'\[(SEARCH|PYTHON):\s*(.*?)\]'
        matches = re.findall(pattern, text, re.DOTALL)
        for tool, arg in matches:
            calls.append((tool.strip(), arg.strip()))
        return calls

    def _execute_tool(self, tool_name: str, arg: str, agent_id: str) -> str:
        """Execute a tool and return the output."""
        self._emit_event(
            "agent_working",
            agent_id=agent_id,
            status="using_tool",
            tool=tool_name,
            input=arg[:50] + "..."
        )
        
        try:
            if tool_name == "SEARCH":
                results = self.search_service.search(arg, max_results=3)
                if not results:
                    return "No results found."
                # Format results summary
                summary = []
                for i, r in enumerate(results):
                    summary.append(f"{i+1}. {r.get('title')}: {r.get('snippet')[:200]}")
                return "\n".join(summary)
            
            elif tool_name == "PYTHON":
                # Execute python code in safe(r) manner
                # Note: 'exec' is used here as requested for capabilities.
                # In production, this should be sandboxed.
                # We capture stdout.
                
                # Normalize code (remove quotes if wrapped)
                code = arg.strip()
                if code.startswith('"') and code.endswith('"'):
                    code = code[1:-1]
                if code.startswith("'") and code.endswith("'"):
                    code = code[1:-1]
                
                # Unescape common escapes
                code = code.replace(r'\n', '\n').replace(r'\"', '"').replace(r"\'", "'")
                
                f = io.StringIO()
                with contextlib.redirect_stdout(f):
                    exec(code, {"__builtins__": __builtins__}, {})
                return f.getvalue() or "Code executed successfully (no output)."
                
            return f"Unknown tool: {tool_name}"
            
        except Exception as e:
            return f"Error executing tool {tool_name}: {str(e)}"
    
    def _parse_response_with_events(
        self,
        response: str,
        expected_files: List[str],
        agent_id: str,
        agent_role: str
    ) -> Dict[str, Dict[str, str]]:
        """Parse LLM response and emit file events for each file found."""
        files = {}
        
        # Pattern to match code blocks with file annotations
        pattern = r'```(\w+)\s+file=["\']([^"\']+)["\']\s*\n(.*?)```'
        matches = re.findall(pattern, response, re.DOTALL)
        
        for lang, path, code in matches:
            # Emit file started event
            self._emit_event(
                "file_started",
                agent_id=agent_id,
                file_path=path,
                status="writing"
            )
            
            code_clean = code.strip()
            lines = code_clean.split('\n')
            total_lines = len(lines)
            
            # Emit file chunks (simulate streaming by chunking the code)
            chunk_size = max(5, total_lines // 20)  # Smaller chunks for smoother animation
            import time
            for i in range(0, total_lines, chunk_size):
                chunk_lines = lines[i:i + chunk_size]
                chunk_code = '\n'.join(chunk_lines) + ('\n' if i + chunk_size < total_lines else '')
                
                self._emit_event(
                    "file_chunk",
                    agent_id=agent_id,
                    file_path=path,
                    code_chunk=chunk_code,
                    line_number=i + 1,
                    total_lines=total_lines,
                    progress=(min(i + chunk_size, total_lines) / total_lines) * 100
                )
                time.sleep(0.02)  # Small delay for typewriter effect
            
            # Emit file complete event
            self._emit_event(
                "file_complete",
                agent_id=agent_id,
                file_path=path,
                total_lines=total_lines,
                status="complete"
            )
            
            files[path] = {
                "code": code_clean,
                "language": lang
            }
        
        # Fallback: try to match simpler patterns
        if not files:
            simple_pattern = r'```(\w+)\s*\n(.*?)```'
            simple_matches = re.findall(simple_pattern, response, re.DOTALL)
            
            for i, (lang, code) in enumerate(simple_matches):
                if i < len(expected_files):
                    path = expected_files[i]
                    code_clean = code.strip()
                    
                    # Emit file events
                    self._emit_event(
                        "file_started",
                        agent_id=agent_id,
                        file_path=path,
                        status="writing"
                    )
                    
                    lines = code_clean.split('\n')
                    self._emit_event(
                        "file_complete",
                        agent_id=agent_id,
                        file_path=path,
                        total_lines=len(lines),
                        status="complete"
                    )
                    
                    files[path] = {
                        "code": code_clean,
                        "language": lang
                    }
        
        return files


def get_agent_swarm(
    model: str = DEFAULT_MODEL,
    call_llm: Callable | None = None,
) -> AgentSwarm:
    """Factory function to create an AgentSwarm instance."""
    return AgentSwarm(model=model, call_llm=call_llm)


def get_streaming_agent_swarm(
    model: str = DEFAULT_MODEL,
    call_llm: Callable | None = None,
    session_id: str | None = None,
    event_callback: Callable | None = None,
) -> StreamingAgentSwarm:
    """Factory function to create a StreamingAgentSwarm instance."""
    return StreamingAgentSwarm(
        model=model,
        call_llm=call_llm,
        session_id=session_id,
        event_callback=event_callback,
    )

