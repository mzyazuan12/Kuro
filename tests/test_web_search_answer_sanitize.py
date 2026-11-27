#!/usr/bin/env python3
"""
Unit tests for web_search_mode answer sanitization.

Ensures the backend never returns raw HTML citation widgets (e.g. <a href="#src-1">1</a>)
which the frontend would otherwise render as literal text.
"""

import sys

# Match existing test style in this repo: import generate.py helpers directly.
sys.path.append("/Users/mac/project6/backend")
sys.path.append("/Users/mac/project6/backend/new_backend/routes")

from backend.new_backend.routes.generate import _sanitize_web_search_answer


def test_sanitize_converts_internal_citation_anchors_to_brackets():
    raw = (
        'Partial fractions are useful '
        '<a href="#src-5" class="inline-flex items-center">5</a>'
        ' and also '
        '<a href="#src-10" class="x y z">10</a>.'
    )
    cleaned = _sanitize_web_search_answer(raw)
    assert "<a" not in cleaned
    assert 'class="' not in cleaned
    assert "[5]" in cleaned
    assert "[10]" in cleaned


def test_sanitize_strips_generic_html_tags():
    raw = "<div>Hello <b>world</b>!</div>"
    cleaned = _sanitize_web_search_answer(raw)
    assert cleaned == "Hello world!"


def test_sanitize_turns_external_links_into_markdown_links():
    raw = 'See <a href="https://example.com/path?q=1" class="c">Example</a> for details.'
    cleaned = _sanitize_web_search_answer(raw)
    assert "<a" not in cleaned
    assert "[Example](" in cleaned
    assert "https://example.com/path?q=1" in cleaned





















