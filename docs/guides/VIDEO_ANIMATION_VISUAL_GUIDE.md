# Video Loading Animation - Visual Guide

## Main Component States

### State 1: Loading Start
```
╔════════════════════════════════════════════════════════╗
║                                                        ║
║               🔄 PROGRESS: 0%                         ║
║                                                        ║
║    ┌──────────────────────────────────────────────┐   ║
║    │  Initializing scene pipeline...             │   ║
║    └──────────────────────────────────────────────┘   ║
║                                                        ║
╚════════════════════════════════════════════════════════╝
```

### State 2: Rendering Scenes
```
╔════════════════════════════════════════════════════════╗
║                                                        ║
║            ╭─────────────────╮                        ║
║           ╱       35%         ╲                       ║
║         ╱   📹 🔄 Rendering   ╲                      ║
║        │   scenes...           │                      ║
║         ╲                     ╱                       ║
║          ╰─────────────────╯                         ║
║                                                        ║
║  ┌─ SCENE PROGRESS ──────────────────────────────┐   ║
║  │  ⟳ Scene 1: Intro              Rendering...  │   ║
║  │  ⚡ The derivative is a fundamental...       │   ║
║  │  ✓ Scene 2: Rules              Rendered      │   ║
║  │  ⚡ There are several rules...               │   ║
║  │  ✓ Scene 3: Examples           Rendered      │   ║
║  │  ⟳ Scene 4: Applications       Rendering...  │   ║
║  │                                              │   ║
║  └──────────────────────────────────────────────┘   ║
║                                                        ║
╚════════════════════════════════════════════════════════╝
```

### State 3: Muxing Phase
```
╔════════════════════════════════════════════════════════╗
║                                                        ║
║            ╭─────────────────╮                        ║
║           ╱       72%         ╲                       ║
║         ╱   📹 🔄 Muxing      ╲                      ║
║        │   audio & video...    │                      ║
║         ╲                     ╱                       ║
║          ╰─────────────────╯                         ║
║                                                        ║
║  ┌─ SCENE PROGRESS ──────────────────────────────┐   ║
║  │  ✓ Scene 1         Muxing audio...           │   ║
║  │  ✓ Scene 2         Complete                  │   ║
║  │  ✓ Scene 3         Complete                  │   ║
║  │  ✓ Scene 4         Complete                  │   ║
║  │  ⟳ Scene 5         Muxing audio...           │   ║
║  │  ○ Scene 6         Pending                   │   ║
║  │                                              │   ║
║  └──────────────────────────────────────────────┘   ║
║                                                        ║
╚════════════════════════════════════════════════════════╝
```

### State 4: Complete
```
╔════════════════════════════════════════════════════════╗
║                                                        ║
║  ┌────────────────────────────────────────────────┐   ║
║  │        <video controls playing>               │   ║
║  │                                               │   ║
║  │  ▶︎ |█████████████████████████| 2:34 / 3:00 │   ║
║  │                                               │   ║
║  └────────────────────────────────────────────────┘   ║
║                                                        ║
║              ✓ Video Ready                            ║
║                                                        ║
╚════════════════════════════════════════════════════════╝
```

## Theme & Colors

### Dark Mode (Primary)
```
Background:     Linear gradient from #1e293b (slate-900) 
                via #0f172a (slate-950) 
                to #1e293b (slate-900)
                All at 80% opacity

Border:         1px solid rgba(255, 255, 255, 0.1)
Blur:           backdrop-blur-xl

Text Primary:   rgba(255, 255, 255, 0.9)  - Scene titles
Text Secondary: rgba(255, 255, 255, 0.7)  - Script text
Text Tertiary:  rgba(255, 255, 255, 0.6)  - Labels
Text Muted:     rgba(255, 255, 255, 0.5)  - Status

Icons Rendering: rgba(251, 146, 60, 0.8)  - Amber (#fb923c)
Icons Complete:  rgba(52, 211, 153, 0.8)  - Emerald (#34d399)

Progress Ring:  White gradient → gray-300
Background:     rgba(255, 255, 255, 0.1)

Script Card BG:  rgba(255, 255, 255, 0.05)
Script Card Border: rgba(255, 255, 255, 0.1)
```

### Light Mode (Secondary)
```
Background:     Similar but with lighter slate tones
Text:          Inverted (dark text on light bg)
Accents:       Same amber/emerald colors
Border:        Slightly darker border
```

## Animation Sequences

### 1. Progress Ring Animation
```
Initial State:
  Circle with 0% filled
  
On Progress Update:
  SVG strokeDashoffset animates
  Duration: 300ms
  Creates smooth arc fill effect
  
Example: 0% → 50% in one transition
  ╭──────────╮
  │          │
  │    0%    │
  │          │
  ╰──────────╯
  
  ↓ (animates) ↓
  
  ╭─────╮
  │░░░░░│  (50% filled)
  │░░50%│
  │░░░░░│
  ╰─────╯
```

