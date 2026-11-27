from __future__ import annotations

from flask import Blueprint, request
from ..utils import create_success_response, create_error_response, get_user_id
from backend.supabase_service import supabase_service


practice_exam_bp = Blueprint("practice_exam", __name__)


@practice_exam_bp.post("/practice-exam/submit")
def submit_exam():
    data = request.get_json(silent=True) or {}
    session_id = data.get("session_id")
    exam = data.get("exam") or {}
    answers = data.get("answers") or []
    if not session_id or not answers:
        return create_error_response("session_id and answers are required", 400)

    # Compute score
    questions = exam.get("questions") or []
    correct = 0
    for idx, q in enumerate(questions):
        try:
            if answers[idx] == q.get("correct_answer"):
                correct += 1
        except Exception:
            continue
    total = max(len(questions), 1)
    score = round(100 * correct / total)

    # Persist as a chat message with metadata
    sess = supabase_service.get_chat_session(session_id)
    if sess:
        supabase_service.add_chat_message(
            session_id=session_id,
            user_id=sess.get("user_id"),
            role="assistant",
            content=f"Practice exam graded: {score}%",
            metadata={
                "type": "practice_exam_score",
                "score_percentage": score,
                "correct": correct,
                "total": total,
            }
        )

    return create_success_response({
        "score_percentage": score,
        "correct": correct,
        "total": total,
    }, "Exam scored")

