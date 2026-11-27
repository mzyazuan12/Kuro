"""
Code Project Service - Extracts a single HTML artifact from LLM output.
"""

import logging
import re
from typing import Dict

logger = logging.getLogger(__name__)


class CodeProjectService:
    def parse_llm_response(self, llm_response: str) -> Dict[str, Dict[str, str]]:
        text = llm_response or ""
        annotated_blocks = self._extract_annotated_code_blocks(text)
        if annotated_blocks:
            files: Dict[str, Dict[str, str]] = {}
            for language, filepath, code in annotated_blocks:
                if not filepath:
                    continue
                lang = (language or "").strip() or self._infer_language_from_path(filepath)
                files[filepath] = {"code": (code or "").strip(), "language": lang}
            if files:
                return files

        index_html = self._extract_index_html(text)
        return {"index.html": {"code": index_html, "language": "html"}}

    def _extract_index_html(self, text: str) -> str:
        annotated_blocks = self._extract_annotated_code_blocks(text)
        html_blocks = []
        for language, filepath, code in annotated_blocks:
            if (filepath or "").lower().endswith((".html", ".htm")):
                html_blocks.append((filepath, code))
        if html_blocks:
            preferred = next((c for (p, c) in html_blocks if (p or "").lower() == "index.html"), None)
            return self._ensure_full_html(preferred or html_blocks[0][1])

        blocks = self._extract_code_blocks(text)
        for language, code in blocks:
            if (language or "").strip().lower() in ("html", "htm"):
                return self._ensure_full_html(code)

        extracted = self._extract_html_document(text)
        if extracted:
            return self._ensure_full_html(extracted)

        return self._ensure_full_html(text.strip())

    def _extract_annotated_code_blocks(self, text: str) -> list[tuple[str, str, str]]:
        pattern = r'```([^\n`]+)\s+file="([^"]+)"\s*\n([\s\S]*?)```'
        return [
            (m.group(1).strip(), m.group(2).strip(), (m.group(3) or "").strip())
            for m in re.finditer(pattern, text, re.DOTALL)
        ]

    def _infer_language_from_path(self, path: str) -> str:
        p = (path or "").lower()
        if p.endswith((".ts", ".tsx")):
            return "tsx" if p.endswith(".tsx") else "typescript"
        if p.endswith((".js", ".jsx")):
            return "jsx" if p.endswith(".jsx") else "javascript"
        if p.endswith((".css", ".scss", ".sass")):
            return "css"
        if p.endswith((".json",)):
            return "json"
        if p.endswith((".md", ".markdown")):
            return "markdown"
        if p.endswith((".html", ".htm")):
            return "html"
        if p.endswith((".yml", ".yaml")):
            return "yaml"
        return "text"

    def _extract_code_blocks(self, text: str) -> list[tuple[str, str]]:
        pattern = r"```([^\n`]*)\n([\s\S]*?)```"
        return [
            (m.group(1).strip(), (m.group(2) or "").strip())
            for m in re.finditer(pattern, text, re.DOTALL)
        ]

    def _extract_html_document(self, text: str) -> str | None:
        candidates = []
        doctype_idx = text.lower().find("<!doctype")
        if doctype_idx != -1:
            candidates.append(text[doctype_idx:])
        html_idx = text.lower().find("<html")
        if html_idx != -1:
            candidates.append(text[html_idx:])
        for cand in candidates:
            end = cand.lower().rfind("</html>")
            if end != -1:
                return cand[: end + len("</html>")].strip()
        return candidates[0].strip() if candidates else None

    def _ensure_full_html(self, maybe_html: str) -> str:
        s = (maybe_html or "").strip()
        if not s:
            return "<!doctype html><html><head><meta charset=\"utf-8\"></head><body></body></html>"
        if "<html" in s.lower() or "<!doctype" in s.lower():
            return s
        return (
            "<!doctype html>\n"
            "<html>\n"
            "<head>\n"
            "  <meta charset=\"utf-8\" />\n"
            "  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />\n"
            "</head>\n"
            "<body>\n"
            f"{s}\n"
            "</body>\n"
            "</html>"
        )
