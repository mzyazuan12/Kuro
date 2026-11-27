
import re

def extract_code(llm_response):
    # 1. Try markdown fences
    # Updated regex to be more lenient with language identifier
    code_block_pattern = r"```(\w+)?\n([\s\S]*?)```"
    matches = re.findall(code_block_pattern, llm_response)
    
    if matches:
        # Return first match content
        lang, code = matches[0]
        return code.strip()

    # 2. Fallback: Look for HTML doctype or html tag
    # This grabs everything from the first <html/DOCTYPE tag to the end of the string
    # or ideally to </html>
    html_match = re.search(r"<!DOCTYPE html>|<html", llm_response, re.IGNORECASE)
    if html_match:
        start_idx = html_match.start()
        # Look for closing tag
        end_match = re.search(r"</html>", llm_response, re.IGNORECASE)
        if end_match:
            return llm_response[start_idx : end_match.end()]
        return llm_response[start_idx:]

    # 3. Fallback: Look for standard imports (React/JS/Python)
    # This is a bit risky but useful if fences are missing
    import_match = re.search(r"^(import\s+.*?from|export\s+default|def\s+main)", llm_response, re.MULTILINE)
    if import_match:
        return llm_response[import_match.start():]

    return llm_response.strip()

# Test Cases
cases = [
    # Case 1: Perfect fencing
    ("""Here is the code:
```html
<!DOCTYPE html>
<html><body>Hello</body></html>
```
Hope you like it!""", "<!DOCTYPE html>\n<html><body>Hello</body></html>"),

    # Case 2: No fencing, preamble + HTML
    ("""Sure, here is your website:

<!DOCTYPE html>
<html>
<body>
  <h1>Header</h1>
</body>
</html>

Let me know if you need changes.""", "<!DOCTYPE html>\n<html>\n<body>\n  <h1>Header</h1>\n</body>\n</html>"),

    # Case 3: React component without fences
    ("""Here is the component:

import React from 'react';

export default function App() {
  return <div>Hello</div>;
}""", "import React from 'react';\n\nexport default function App() {\n  return <div>Hello</div>;\n}"),

    # Case 4: Random text (should return full text as last resort, or maybe we want to filter?) 
    # Current logic returns full text
    ("Just some random text without code.", "Just some random text without code.")
]

for i, (input_text, expected) in enumerate(cases):
    result = extract_code(input_text)
    print(f"Case {i+1}: {'PASS' if result == expected else 'FAIL'}")
    if result != expected:
        print(f"Expected:\n{repr(expected)}\nGot:\n{repr(result)}")
    print("-" * 20)
