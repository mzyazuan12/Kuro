import os
import requests
import json
from flask import Blueprint, request, jsonify
import logging

debug_bp = Blueprint("debug", __name__)
logger = logging.getLogger(__name__)

DEFAULT_CHAT_MODEL = os.getenv("OPENROUTER_CHAT_MODEL") or "xiaomi/mimo-v2-flash"
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

@debug_bp.route("/debug_code", methods=["POST"])
def debug_code():
    try:
        data = request.json
        code = data.get("code")
        language = data.get("language")
        error = data.get("error")
        context = data.get("context", "")

        if not code or not error:
            return jsonify({"success": False, "error": "Missing code or error"}), 400

        system_prompt = (
            f"You are an expert {language} developer and debugger. "
            "Your task is to analyze the provided code and the runtime error it produced, "
            "and provide a fixed version of the code.\n\n"
            "If the error is due to a missing dependency (e.g., 'Module not found'), "
            "identify the npm package name needed.\n\n"
            "Return ONLY a JSON object with this structure:\n"
            "{\n"
            '  "fixed_code": "The complete fixed code string",\n'
            '  "dependencies": ["list", "of", "package", "names"],\n'
            '  "explanation": "Brief explanation of the fix"\n'
            "}"
        )

        user_message = f"Code:\n```{language}\n{code}\n```\n\nError:\n{error}\n\nContext:\n{context}"

        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://mcp-agent.com",
            "X-Title": "CodeSandbox Debugger",
        }

        payload = {
            "model": DEFAULT_CHAT_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            "response_format": {"type": "json_object"},
        }

        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=60,
        )

        if response.status_code != 200:
            logger.error(f"OpenRouter API error: {response.text}")
            return jsonify({"success": False, "error": "Failed to get debug response"}), 500

        result_json = response.json()
        content = result_json["choices"][0]["message"]["content"]
        
        try:
            debug_result = json.loads(content)
        except json.JSONDecodeError:
            # Fallback if model didn't return valid JSON
            # Try to extract JSON from code blocks if present
            import re
            json_match = re.search(r"```json\s*(.*?)\s*```", content, re.DOTALL)
            if json_match:
                debug_result = json.loads(json_match.group(1))
            else:
                 return jsonify({"success": False, "error": "Invalid format from debugger"}), 500

        return jsonify({
            "success": True, 
            "data": debug_result
        })

    except Exception as e:
        logger.error(f"Debug endpoint error: {e}")
        return jsonify({"success": False, "error": str(e)}), 500
