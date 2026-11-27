"""
Code Swarm Service - Entry point for code generation with agent swarm.

This module provides the `run_swarm` function called by generate.py
to generate code using the agent swarm approach.
"""

import logging
from typing import Callable, Dict, Any, Optional

from .agent_swarm_service import AgentSwarm, DEFAULT_MODEL

logger = logging.getLogger(__name__)


def run_swarm(
    prompt: str,
    framework: str,
    clone_context: Optional[str] = None,
    previous_files: Optional[Dict[str, Any]] = None,
    call_llm: Optional[Callable[[str, str, str | None, float, int | None], str | None]] = None,
    model: str = DEFAULT_MODEL,
    parallel: bool = True,
    agent_swarm_mode: bool = False,
) -> Dict[str, Any]:
    """
    Run the agent swarm to generate code.
    
    This is the main entry point called by generate.py for code generation
    with multiple agents.
    
    Args:
        prompt: User's request for what to build
        framework: Target framework ('nextjs', 'html', etc.)
        clone_context: Optional context from website cloning
        previous_files: Optional dict of existing project files
        call_llm: LLM call function (model, user_text, system_text, temperature, max_tokens) -> str
        model: Model to use for all agents
        parallel: Whether to run agents in parallel (default True)
        agent_swarm_mode: Enable enhanced swarm with more agents (beta feature)
    
    Returns:
        {
            'files': {'path': {'code': '...', 'language': '...'}},
            'main_code': '...',
            'main_language': '...',
            'stats': {...}
        }
    
    Raises:
        ValueError: If call_llm is not provided
    """
    if not call_llm:
        raise ValueError("call_llm function is required for swarm execution")
    
    logger.info(f"[run_swarm] Starting swarm for framework={framework}, parallel={parallel}")
    
    # Normalize framework name
    framework = (framework or "").strip().lower()
    if framework in ("next", "nextjs", "next.js"):
        framework = "nextjs"
    elif not framework:
        framework = "html"
    
    # Create the swarm with enhanced settings if agent_swarm_mode is enabled
    max_workers = 10 if agent_swarm_mode else 4
    swarm = AgentSwarm(
        model=model,
        call_llm=call_llm,
        max_workers=max_workers,
    )
    
    # Execute the swarm
    result = swarm.run(
        prompt=prompt,
        framework=framework,
        clone_context=clone_context,
        previous_files=previous_files,
        parallel=parallel,
    )
    
    # Ensure we have minimum required files for Next.js
    if framework == "nextjs":
        result["files"] = _ensure_nextjs_structure(result.get("files", {}))
    
    logger.info(f"[run_swarm] Completed with {len(result.get('files', {}))} files")
    
    return result


def _ensure_nextjs_structure(files: Dict[str, Dict[str, str]]) -> Dict[str, Dict[str, str]]:
    """
    Ensure the file structure has minimum required Next.js files.
    Adds defaults if missing.
    """
    # Default package.json if missing
    if "package.json" not in files:
        files["package.json"] = {
            "code": """{
  "name": "my-app",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start"
  },
  "dependencies": {
    "next": "14.0.0",
    "react": "18.2.0",
    "react-dom": "18.2.0"
  }
}""",
            "language": "json"
        }
    
    # Default next.config.js if missing
    if "next.config.js" not in files:
        files["next.config.js"] = {
            "code": """/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
};

module.exports = nextConfig;
""",
            "language": "javascript"
        }
    
    # Default layout.tsx if missing
    if "app/layout.tsx" not in files:
        files["app/layout.tsx"] = {
            "code": """import './globals.css';
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'My App',
  description: 'Generated with Agent Swarm',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
""",
            "language": "tsx"
        }
    
    # Default globals.css if missing
    if "app/globals.css" not in files:
        files["app/globals.css"] = {
            "code": """* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

:root {
  --foreground: #171717;
  --background: #ffffff;
}

@media (prefers-color-scheme: dark) {
  :root {
    --foreground: #ededed;
    --background: #0a0a0a;
  }
}

body {
  color: var(--foreground);
  background: var(--background);
  font-family: system-ui, -apple-system, sans-serif;
  min-height: 100vh;
}
""",
            "language": "css"
        }
    
    # Default page.tsx if missing
    if "app/page.tsx" not in files:
        files["app/page.tsx"] = {
            "code": """'use client';

export default function Home() {
  return (
    <main style={{ padding: '2rem' }}>
      <h1>Welcome</h1>
      <p>Your app is ready to be customized.</p>
    </main>
  );
}
""",
            "language": "tsx"
        }
    
    return files


