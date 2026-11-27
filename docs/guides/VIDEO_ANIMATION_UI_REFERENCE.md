# Video Loading Animation - UI Reference

## Visual Layout

```
┌─────────────────────────────────────────────────────────┐
│                                                           │
│    ╔═══════════════════════════════════════════════╗     │
│    ║   VIDEO LOADING ANIMATION CONTAINER           ║     │
│    ║   (rounded-2xl, liquid glass effect)          ║     │
│    ║                                               ║     │
│    ║  ┌─────────────────────────────────────────┐ ║     │
│    ║  │      ASPECT-VIDEO AREA (16:9)          │ ║     │
│    ║  │  ┌───────────────────────────────────┐ │ ║     │
│    ║  │  │                                   │ │ ║     │
│    ║  │  │         Animated Progress         │ │ ║     │
│    ║  │  │              Ring                 │ │ ║     │
│    ║  │  │           ╭─────────╮             │ │ ║     │
│    ║  │  │          ╱           ╲            │ │ ║     │
│    ║  │  │        ╱       88%     ╲          │ │ ║     │
│    ║  │  │       │    📹 Rendering │         │ │ ║     │
│    ║  │  │        ╲               ╱          │ │ ║     │
│    ║  │  │         ╰─────────────╯           │ │ ║     │
│    ║  │  │                                   │ │ ║     │
│    ║  │  │   Rendering scenes...             │ │ ║     │
│    ║  │  └───────────────────────────────────┘ │ ║     │
│    ║  └─────────────────────────────────────────┘ ║     │
│    ║                                               ║     │
│    ║  ┌─ SCENE PROGRESS ──────────────────────┐   ║     │
│    ║  │  ⟳ Scene 1: Introduction              │   ║     │
│    ║  │     Rendering...                      │   ║     │
│    ║  │  ⚡ Narration                         │   ║     │
│    ║  │     This is the introduction to our   │   ║     │
│    ║  │     lesson on calculus. We'll cover   │   ║     │
│    ║  │     derivatives and integrals...      │   ║     │
│    ║  │                                       │   ║     │
│    ║  │  ✓ Scene 2: Derivatives              │   ║     │
│    ║  │     Rendered                         │   ║     │
│    ║  │  ⚡ Narration                         │   ║     │
│    ║  │     The derivative measures the rate │   ║     │
│    ║  │     of change of a function...       │   ║     │
│    ║  │                                       │   ║     │
│    ║  │  ⟳ Scene 3: Muxing audio            │   ║     │
│    ║  │     Muxing audio...                  │   ║     │
│    ║  │  ✓ Scene 4: Final Results            │   ║     │
│    ║  │     Complete                         │   ║     │
│    ║  └─────────────────────────────────────────┘   ║     │
│    ║                                               ║     │
│    ╚═══════════════════════════════════════════════╝     │
│                                                           │
└─────────────────────────────────────────────────────────┘
```

## Scene Item States

### Pending (Gray)
```
  ○ Scene 1: Title                           Pending
```

### Rendering (Amber with rotation)
```
  ⟳ Scene 1: Title                          Rendering...
```

### Script Display (Expanded)
```
  ⟳ Scene 1: Title                          Rendering...
    ⚡ Narration
    Full script text goes here with automatic
    line wrapping and color highlighting...
```

### Complete (Green checkmark)
```
  ✓ Scene 1: Title                          Rendered
    ⚡ Narration
    Full script text goes here...
```

### Muxing (Green checkmark with status)
```
  ✓ Scene 1: Title                          Muxing audio...
    ⚡ Narration
    Full script text...
```

## Color Palette

| Element | Color | Opacity | Usage |
|---------|-------|---------|-------|
| Background | `slate-900` | 80% | Main container |
| Background Gradient | `slate-950` | 80% | Via gradient |
| Border | `white` | 10% | Container edge |
| Primary Text | `white` | 90% | Scene titles |
| Secondary Text | `white` | 70% | Narration text |
| Tertiary Text | `white` | 60% | Phase labels |
| Quaternary Text | `white` | 50% | Status labels |
| Muted Text | `white` | 40% | Placeholder |
| Rendering Icon | `amber-400` | 80% | Loader animation |
| Complete Icon | `emerald-400` | 80% | Checkmark |
| Progress Gradient | white → `gray-300` | 100% | SVG gradient |
| Script Background | `white` | 5% | Card background |
| Script Border | `white` | 10% | Card border |
| Success Badge | `emerald-500` | 10% | Final status |
| Success Badge Border | `emerald-400` | 30% | Border |
| Completion Overlay | `black` | 20% | Fade effect |

## Animation Timings

| Animation | Duration | Easing | Repeat |
|-----------|----------|--------|--------|
| Container fade-in | 300ms | ease | once |
| Progress circle | 300ms | linear | per update |
| Scene item fade-in | varies | ease | each scene |
| Scene item slide | 300ms | ease | per scene |
| Loader rotation | 1000ms | linear | infinite |
| Checkmark scale | 300ms | ease | once per scene |
| Script expand | 200ms | ease | per script |
| Video player fade | 200ms | ease | on complete |
| Completion badge | spring | 200ms damping | once |

## Responsive Breakpoints

- **Default**: Full width, max-w-3xl
- **Mobile**: Maintains aspect ratio, padding responsive
- **Tablet**: Scene list auto-scrolls on overflow
- **Desktop**: Full horizontal layout

## Key React Props

```typescript
interface VideoLoadingAnimationProps {
  onComplete: () => void;        // Called when progress reaches 100%
  videoUrl?: string;             // URL to video file, displays when complete
}

interface SceneProgress {
  sceneIndex: number;            // 1-based scene number
  sceneTitle: string;            // Scene name/title
  status: "pending" | "rendering" | "rendering_complete" | "muxing" | "complete";
  script?: string;               // Full TTS narration text
}
```

## Integration Points

1. **Store**: `useChatStore()` provides:
   - `videoProgress` (0-100 number)
   - `videoProgressMessage` (string with parsed content)

2. **LoadingBubble**: Polls `conversations[activeId].messages` for:
   - System messages
   - Metadata type "progress"

3. **Parse Patterns**:
   - `/Rendering scene (\d+):\s*(.+)/i`
   - `/Scene (\d+) script:\s*(.+)/i`
   - `/Muxing scene (\d+)/i`
   - `/Displaying results/i`

4. **Progress Calculation**:
   - Rendering: `min(75, (sceneIdx / 10) * 60)`
   - Muxing: `60 + (sceneIdx / 10) * 30`
   - Display: `98`

## Accessibility

- Progress bar has implicit role via aria attributes
- Text contrast: 7:1 for normal text, 4.5:1 for secondary
- Icons: Semantic meaning obvious from context
- No auto-play audio or flashing content
- Respects `prefers-reduced-motion` (inherited from system)

## Performance

- **Poll Interval**: 500ms (non-blocking)
- **Re-renders**: Only on message updates
- **Memory**: Auto-cleans intervals on unmount
- **CSS**: Hardware-accelerated transforms
- **Animations**: 60fps via Framer Motion

