#!/usr/bin/env python3
"""
Regression tests for robust course-mode JSON parsing/normalization.
"""

import sys

sys.path.insert(0, "/Users/mac/project6")
sys.path.insert(0, "/Users/mac/project6/backend")
sys.path.insert(0, "/Users/mac/project6/backend/new_backend/routes")

from backend.new_backend.routes.generate import (  # noqa: E402
    _build_fallback_course_structure,
    _normalize_course_payload,
    _parse_llm_json_object_robust,
)


def test_course_parser_handles_escaped_keys_and_inner_quotes():
    raw = r'''
```json
{
  \"course_title": "Linear Algebra Essentials",
  \"course_description\": "A compact course on vectors and matrices.",
  \"estimated_hours\": 8,
  \"modules\": [
    {
      \"module_number\": 1,
      \"module_title\": "Vectors",
      \"module_description\": "Understand vector operations",
      \"notes\": {
        \"content\": "Use parentheses like (ReLU: $f(x)$) instead of literal "ReLU": in prose."
      },
      \"quiz\": {
        \"title\": "Vectors Quiz",
        \"questions\": [
          {
            \"question\": "What is a vector?",
            \"options\": {"A": "Magnitude + direction", "B": "Only magnitude", "C": "Only direction", "D": "A scalar"},
            \"correct_answer\": "A",
            \"explanation\": "A vector has both magnitude and direction."
          }
        ]
      }
    }
  ],
  \"final_exam\": {
    \"title\": \"Final Exam\",
    \"questions\": [],
    \"passing_score_percentage\": 70
  },
  \"certificate_template\": {
    \"title\": \"Certificate of Completion",
    \"text\": \"This certifies that [STUDENT_NAME] completed [COURSE_TITLE]\",
    \"date_format\": \"Month Day, Year\"
  }
}
```
'''
    parsed, cleaned, strategy = _parse_llm_json_object_robust(raw)
    assert isinstance(parsed, dict), f"expected dict parse, got strategy={strategy}, cleaned head={cleaned[:120]}"

    course = _normalize_course_payload(parsed, "Linear Algebra")
    assert course["course_title"] == "Linear Algebra Essentials"
    assert isinstance(course["modules"], list) and len(course["modules"]) >= 1
    assert len(course["modules"][0]["quiz"]["questions"]) >= 1
    assert course["final_exam"]["passing_score_percentage"] >= 40


def test_course_payload_normalization_recovers_sparse_shapes():
    sparse_payload = {
        "title": "Graph Theory Crash Course",
        "sections": [
            {"title": "Graphs and Vertices", "description": "Foundational definitions"},
            {"title": "Paths and Cycles"},
        ],
        "exam": {
            "exam_title": "Graph Theory Assessment",
            "questions": [
                {
                    "prompt": "What is a graph?",
                    "choices": [
                        "A set of vertices and edges",
                        "A matrix inverse",
                        "A scalar field",
                        "A derivative rule",
                    ],
                    "answer": "A",
                }
            ],
        },
    }

    course = _normalize_course_payload(sparse_payload, "graph theory")
    assert course["course_title"] == "Graph Theory Crash Course"
    assert len(course["modules"]) >= 2
    assert all(m.get("notes", {}).get("content") for m in course["modules"])
    assert len(course["final_exam"]["questions"]) >= 6
    assert course["certificate_template"]["title"] == "Certificate of Completion"


def test_fallback_course_structure_always_has_required_fields():
    raw_hint = '{"course_title":"Thermodynamics Basics","course_description":"Energy systems"}'
    course = _build_fallback_course_structure("thermodynamics", raw_hint)

    assert course["course_title"] == "Thermodynamics Basics"
    assert course["course_description"] == "Energy systems"
    assert isinstance(course["modules"], list) and len(course["modules"]) >= 1
    assert "final_exam" in course and "questions" in course["final_exam"]
    assert "certificate_template" in course and course["certificate_template"]["text"]
