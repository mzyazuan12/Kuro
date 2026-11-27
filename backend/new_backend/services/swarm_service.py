
import os
import json
import logging
import requests
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Constants
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
# Using a powerful model for the orchestrator and specialized agents
DEFAULT_MODEL = os.getenv("OPENROUTER_CHAT_MODEL", "xiaomi/mimo-v2-flash")

@dataclass
class AgentMessage:
    role: str
    content: str
    name: Optional[str] = None

class BaseAgent:
    def __init__(self, name: str, role_description: str, model: str = DEFAULT_MODEL):
        self.name = name
        self.role_description = role_description
        self.model = model
        self.api_key = os.getenv("OPENROUTER_API_KEY", "").strip()

    def generate_response(self, messages: List[Dict[str, Any]], temperature: float = 0.7) -> str:
        if not self.api_key:
            logger.error(f"Missing OPENROUTER_API_KEY for agent {self.name}")
            return "Error: API key missing."

        system_prompt = f"You are {self.name}. {self.role_description}"
        
        # Prepend system prompt
        full_messages = [{"role": "system", "content": system_prompt}] + messages

        payload = {
            "model": self.model,
            "messages": full_messages,
            "temperature": temperature,
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://kodisc.com", 
            "X-Title": "Kodisc Swarm"
        }

        try:
            response = requests.post(OPENROUTER_API_URL, headers=headers, json=payload, timeout=60)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            logger.exception(f"Agent {self.name} failed to generate response")
            return f"Error generation response from {self.name}: {str(e)}"

class SwarmOrchestrator:
    def __init__(self):
        self.agents = {
            "architect": BaseAgent(
                "Architect", 
                "You are the System Architect. Your job is to analyze the user request and break it down into high-level components (Frontend, Backend, Database). You act as the team lead."
            ),
            "frontend": BaseAgent(
                "FrontendDev", 
                "You are an expert Frontend Developer specialized in React, TypeScript, TailwindCSS, and Vite. You write clean, modern, and accessible code. You focus on the UI/UX."
            ),
            "backend": BaseAgent(
                "BackendDev", 
                "You are an expert Backend Developer specialized in Python, Flask, and Supabase. You write secure, efficient APIs and manage database interactions."
            )
        }
    
    def run_swarm(self, user_prompt: str, context: Optional[str] = None) -> str:
        """
        Orchestrates the swarm to generate a comprehensive solution.
        """
        logger.info(f"Starting Swarm for request: {user_prompt[:50]}...")
        
        # Step 1: Architect Plan
        architect_messages = [{"role": "user", "content": f"User Request: {user_prompt}\nContext: {context or ''}\n\nCreate a high-level architectural plan and delegate tasks to Frontend and Backend developers."}]
        plan = self.agents["architect"].generate_response(architect_messages)
        logger.info("Architect plan generated.")

        # Step 2: Parallel Execution (Sequential for now for simplicity)
        
        # Frontend Task
        frontend_input = f"User Request: {user_prompt}\nArchitect Plan: {plan}\n\nGenerate the standard directory structure and key file contents for the Frontend application."
        frontend_code = self.agents["frontend"].generate_response([{"role": "user", "content": frontend_input}])
        logger.info("Frontend code generated.")

        # Backend Task
        backend_input = f"User Request: {user_prompt}\nArchitect Plan: {plan}\n\nGenerate the backend API structure and key file contents."
        backend_code = self.agents["backend"].generate_response([{"role": "user", "content": backend_input}])
        logger.info("Backend code generated.")
        
        # Step 3: Synthesis (Optional, or just return combined output)
        final_output = f"""
# Swarm Generation Result

## Architect's Plan
{plan}

---

## Frontend Implementation
{frontend_code}

---

## Backend Implementation
{backend_code}
        """
        
        return final_output

# Singleton
_swarm_service = None

def get_swarm_service():
    global _swarm_service
    if _swarm_service is None:
        _swarm_service = SwarmOrchestrator()
    return _swarm_service
