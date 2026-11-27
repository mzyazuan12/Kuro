"""
Agent Task Manager

Intelligent task orchestration with state machine, goal decomposition, and progress tracking.
"""

import uuid
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class TaskState(Enum):
    """Task lifecycle states."""
    CREATED = "created"
    PLANNING = "planning"
    EXECUTING = "executing"
    WAITING = "waiting"  # Waiting for screen update or user input
    VERIFYING = "verifying"
    COMPLETED = "completed"
    FAILED = "failed"
    STOPPED = "stopped"


class ActionType(Enum):
    """Types of actions the agent can perform."""
    CLICK = "click"
    DOUBLE_CLICK = "double_click"
    RIGHT_CLICK = "right_click"
    TYPE = "type"
    SCROLL = "scroll"
    DRAG = "drag"
    MOVE = "move"
    NAVIGATE = "navigate"
    OPEN_URL = "open_url"
    OPEN_APP = "open_app"
    QUIT_APP = "quit_app"
    TERMINAL_COMMAND = "terminal_command"
    RUN_SHELL = "run_shell"
    VOLUME = "volume"
    BRIGHTNESS = "brightness"
    SCREENSHOT = "screenshot"
    SET_WALLPAPER = "set_wallpaper"
    SAY = "say"
    SPOTLIGHT = "spotlight"
    CLIPBOARD = "clipboard"
    PRESS_ENTER = "press_enter"
    PRESS_TAB = "press_tab"
    PRESS_ESCAPE = "press_escape"
    HOTKEY = "hotkey"
    KEYSTROKE = "keystroke"
    BROWSER_BACK = "browser_back"
    BROWSER_FORWARD = "browser_forward"
    REFRESH = "refresh"
    MUTE = "mute"
    UNMUTE = "unmute"
    SELECT_ALL = "select_all"
    COPY = "copy"
    PASTE = "paste"
    CUT = "cut"
    UNDO = "undo"
    REDO = "redo"
    WAIT = "wait"
    DONE = "done"


@dataclass
class Action:
    """A single action to perform."""
    action_type: ActionType
    x_percent: float = 50
    y_percent: float = 50
    to_x_percent: Optional[float] = None
    to_y_percent: Optional[float] = None
    text: Optional[str] = None
    command: Optional[str] = None
    key: Optional[str] = None
    modifiers: Optional[List[str]] = None
    scroll_direction: Optional[str] = None
    scroll_amount: int = 3
    url: Optional[str] = None
    target_description: str = ""
    reasoning: str = ""
    confidence: float = 0.5


@dataclass
class Step:
    """A step in the task plan."""
    id: str
    description: str
    action: Optional[Action] = None
    status: str = "pending"  # pending, executing, completed, failed
    result: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Task:
    """A task with goal, state, and steps."""
    id: str
    goal: str
    user_id: str
    state: TaskState = TaskState.CREATED
    steps: List[Step] = field(default_factory=list)
    current_step_index: int = 0
    action_count: int = 0
    max_actions: int = 50
    progress_percent: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "goal": self.goal,
            "state": self.state.value,
            "action_count": self.action_count,
            "max_actions": self.max_actions,
            "progress_percent": self.progress_percent,
            "current_step": self.current_step_index,
            "total_steps": len(self.steps),
            "created_at": self.created_at.isoformat() + "Z",
            "error": self.error
        }


