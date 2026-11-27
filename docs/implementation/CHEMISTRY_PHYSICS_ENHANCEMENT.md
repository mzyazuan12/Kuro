# Chemistry and Physics LaTeX Enhancement

## Overview

This enhancement broadens the LaTeX expression support for chemistry and physics, including molecular structures with circles and benzene-type hexagons. The system now supports comprehensive chemistry and physics notation with specialized tools for creating molecular structures.

## New Features

### 1. Enhanced LaTeX Support

#### Chemistry Package Support
The `SafeMathTex` and `SafeTex` functions now support chemistry-specific LaTeX commands:

- **Chemical formulas**: `\ce{H2O}`, `\ce{CO2}`, `\ce{CH4}`
- **Chemical equations**: `\ce{2H2 + O2 -> 2H2O}`
- **Molecular structures**: `\chemfig{C-C-C}`, `\lewis{0:2:4:6:,C}`
- **Bond notation**: `\bond{}`, `\bond[-]{}`, `\bond[=]{}`, `\bond[#]{}`
- **Lewis structures**: `\lewis{0}{}`, `\lewis[2]{}`, `\lewis[4]{}`, `\lewis[6]{}`

#### Physics Symbols Support
Enhanced support for physics symbols and Greek letters:

- **Planck's constant**: `\hbar`
- **Greek letters**: `\alpha`, `\beta`, `\gamma`, `\delta`, `\epsilon`, `\theta`, `\lambda`, `\mu`, `\nu`, `\pi`, `\rho`, `\sigma`, `\tau`, `\phi`, `\psi`, `\omega`
- **Capital Greek letters**: `\Delta`, `\Gamma`, `\Lambda`, `\Omega`, `\Phi`, `\Pi`, `\Psi`, `\Sigma`, `\Theta`, `\Upsilon`, `\Xi`

### 2. Molecular Structure Creation

#### `create_molecular_structure(atoms, bonds=None, positions=None, scale=1.0, **kwargs)`

Creates molecular structures with atoms as circles and bonds as lines.

**Parameters:**
- `atoms`: List of atom symbols (e.g., `['C', 'H', 'H', 'H', 'H']`)
- `bonds`: List of bond tuples `(atom1_idx, atom2_idx, bond_type)` where bond_type is 'single', 'double', or 'triple'
- `positions`: Optional list of custom positions for atoms
- `scale`: Scaling factor for the structure

**Example:**
```python
# Create methane molecule
methane = create_molecular_structure(
    atoms=['C', 'H', 'H', 'H', 'H'],
    bonds=[(0, 1), (0, 2), (0, 3), (0, 4)],
    scale=0.8
)

# Create carbon dioxide with double bonds
co2 = create_molecular_structure(
    ['C', 'O', 'O'],
    [(0, 1, 'double'), (0, 2, 'double')],
    positions=[[0, 0, 0], [-1, 0, 0], [1, 0, 0]],
    scale=0.6
)
```

#### `create_benzene_ring(center=ORIGIN, scale=1.0, **kwargs)`

Creates a benzene ring (hexagon) with alternating double bonds representing resonance structures.

**Parameters:**
- `center`: Center position of the benzene ring
- `scale`: Scaling factor for the ring

**Features:**
- Hexagon outline with proper geometry
- Alternating double bonds (resonance structure)
- Carbon atoms at vertices with labels
- Proper chemical representation

**Example:**
```python
# Create benzene ring
benzene = create_benzene_ring(center=ORIGIN, scale=1.2)
```

#### `create_lewis_structure(atoms, lone_pairs=None, scale=1.0, **kwargs)`

Creates Lewis structures with atoms, bonds, and lone pairs.

**Parameters:**
- `atoms`: List of atom symbols
- `lone_pairs`: List specifying number of lone pairs for each atom
- `scale`: Scaling factor for the structure

**Example:**
```python
# Create water molecule with lone pairs on oxygen
water = create_lewis_structure(
    atoms=['O', 'H', 'H'],
    lone_pairs=[2, 0, 0],  # Oxygen has 2 lone pairs
    scale=0.8
)

# Create ammonia molecule
ammonia = create_lewis_structure(
    ['N', 'H', 'H', 'H'],
    lone_pairs=[1, 0, 0, 0],  # Nitrogen has 1 lone pair
    scale=0.6
)
```

#### `create_chemical_equation(reactants, products, coefficients=None, **kwargs)`

Creates chemical equations with proper formatting.

