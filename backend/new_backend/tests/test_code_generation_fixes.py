"""
Test suite for code generation fixes in HTML-only Code mode.
"""

from backend.new_backend.services.code_project_service import CodeProjectService


def test_parse_annotated_index_html():
    service = CodeProjectService()
    llm_response = """
Here you go:

```html file="index.html"
<!doctype html>
<html><head><meta charset="utf-8"></head><body><h1>Hello</h1></body></html>
```

```javascript file="app.js"
console.log("ignore");
```
"""
    files = service.parse_llm_response(llm_response)
    assert set(files.keys()) == {"index.html"}
    assert "<h1>Hello</h1>" in files["index.html"]["code"]
    assert files["index.html"]["language"] == "html"


def test_parse_plain_html_code_block():
    service = CodeProjectService()
    llm_response = """
```html
<div>Hi</div>
```
"""
    files = service.parse_llm_response(llm_response)
    html = files["index.html"]["code"]
    assert "<!doctype html" in html.lower()
    assert "<div>Hi</div>" in html


def test_parse_embedded_html_document():
    service = CodeProjectService()
    llm_response = """
Some intro text
<!doctype html>
<html><head><meta charset="utf-8"></head><body><p>Doc</p></body></html>
Some trailing text
"""
    files = service.parse_llm_response(llm_response)
    html = files["index.html"]["code"]
    assert html.strip().lower().startswith("<!doctype")
    assert "<p>Doc</p>" in html


def test_wraps_fragment_into_full_document():
    service = CodeProjectService()
    llm_response = "Hello"
    files = service.parse_llm_response(llm_response)
    html = files["index.html"]["code"]
    assert "<!doctype html" in html.lower()
    assert "<body>" in html.lower()
    assert "Hello" in html