class TaskManager:
    """Manages task lifecycle and execution."""
    
    # In-memory task storage
    _tasks: Dict[str, Task] = {}
    _user_tasks: Dict[str, str] = {}  # user_id -> active task_id
    
    def __init__(self):
        pass
    
    def create_task(self, goal: str, user_id: str) -> Task:
        """
        Create a new task for a user.
        
        Cancels any existing active task for the user.
        """
        # Cancel existing task
        if user_id in self._user_tasks:
            old_task_id = self._user_tasks[user_id]
            if old_task_id in self._tasks:
                old_task = self._tasks[old_task_id]
                if old_task.state not in (TaskState.COMPLETED, TaskState.FAILED, TaskState.STOPPED):
                    old_task.state = TaskState.STOPPED
                    old_task.updated_at = datetime.utcnow()
        
        # Create new task
        task = Task(
            id=str(uuid.uuid4()),
            goal=goal,
            user_id=user_id,
            state=TaskState.PLANNING
        )
        
        self._tasks[task.id] = task
        self._user_tasks[user_id] = task.id
        
        logger.info(f"Created task {task.id} for user {user_id}: {goal}")
        return task
    
    def get_task(self, task_id: str) -> Optional[Task]:
        """Get a task by ID."""
        return self._tasks.get(task_id)
    
    def get_active_task(self, user_id: str) -> Optional[Task]:
        """Get the active task for a user."""
        task_id = self._user_tasks.get(user_id)
        if task_id:
            task = self._tasks.get(task_id)
            if task and task.state not in (TaskState.COMPLETED, TaskState.FAILED, TaskState.STOPPED):
                return task
        return None
    
    def plan_from_analysis(self, task: Task, suggested_action: Optional[Dict]) -> Optional[Action]:
        """
        Create the next action from screen analysis.
        
        This is where intelligent planning happens - the vision service
        already suggested an action, we just need to validate and convert it.
        """
        if not suggested_action:
            return None
        
        action_str = suggested_action.get("action", "").lower()
        
        # Check for completion
        if action_str == "done":
            task.state = TaskState.COMPLETED
            task.progress_percent = 100
            task.updated_at = datetime.utcnow()
            return None
        
        # Normalize aliases before enum conversion.
        action_aliases = {
            "navigate_to": "navigate",
            "go_to": "navigate",
            "doubleclick": "double_click",
        }
        action_str = action_aliases.get(action_str, action_str)

        # Map action type
        try:
            action_type = ActionType(action_str)
        except ValueError:
            logger.warning(f"Unknown action type: {action_str}")
            return None
        
        # Build action
        action = Action(
            action_type=action_type,
            x_percent=float(suggested_action.get("x_percent", 50)),
            y_percent=float(suggested_action.get("y_percent", 50)),
            to_x_percent=(
                float(suggested_action.get("to_x_percent"))
                if suggested_action.get("to_x_percent") is not None
                else None
            ),
            to_y_percent=(
                float(suggested_action.get("to_y_percent"))
                if suggested_action.get("to_y_percent") is not None
                else None
            ),
            text=suggested_action.get("text"),
            command=suggested_action.get("command"),
            key=suggested_action.get("key"),
            modifiers=(
                [str(m) for m in suggested_action.get("modifiers", [])]
                if isinstance(suggested_action.get("modifiers"), list)
                else None
            ),
            scroll_direction=suggested_action.get("scroll_direction", "down"),
            target_description=suggested_action.get("target_element", ""),
            reasoning=suggested_action.get("reasoning", ""),
            confidence=float(suggested_action.get("confidence", 0.5))
        )
        
        # Check if we're about to repeat a completed step
        # Compare with completed steps to prevent repetition
        for step in task.steps:
            if step.status == "completed" and step.action:
                # Check if this is the same action (same type, similar coordinates, same text)
                if step.action.action_type == action.action_type:
                    # For click/type actions, check coordinates (within 10% total distance tolerance)
                    if action.action_type in (ActionType.CLICK, ActionType.TYPE):
                        coord_diff = abs(step.action.x_percent - action.x_percent) + abs(step.action.y_percent - action.y_percent)
                        text_match = (step.action.text or "") == (action.text or "")
                        if coord_diff < 10 and text_match:  # Within 10% total distance
                            logger.warning(f"Preventing repeat of completed step: {step.description}")
                            return None  # Don't repeat this action
                    # For scroll actions, check direction and amount
                    elif action.action_type == ActionType.SCROLL:
                        if (step.action.scroll_direction == action.scroll_direction and 
                            step.action.scroll_amount == action.scroll_amount):
                            logger.warning(f"Preventing repeat of completed step: {step.description}")
                            return None  # Don't repeat this action
                    # For other actions (navigate, etc.), check if target/description matches
                    else:
                        target_match = (step.action.target_description or "") == (action.target_description or "")
                        text_match = (step.action.text or "") == (action.text or "")
                        if target_match and text_match:
                            logger.warning(f"Preventing repeat of completed step: {step.description}")
                            return None  # Don't repeat this action
        
        # Create step for tracking
        step = Step(
            id=str(uuid.uuid4()),
            description=action.target_description or action.reasoning,
            action=action,
            status="executing"  # Mark as executing when created
        )
        task.steps.append(step)
        task.current_step_index = len(task.steps) - 1  # Update to point to new step
        task.updated_at = datetime.utcnow()
        
        return action
    
    def get_completed_steps_history(self, task: Task) -> List[str]:
        """
        Get a list of completed steps as action history strings.
        Used to provide context to the vision service about what has been done.
        """
        history = []
        for step in task.steps:
            if step.status == "completed" and step.action:
                action = step.action
                action_desc = f"{action.action_type.value}"
                if action.target_description:
                    action_desc += f" on '{action.target_description}'"
                elif action.reasoning:
                    action_desc += f" ({action.reasoning[:50]})"
                if action.text:
                    action_desc += f" with text: '{action.text[:30]}'"
                if action.x_percent and action.y_percent:
                    action_desc += f" at ({action.x_percent:.1f}%, {action.y_percent:.1f}%)"
                history.append(action_desc)
        return history
    
    def record_action_result(self, task: Task, success: bool, result: Optional[str] = None):
        """Record the result of an action execution."""
        task.action_count += 1
        task.updated_at = datetime.utcnow()
        
        # Update current step if exists
        if task.steps and task.current_step_index < len(task.steps):
            current_step = task.steps[task.current_step_index]
            current_step.status = "completed" if success else "failed"
            current_step.result = result
            
            # Log completion
            if success:
                logger.info(f"Step {task.current_step_index} completed: {current_step.description}")
            else:
                logger.warning(f"Step {task.current_step_index} failed: {current_step.description} - {result}")
        
        # Update progress estimate
        task.progress_percent = min(95, (task.action_count / task.max_actions) * 100)
        
        # Check if we've hit max actions
        if task.action_count >= task.max_actions:
            task.state = TaskState.FAILED
            task.error = "Maximum actions reached without completing goal"
            logger.warning(f"Task {task.id} hit max actions limit")
    
    def stop_task(self, task_id: str) -> bool:
        """Stop a task."""
        task = self._tasks.get(task_id)
        if not task:
            return False
        
        if task.state not in (TaskState.COMPLETED, TaskState.FAILED, TaskState.STOPPED):
            task.state = TaskState.STOPPED
            task.updated_at = datetime.utcnow()
            logger.info(f"Stopped task {task_id}")
            return True
        return False
    
    def stop_user_tasks(self, user_id: str) -> int:
        """Stop all tasks for a user. Returns count of stopped tasks."""
        count = 0
        for task in self._tasks.values():
            if task.user_id == user_id and task.state not in (TaskState.COMPLETED, TaskState.FAILED, TaskState.STOPPED):
                task.state = TaskState.STOPPED
                task.updated_at = datetime.utcnow()
                count += 1
        return count
    
    def reset_all_user_tasks(self, user_id: str) -> int:
        """
        COMPLETELY CLEAR all tasks for a user from memory.
        
        Use this when closing the voice assistant window to ensure
        no state persists between sessions. Each agent step should only
        remember a tiny bit of what it did before (for self-correction),
        but nothing should persist between different window opens.
        """
        # Find all task IDs for this user
        to_remove = [
            task_id for task_id, task in self._tasks.items()
            if task.user_id == user_id
        ]
        
        # Remove all tasks from memory
        for task_id in to_remove:
            del self._tasks[task_id]
        
        # Clear the user's active task reference
        if user_id in self._user_tasks:
            del self._user_tasks[user_id]
        
        if to_remove:
            logger.info(f"Reset (deleted) {len(to_remove)} tasks for user {user_id}")
        
        return len(to_remove)
    
    def cleanup_old_tasks(self, max_age_hours: int = 24):
        """Remove old tasks to prevent memory bloat."""
        cutoff = datetime.utcnow() - timedelta(hours=max_age_hours)
        to_remove = [
            task_id for task_id, task in self._tasks.items()
            if task.updated_at < cutoff
        ]
        for task_id in to_remove:
            del self._tasks[task_id]
        
        if to_remove:
            logger.info(f"Cleaned up {len(to_remove)} old tasks")


# Singleton instance
_task_manager: Optional[TaskManager] = None


def get_task_manager() -> TaskManager:
    """Get or create the task manager singleton."""
    global _task_manager
    if _task_manager is None:
        _task_manager = TaskManager()
    return _task_manager
