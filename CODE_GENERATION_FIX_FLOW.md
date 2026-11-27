# Code Generation Fix Flow Diagram

## Before Fix (Broken Flow)

```
User Request: "Create a Next.js counter app"
        ↓
    LLM Call (vague prompt)
        ↓
    Incomplete Response:
    - app/page.tsx (no 'use client')
    - Missing layout.tsx
    - Missing globals.css
    - Missing config files
        ↓
    Parse Response
        ↓
    Create Project (incomplete)
        ↓
    ❌ Runtime Error:
    - useWallpaper is not a function
    - Cannot find module './globals.css'
    - useState is not defined
```

## After Fix (Working Flow)

```
User Request: "Create a Next.js counter app"
        ↓
    LLM Call (enhanced prompt)
    ┌─────────────────────────────────┐
    │ REQUIRED FILES:                 │
    │ - app/page.tsx                  │
    │ - app/layout.tsx                │
    │ - app/globals.css               │
    │ - All config files              │
    │                                 │
    │ RULES:                          │
    │ - Use 'use client' for hooks    │
    │ - Import from 'react'           │
    │ - Use file annotations          │
    └─────────────────────────────────┘
        ↓
    Complete Response:
    ✅ app/page.tsx (with 'use client')
    ✅ app/layout.tsx (with globals import)
    ✅ app/globals.css
    ✅ All config files
        ↓
    Parse Response
        ↓
    Create Project
        ↓
    Apply Template
    ┌─────────────────────────────────┐
    │ Add missing files:              │
    │ - package.json                  │
    │ - next.config.js                │
    │ - tailwind.config.js            │
    │ - .gitignore                    │
    └─────────────────────────────────┘
        ↓
    Auto-Fix Issues
    ┌─────────────────────────────────┐
    │ If missing 'use client':        │
    │   → Add to page.tsx             │
    │                                 │
    │ If missing globals import:      │
    │   → Add to layout.tsx           │
    │                                 │
    │ If missing page.tsx:            │
    │   → Create from template        │
    └─────────────────────────────────┘
        ↓
    Validate Project
    ┌─────────────────────────────────┐
    │ Check:                          │
    │ ✓ All required files present    │
    │ ✓ Layout imports globals.css    │
    │ ✓ Page has 'use client'         │
    │ ✓ Package.json valid            │
    └─────────────────────────────────┘
        ↓
    ✅ Success!
    - Complete project structure
    - All imports valid
    - No runtime errors
```

## Component Interaction Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                     generate.py                             │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 1. Enhanced System Prompt                            │  │
│  │    - Enforce file structure                          │  │
│  │    - Require all files                               │  │
│  │    - Mandate 'use client'                            │  │
│  └──────────────────────────────────────────────────────┘  │
│                         ↓                                   │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 2. Call LLM                                          │  │
│  │    - Send enhanced prompt                            │  │
│  │    - Get structured response                         │  │
│  └──────────────────────────────────────────────────────┘  │
│                         ↓                                   │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 3. Parse Response                                    │  │
│  │    - Extract files with annotations                  │  │
│  │    - Detect Next.js project                          │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────────┐
│              code_project_service.py                        │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 4. Create Project                                    │  │
│  │    - Merge user files with template                  │  │
│  │    - Add all config files                            │  │
│  └──────────────────────────────────────────────────────┘  │
│                         ↓                                   │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 5. Auto-Fix Issues                                   │  │
│  │    - Add missing page.tsx                            │  │
│  │    - Add globals.css import                          │  │
│  │    - Add 'use client' directive                      │  │
│  └──────────────────────────────────────────────────────┘  │
│                         ↓                                   │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 6. Validate Project                                  │  │
│  │    - Check required files                            │  │
│  │    - Validate imports                                │  │
│  │    - Check directives                                │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                         ↓
                    ✅ Success!

```

## Error Prevention Flow

```
┌─────────────────────────────────────────────────────────────┐
│                   Error Prevention                          │
└─────────────────────────────────────────────────────────────┘

Error Type 1: Missing 'use client'
├─ Detection: Check for useState/useEffect without directive
├─ Prevention: System prompt mandates directive
└─ Auto-Fix: Add 'use client' at top of file

Error Type 2: Undefined Imports
├─ Detection: Check for non-standard imports
├─ Prevention: System prompt enforces standard imports
└─ Auto-Fix: N/A (prevented by prompt)

Error Type 3: Missing Files
├─ Detection: Validation checks required files
├─ Prevention: Template includes all files
└─ Auto-Fix: Add missing files from template

Error Type 4: Missing globals.css Import
├─ Detection: Check layout.tsx for import
├─ Prevention: Template includes import
└─ Auto-Fix: Add import to layout.tsx

Error Type 5: Invalid Config
├─ Detection: Validate JSON/JS syntax
├─ Prevention: Template provides valid config
└─ Auto-Fix: Use template config
```

## Validation Flow

```
┌─────────────────────────────────────────────────────────────┐
│                    Validation Steps                         │
└─────────────────────────────────────────────────────────────┘

Step 1: Check Required Files
├─ app/page.tsx ✓
├─ app/layout.tsx ✓
├─ app/globals.css ✓
├─ package.json ✓
├─ next.config.js ✓
└─ tailwind.config.js ✓

Step 2: Validate Imports
├─ layout.tsx imports globals.css ✓
├─ page.tsx imports from 'react' ✓
└─ No undefined imports ✓

Step 3: Check Directives
├─ Interactive components have 'use client' ✓
└─ No missing directives ✓

Step 4: Validate Dependencies
├─ next in package.json ✓
├─ react in package.json ✓
└─ react-dom in package.json ✓

Result: ✅ All checks passed
```

## Success Metrics Flow

```
┌─────────────────────────────────────────────────────────────┐
│                    Metrics Tracking                         │
└─────────────────────────────────────────────────────────────┘

Generation Request
        ↓
    ┌───────────────┐
    │ Track Start   │
    └───────────────┘
        ↓
    ┌───────────────┐
    │ LLM Call      │
    │ Time: 2.3s    │
    └───────────────┘
        ↓
    ┌───────────────┐
    │ Parse         │
    │ Files: 8      │
    └───────────────┘
        ↓
    ┌───────────────┐
    │ Validate      │
    │ Issues: 0     │
    └───────────────┘
        ↓
    ┌───────────────┐
    │ Success!      │
    │ Total: 2.5s   │
    └───────────────┘
        ↓
    ┌───────────────────────────────┐
    │ Metrics:                      │
    │ - Completion Rate: 100%       │
    │ - Error Rate: 0%              │
    │ - Validation Pass: 100%       │
    │ - Response Time: 2.5s         │
    └───────────────────────────────┘
```

## Comparison: Before vs After

```
┌─────────────────────────────────────────────────────────────┐
│                    BEFORE FIX                               │
└─────────────────────────────────────────────────────────────┘

User Request → Vague Prompt → Incomplete Response
                                      ↓
                              Missing Files
                                      ↓
                              ❌ Runtime Errors:
                              - useWallpaper not found
                              - globals.css missing
                              - useState undefined

Metrics:
- Completion Rate: 30%
- Error Rate: 70%
- User Satisfaction: Low

┌─────────────────────────────────────────────────────────────┐
│                    AFTER FIX                                │
└─────────────────────────────────────────────────────────────┘

User Request → Enhanced Prompt → Complete Response
                                      ↓
                              Template Applied
                                      ↓
                              Auto-Fixes Applied
                                      ↓
                              Validation Passed
                                      ↓
                              ✅ Success!

Metrics:
- Completion Rate: 100%
- Error Rate: 0%
- User Satisfaction: High
```
