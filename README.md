# Kuro

A study workspace for college students. One chat can produce a narrated video lesson, flashcards, a practice exam, graphs or code, and it can pull courses and assignments from Canvas.

I built it because my own coursework was spread over too many tabs.

## How a video lesson gets made

1. The backend asks a model (through OpenRouter) for a lesson plan and a Manim scene.
2. The scene code is cleaned and checked before it runs, because models often write Manim that does not compile.
3. Manim renders the animation, text to speech adds the narration, and the app streams progress while it works.

## Layout

| Path | What is there |
|---|---|
| `frontend/` | React, TypeScript, Vite, Tailwind, Zustand, KaTeX and Three.js |
| `backend/new_backend/routes/` | Flask endpoints: chat, video, voice, Canvas, classrooms, practice exams |
| `backend/new_backend/services/` | rendering, search, PDF processing, speech, agents, Supabase |
| `tests/` | backend tests |
| `docs/` | design notes |

`docs/notes/SYSTEM_DESIGN_MAP.md` covers the architecture in detail.

## Run it

```sh
docker build -t kuro .
docker run -p 5005:5005 --env-file .env kuro
```

The app is then at http://localhost:5005. It needs an OpenRouter key and a Supabase project.

## Status

Built solo and still in development. MIT licence.