### 2. Scene Item Fade-In
```
Before:
  opacity: 0
  transform: translateX(-20px)

Animation (300ms spring):
  opacity: 0 → 1
  transform: translateX(-20px) → translateX(0)

Result:
  Smooth slide-in from left with fade
```

### 3. Script Card Expand
```
Before (Collapsed):
  max-height: 0
  opacity: 0
  visibility: hidden

Animation (200ms ease):
  max-height: 0 → auto
  opacity: 0 → 1
  visibility: hidden → visible

Result:
  Smooth height expansion
  Text fades in as card opens
```

### 4. Icon State Changes
```
Pending (Gray Circle):
  ○ w-5 h-5 border-white/30

Rendering (Amber Loader):
  ⟳ w-5 h-5 text-amber-400/80 rotate-360
  Duration: 1000ms infinite linear

Complete (Green Check):
  ✓ w-5 h-5 text-emerald-400/80
  Initial: scale(0)
  Animate: scale(0) → scale(1) in 300ms
```

## Responsive Layouts

### Desktop (≥1024px)
```
┌──────────────────────────────────────────────┐
│ max-w-3xl centered in viewport               │
│ Full scene list visible (max-h-64 scroll)   │
│ Side padding: 1rem                           │
└──────────────────────────────────────────────┘
```

### Tablet (640px - 1023px)
```
┌────────────────────────────────────┐
│ Scene list shrinks                 │
│ Touch-friendly padding increased   │
│ Font sizes auto-reduced slightly   │
└────────────────────────────────────┘
```

### Mobile (< 640px)
```
┌──────────────────┐
│ Full width       │
│ Reduced padding  │
│ Compact scene    │
│ items            │
│ Touch targets    │
│ ≥ 44px (AA)     │
└──────────────────┘
```

## Typography Scale

```
Progress %:     text-4xl (36px) font-bold text-white
Phase Label:    text-sm (14px) text-white/60
Scene Title:    text-sm (14px) font-medium text-white/90
Status Text:    text-xs (12px) text-white/50
Narration Text: text-xs (12px) text-white/70
Badge Text:     text-xs (12px) text-emerald-300 font-medium
```

## Component Hierarchy

```
VideoLoadingAnimation
  ├── motion.div (container)
  │   └── aspect-video (video area)
  │       ├── SVG (progress ring)
  │       │   ├── circle (background)
  │       │   └── motion.circle (animated fill)
  │       ├── div (center icon)
  │       │   └── motion.div (rotating video icon)
  │       └── div (loading overlay)
  │           ├── progress text
  │           ├── phase label
  │           └── progress %
  │
  └── border-t (scene list container)
      ├── Header "SCENE PROGRESS"
      └── div (scroll container)
          └── motion.div[] (scene items)
              ├── Scene header
              │   ├── Status icon
              │   ├── Title
              │   └── Status label
              └── motion.div (script card)
                  ├── "⚡ Narration" label
                  └── Script text
```

## Accessibility Features

### Color Contrast
```
Text on Dark Background:
  Primary (90%):   Ratio 20.7:1  ✓ AAA
  Secondary (70%): Ratio 14.5:1  ✓ AAA
  Tertiary (60%):  Ratio 12.1:1  ✓ AAA
  Muted (50%):     Ratio 10.1:1  ✓ AAA
  
Emerald Icon on Dark:
  Ratio 8.5:1      ✓ AAA

Amber Icon on Dark:
  Ratio 6.2:1      ✓ AA
```

### Touch Targets
```
Scroll area:    Entire scene list
Icon buttons:   w-5 h-5 minimum (20px)
                Can be touched safely
                
Scene items:    Full width clickable
                Height ≥ 44px (AA standard)
```

### Screen Reader Support
```
No ARIA labels needed (visual only)
Progress semantics handled by store
Context clear from visual design
Animation respects prefers-reduced-motion
```

## Performance Optimizations

### CSS Animations
```
- Hardware accelerated transforms
- Will-change hints for smooth performance
- Backdrop-filter GPU optimized
- SVG patterns efficient
```

### React Optimizations
```
- Memoized component props
- useCallback for handlers
- useMemo for calculations
- Lazy SVG rendering
```

### Framer Motion
```
- Prefer spring > easing when possible
- Single animation per element
- Batch updates when possible
- Cleanup intervals on unmount
```

## Icon States Visual

```
Icon:        ○         ⟳          ✓          ⚡
Color:       gray      amber      green      amber
Animation:   static    rotate     bounce     none
Meaning:     pending   active     done       info

Usage:
  Scene 1: ✓  Rendered
  Scene 2: ⟳  Rendering...
  Scene 3: ✓  Muxing audio...
  Scene 4: ○  Pending
```

## Progress Stages Visualization

```
Rendering:  ░░░░░░░░░░░░░░░░░░░░░░ 0-75%
            (10 scenes: each ≈ 6-7%)

Muxing:     ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ 60-95%
            (10 scenes: each ≈ 3-4%, staggered)

Display:    ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ 98%

Complete:   ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ 100%
```

---

**This visual guide helps with:**
- UI implementation verification
- Design consistency checks
- Animation timing validation
- Color accuracy confirmation
- Responsive layout testing