def run_single_agent(
    prompt: str,
    framework: str,
    clone_context: Optional[str] = None,
    previous_files: Optional[Dict[str, Any]] = None,
    call_llm: Optional[Callable] = None,
    model: str = DEFAULT_MODEL,
) -> Dict[str, Any]:
    """
    Fallback: Run code generation with a single agent (non-swarm).
    
    This provides backwards compatibility and a fallback when the
    swarm approach is disabled or fails.
    """
    if not call_llm:
        raise ValueError("call_llm function is required")
    
    logger.info(f"[run_single_agent] Generating with single agent, framework={framework}")
    
    # Build comprehensive system prompt
    if framework in ("next", "nextjs"):
        system_prompt = _build_nextjs_system_prompt(previous_files)
    else:
        system_prompt = _build_html_system_prompt(previous_files)
    
    # Add clone context
    if clone_context:
        system_prompt += f"\n\nWEBSITE TO CLONE:\n{clone_context[:15000]}"
    
    # Call LLM
    response = call_llm(model, prompt, system_prompt, 0.3, 8000)
    
    if not response:
        raise RuntimeError("LLM returned empty response")
    
    # Parse response into files
    files = _parse_code_response(response, framework)
    
    # Ensure structure
    if framework in ("next", "nextjs"):
        files = _ensure_nextjs_structure(files)
    
    # Determine main entry
    entry_candidates = ("app/page.tsx", "src/app/page.tsx", "index.html")
    main_entry = None
    for candidate in entry_candidates:
        if candidate in files:
            main_entry = files[candidate]
            break
    
    if not main_entry and files:
        main_entry = next(iter(files.values()))
    
    return {
        "files": files,
        "main_code": main_entry.get("code", "") if main_entry else "",
        "main_language": main_entry.get("language", "tsx") if main_entry else "tsx",
        "stats": {"mode": "single_agent"},
    }


def _build_nextjs_system_prompt(previous_files: Optional[Dict] = None) -> str:
    """Build system prompt for Next.js generation."""
    existing = ""
    if previous_files:
        file_blocks = []
        for path, meta in list(previous_files.items())[:5]:
            if isinstance(meta, dict) and meta.get("code"):
                lang = meta.get("language", "tsx")
                file_blocks.append(f'```{lang} file="{path}"\n{meta["code"][:2000]}\n```')
        if file_blocks:
            existing = "\n\nEXISTING FILES:\n" + "\n\n".join(file_blocks)
    
    return f"""You are an expert Next.js (App Router) developer.

Generate a Next.js project using multiple files.

RULES:
1. Output ONLY markdown code blocks with file annotations: ```tsx file="app/page.tsx"```
2. Provide at minimum: app/page.tsx, app/layout.tsx, app/globals.css, package.json
3. Use 'use client' directive for client components
4. Use plain CSS in globals.css
5. Create clean, readable, well-commented code{existing}"""


def _build_html_system_prompt(previous_files: Optional[Dict] = None) -> str:
    """Build system prompt for HTML generation."""
    existing = ""
    if previous_files and "index.html" in previous_files:
        meta = previous_files["index.html"]
        if isinstance(meta, dict) and meta.get("code"):
            existing = f'\n\nEXISTING HTML:\n```html\n{meta["code"][:5000]}\n```'
    
    return f"""You are an expert web developer.

Generate a SINGLE self-contained HTML file.

RULES:
1. Output ONLY one markdown code block: ```html ... ```
2. Include doctype, html, head (meta charset + viewport), and body
3. All CSS inline in <style>, all JS inline in <script>
4. Use CDN for libraries if needed
5. Make the UI polished and modern{existing}"""


def _parse_code_response(response: str, framework: str) -> Dict[str, Dict[str, str]]:
    """Parse LLM response into file dictionary."""
    import re
    
    files = {}
    
    # Pattern for annotated code blocks
    pattern = r'```(\w+)\s+file=["\']([^"\']+)["\']\s*\n(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    
    for lang, path, code in matches:
        files[path] = {
            "code": code.strip(),
            "language": lang
        }
    
    # Fallback for simple code blocks
    if not files:
        simple_pattern = r'```(\w+)\s*\n(.*?)```'
        simple_matches = re.findall(simple_pattern, response, re.DOTALL)
        
        if simple_matches:
            lang, code = simple_matches[0]
            if framework in ("next", "nextjs"):
                files["app/page.tsx"] = {"code": code.strip(), "language": lang}
            else:
                files["index.html"] = {"code": code.strip(), "language": lang}
    
    return files