**Parameters:**
- `reactants`: List of reactant formulas
- `products`: List of product formulas
- `coefficients`: Optional list of stoichiometric coefficients

**Example:**
```python
# Simple reaction
equation = create_chemical_equation(['H2', 'O2'], ['H2O'])

# Complex reaction
complex_eq = create_chemical_equation(
    ['C6H6', '3H2'],
    ['C6H12']
)
```

### 3. Enhanced LaTeX Expressions

#### Chemistry Formulas
```python
# Chemical formulas
SafeMathTex(r'\ce{H2O}', font_size=28)
SafeMathTex(r'\ce{CO2}', font_size=28)
SafeMathTex(r'\ce{CH4}', font_size=28)
SafeMathTex(r'\ce{NH3}', font_size=28)
```

#### Chemical Equations
```python
# Chemical equations
SafeMathTex(r'\ce{2H2 + O2 -> 2H2O}', font_size=24)
SafeMathTex(r'\ce{C6H6 + 3H2 -> C6H12}', font_size=24)
```

#### Physics Formulas
```python
# Quantum mechanics
SafeMathTex(r'i\hbar\frac{\partial}{\partial t}\psi = \hat{H}\psi', font_size=24)
SafeMathTex(r'|\psi\rangle = \sum_n c_n|n\rangle', font_size=24)
SafeMathTex(r'\Delta x \Delta p \geq \frac{\hbar}{2}', font_size=24)

# Classical mechanics
SafeMathTex(r'F = ma = m\frac{d^2x}{dt^2}', font_size=24)
SafeMathTex(r'E = \frac{1}{2}mv^2 + mgh', font_size=24)

# Thermodynamics
SafeMathTex(r'\Delta S = \int \frac{dQ}{T}', font_size=24)
SafeMathTex(r'PV = nRT', font_size=24)
SafeMathTex(r'\Delta G = \Delta H - T\Delta S', font_size=24)
```

## Usage Examples

### Complete Chemistry Scene
```python
from manim import *

class ChemistryExample(Scene):
    def construct(self):
        # Title
        title = Text("Molecular Structures", font_size=42).to_edge(UP)
        self.play(Write(title))
        
        # Create benzene ring
        benzene = create_benzene_ring(center=ORIGIN, scale=1.0)
        self.play(Create(benzene))
        
        # Chemical formula
        formula = SafeMathTex(r'\ce{C6H6}', font_size=36)
        formula.next_to(benzene, DOWN, buff=0.5)
        self.play(Write(formula))
        
        # Chemical equation
        equation = create_chemical_equation(['C6H6', '3H2'], ['C6H12'])
        equation.next_to(formula, DOWN, buff=0.5)
        self.play(Create(equation))
        
        self.wait(2)
```

### Physics Scene
```python
from manim import *

class PhysicsExample(Scene):
    def construct(self):
        # Title
        title = Text("Quantum Mechanics", font_size=42).to_edge(UP)
        self.play(Write(title))
        
        # Schrödinger equation
        schrodinger = SafeMathTex(r'i\hbar\frac{\partial}{\partial t}\psi = \hat{H}\psi', font_size=36)
        schrodinger.move_to(ORIGIN)
        self.play(Write(schrodinger))
        
        # Energy levels
        energy_levels = SafeMathTex(r'E_n = \hbar\omega(n + \frac{1}{2})', font_size=32)
        energy_levels.next_to(schrodinger, DOWN, buff=0.5)
        self.play(Write(energy_levels))
        
        self.wait(2)
```

### Molecular Structures Gallery
```python
from manim import *

class MolecularGallery(Scene):
    def construct(self):
        title = Text("Molecular Structures Gallery", font_size=36, color=BLUE).to_edge(UP)
        self.play(Write(title))
        
        # Water (H2O)
        water = create_lewis_structure(['O', 'H', 'H'], lone_pairs=[2, 0, 0], scale=0.6)
        water.move_to(LEFT * 3 + UP * 1.5)
        water_label = SafeMathTex(r'\ce{H2O}', font_size=20)
        water_label.next_to(water, DOWN, buff=0.2)
        
        # Carbon Dioxide (CO2)
        co2 = create_molecular_structure(
            ['C', 'O', 'O'],
            [(0, 1, 'double'), (0, 2, 'double')],
            positions=[[0, 0, 0], [-1, 0, 0], [1, 0, 0]],
            scale=0.6
        )
        co2.move_to(RIGHT * 3 + UP * 1.5)
        co2_label = SafeMathTex(r'\ce{CO2}', font_size=20)
        co2_label.next_to(co2, DOWN, buff=0.2)
        
        # Methane (CH4)
        methane = create_molecular_structure(
            ['C', 'H', 'H', 'H', 'H'],
            [(0, 1), (0, 2), (0, 3), (0, 4)],
            scale=0.6
        )
        methane.move_to(LEFT * 3 + DOWN * 1.5)
        methane_label = SafeMathTex(r'\ce{CH4}', font_size=20)
        methane_label.next_to(methane, DOWN, buff=0.2)
        
        # Animate all molecules
        for molecule in [VGroup(water, water_label), VGroup(co2, co2_label), VGroup(methane, methane_label)]:
            self.play(Create(molecule), run_time=0.8)
        
        self.wait(2)
```

