# Manim Examples Integration System

## Overview

This system enhances the LLM's ability to generate high-quality Manim educational videos by providing curated examples and learning patterns. The system teaches the LLM to utilize proven Manim techniques and patterns from real examples.

## Architecture

### 1. ManimExamplesService (`backend/new_backend/services/manim_examples_service.py`)

The core service that provides:
- **Curated Examples**: 12+ high-quality Manim examples with metadata
- **Categorization**: Examples organized by category (basic_concepts, animations, plotting, 3d, advanced)
- **Difficulty Levels**: Basic, intermediate, and advanced examples
- **Topic Matching**: Intelligent matching of examples to educational topics
- **Learning Prompts**: Generated prompts that teach the LLM from examples

### 2. Integration Points

#### A. Enhanced System Prompts
The system now includes example-based learning in the LLM prompts:

```python
# Get relevant Manim examples for learning
examples_prompt = manim_examples_service.get_learning_prompt(prompt, difficulty="intermediate")
technique_summary = manim_examples_service.get_technique_summary()

system_video = f"""{examples_prompt}

{technique_summary}

You write clear, in-depth, 3Blue1Brown-style Manim lessons.
...
```

#### B. Code Enhancement Pipeline
Generated code is enhanced with example-based improvements:

```python
cleaned = _optimize_3d_rendering(cleaned)  # Optimize 3D for speed
cleaned = _enhance_with_examples(cleaned, prompt)  # Apply example-based improvements
code = _fix_layout_overlaps(_fix_kodisc_imports(cleaned))
```

## Example Categories and Content

### 1. Basic Concepts (3 examples)
- **ManimCELogo**: Simple logo creation with basic shapes and colors
- **BraceAnnotation**: Using braces to annotate mathematical relationships  
- **VectorArrow**: Vector visualization with coordinate system

**Key Techniques**: VGroup, MathTex, basic shapes, positioning, annotations

### 2. Animations (3 examples)
- **PointMovingOnShapes**: Complex animation with path following and rotation
- **MovingAround**: Basic object transformations and movements
- **MovingAngle**: Dynamic angle measurement with ValueTracker

**Key Techniques**: MoveAlongPath, Transform, Rotating, ValueTracker, add_updater

### 3. Plotting (2 examples)
- **SinAndCosFunctionPlot**: Function plotting with axes and labels
- **GraphAreaPlot**: Area plotting with Riemann rectangles

**Key Techniques**: Axes, plot(), get_graph_label(), get_area(), get_riemann_rectangles()

### 4. 3D Visualization (2 examples)
- **ThreeDSurfacePlot**: 3D surface plotting with parametric functions
- **ThreeDCameraRotation**: 3D camera movement and rotation

**Key Techniques**: ThreeDScene, Surface, set_camera_orientation(), begin_ambient_camera_rotation()

### 5. Advanced (2 examples)
- **OpeningManim**: Complex scene with multiple transformations and effects
- **SineCurveUnitCircle**: Complex animation with updaters and path tracing

**Key Techniques**: Transform, LaggedStart, add_updater, always_redraw, complex_animation

## How It Works

### 1. Topic Analysis
When a video generation request comes in, the system:

```python
# Get relevant examples for the topic
relevant_examples = manim_examples_service.get_examples_for_topic(topic)
```

The system uses intelligent topic matching:
- **Direct tag matching**: Looks for exact tag matches in the topic
- **Concept mapping**: Maps concepts like "function" → ["plotting", "functions"]
- **Semantic matching**: Uses keyword analysis to find relevant examples

### 2. Learning Prompt Generation
The system generates a comprehensive learning prompt:

```python
def get_learning_prompt(self, topic: str, difficulty: str = "intermediate") -> str:
    relevant_examples = self.get_examples_for_topic(topic)
    difficulty_examples = self.get_examples_by_difficulty(difficulty)
    
    # Combine and prioritize examples
    all_examples = relevant_examples + difficulty_examples
    
    # Generate structured learning prompt with examples
    prompt = f"""Here are relevant Manim examples to learn from for creating educational content about "{topic}":
    
    [Example 1: Name (category, difficulty)
    Description: ...
    Key Concepts: ...
    Code: ...]
    
    Learn from these examples to create engaging educational content about "{topic}".
    Focus on:
    - Using appropriate animation techniques for the topic
    - Creating clear visual explanations
    - Maintaining good pacing and timing
    - Using proper positioning and layout
    - Incorporating relevant mathematical concepts
    """
```

### 3. Code Enhancement
After the LLM generates code, the system applies example-based enhancements:

```python
def _enhance_with_examples(code: str, topic: str) -> str:
    relevant_examples = manim_examples_service.get_examples_for_topic(topic)
    
    # Extract techniques from examples
    techniques_to_apply = []
    for example in relevant_examples[:3]:
        if "animation" in example.category:
            techniques_to_apply.append("smooth_animations")
        if "plotting" in example.category:
            techniques_to_apply.append("proper_plotting")
        # ... more technique detection
    
    # Apply enhancements
    if "smooth_animations" in techniques_to_apply:
        # Add smooth animation timing
        enhanced_code = _re.sub(
            r'self\.play\(([^)]+)\)',
            r'self.play(\1, run_time=2)',
            enhanced_code
        )
    
    # ... more enhancements
```

## Benefits

### 1. Improved Code Quality
- **Proven Patterns**: Uses techniques from working examples
- **Better Structure**: Follows established Manim best practices
- **Reduced Errors**: Applies tested patterns that are known to work

### 2. Enhanced Learning
- **Contextual Examples**: Provides relevant examples for each topic
- **Technique Transfer**: Teaches the LLM to apply techniques appropriately
- **Progressive Complexity**: Offers examples at different difficulty levels

### 3. Better User Experience
- **More Engaging Videos**: Uses proven animation techniques
- **Consistent Quality**: Applies established patterns consistently
- **Faster Development**: Reduces trial-and-error in code generation

## Usage Examples

### Example 1: Calculus Topic
For a "calculus" topic, the system would:
1. Match examples: GraphAreaPlot (integration), SinAndCosFunctionPlot (functions)
2. Generate learning prompt with these examples
3. Apply plotting and area calculation techniques
4. Enhance code with proper axes setup and smooth animations

### Example 2: 3D Physics Topic
For a "3D physics" topic, the system would:
1. Match examples: ThreeDSurfacePlot, ThreeDCameraRotation
2. Generate learning prompt with 3D examples
3. Apply 3D optimization techniques
4. Enhance code with camera setup and surface rendering

### Example 3: Animation Topic
For an "animation" topic, the system would:
1. Match examples: PointMovingOnShapes, MovingAround, MovingAngle
2. Generate learning prompt with animation examples
3. Apply smooth animation techniques
4. Enhance code with proper timing and transitions

## Testing

Run the test script to verify the system:

```bash
cd backend
python3 test_examples_service.py
```

This will test:
- Category organization
- Topic matching
- Learning prompt generation
- Technique summary
- Code snippet extraction

## Future Enhancements

### 1. Dynamic Example Loading
- Load examples from external sources
- User-contributed examples
- Version-specific examples

### 2. Advanced Topic Matching
- Semantic similarity matching
- Machine learning-based relevance scoring
- Contextual example selection

### 3. Interactive Learning
- Example-based code suggestions
- Real-time technique recommendations
- Adaptive difficulty adjustment

### 4. Performance Optimization
- Cached example matching
- Pre-computed learning prompts
- Optimized code enhancement

## Conclusion

The Manim Examples Integration System significantly improves the quality of generated educational videos by:

1. **Teaching the LLM** from proven, working examples
2. **Applying best practices** consistently across all generated content
3. **Reducing errors** by using tested patterns and techniques
4. **Enhancing user experience** with better animations and visual quality

The system is modular, extensible, and can be easily enhanced with new examples and techniques as needed.