## System Integration

### Enhanced System Prompt
The system prompt in `generate.py` has been updated to include:

1. **Chemistry-specific guidelines** for using molecular structure tools
2. **Examples** of chemistry and physics scenes
3. **Critical rules** for chemistry topics
4. **Enhanced LaTeX support** documentation

### Preflight Functions
The new chemistry functions are automatically available in the renderer prelude, so no additional imports are needed in generated scenes.

## Fallback Support

All new functions include comprehensive error handling and fallbacks:

- If LaTeX rendering fails, expressions are converted to readable text
- If molecular structure creation fails, simple placeholder structures are created
- Chemistry commands are stripped and converted to standard text when LaTeX is unavailable

## Testing

Run the demonstration file to see all features in action:

```bash
# Run comprehensive demo
manim -pql chemistry_physics_demo.py ChemistryPhysicsDemo

# Run molecular structures gallery
manim -pql chemistry_physics_demo.py MolecularStructuresDemo

# Run physics formulas demo
manim -pql chemistry_physics_demo.py PhysicsFormulasDemo
```

## Supported Chemistry Commands

### Chemical Formulas
- `\ce{H2O}` → H₂O
- `\ce{CO2}` → CO₂
- `\ce{CH4}` → CH₄
- `\ce{NH3}` → NH₃

### Chemical Equations
- `\ce{2H2 + O2 -> 2H2O}` → 2H₂ + O₂ → 2H₂O
- `\ce{C6H6 + 3H2 -> C6H12}` → C₆H₆ + 3H₂ → C₆H₁₂

### Molecular Structures
- `\chemfig{C-C-C}` → C-C-C structure
- `\lewis{0:2:4:6:,C}` → Lewis structure with lone pairs

### Bond Notation
- `\bond{}` → Single bond
- `\bond[-]{}` → Single bond
- `\bond[=]{}` → Double bond
- `\bond[#]{}` → Triple bond

## Supported Physics Symbols

### Greek Letters
- `\alpha`, `\beta`, `\gamma`, `\delta`, `\epsilon`
- `\theta`, `\lambda`, `\mu`, `\nu`, `\pi`
- `\rho`, `\sigma`, `\tau`, `\phi`, `\psi`, `\omega`

### Capital Greek Letters
- `\Delta`, `\Gamma`, `\Lambda`, `\Omega`
- `\Phi`, `\Pi`, `\Psi`, `\Sigma`
- `\Theta`, `\Upsilon`, `\Xi`

### Special Symbols
- `\hbar` → ℏ (Planck's constant)

## Future Enhancements

Potential future improvements:

1. **3D Molecular Structures**: Support for 3D molecular visualization
2. **Reaction Mechanisms**: Step-by-step reaction pathway visualization
3. **Crystal Structures**: Lattice and unit cell representations
4. **Spectroscopy**: IR, NMR, and mass spectrometry diagrams
5. **Thermodynamics**: Phase diagrams and energy profiles
6. **Quantum Chemistry**: Orbital diagrams and electron density plots

## Conclusion

This enhancement provides comprehensive support for chemistry and physics expressions in Manim, including:

- ✅ Enhanced LaTeX support for chemistry and physics
- ✅ Molecular structure creation with atoms as circles
- ✅ Benzene ring creation with hexagon structures
- ✅ Lewis structure creation with lone pairs
- ✅ Chemical equation formatting
- ✅ Physics symbols and Greek letters
- ✅ Comprehensive fallback support
- ✅ Integration with existing video generation pipeline

The system now supports a wide range of chemistry and physics topics with proper visual representation and LaTeX formatting.
