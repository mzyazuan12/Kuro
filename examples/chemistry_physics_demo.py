#!/usr/bin/env python3
"""
Chemistry and Physics LaTeX Enhancement Demo
============================================

This file demonstrates the enhanced LaTeX support for chemistry and physics expressions,
including molecular structures with circles and benzene-type hexagons.

New Features:
1. Enhanced SafeMathTex and SafeTex with chemistry package support
2. Molecular structure creation with atoms as circles and bonds as lines
3. Benzene ring creation with hexagon structure and alternating double bonds
4. Lewis structure creation with lone pairs
5. Chemical equation formatting
6. Physics symbols and Greek letters support
"""

from manim import *
import numpy as np

class ChemistryPhysicsDemo(Scene):
    def construct(self):
        # Title
        title = Text("Chemistry & Physics LaTeX Enhancement", font_size=36, color=BLUE)
        subtitle = Text("Molecular Structures & Enhanced Expressions", font_size=24, color=GRAY)
        title.to_edge(UP)
        subtitle.next_to(title, DOWN)
        
        self.play(Write(title), FadeIn(subtitle))
        self.wait(1)
        
        # Clear for next section
        self.clear()
        
        # Section 1: Enhanced LaTeX Support
        section1 = Text("Enhanced LaTeX Support", font_size=32, color=BLUE).to_edge(UP)
        self.play(Write(section1))
        
        # Chemistry formulas
        chem_formulas = VGroup(
            SafeMathTex(r'\ce{H2O}', font_size=28),
            SafeMathTex(r'\ce{CO2}', font_size=28),
            SafeMathTex(r'\ce{CH4}', font_size=28),
            SafeMathTex(r'\ce{NH3}', font_size=28)
        )
        chem_formulas.arrange(DOWN, buff=0.3)
        chem_formulas.move_to(ORIGIN)
        
        self.play(FadeIn(chem_formulas, shift=UP))
        self.wait(2)
        
        # Clear for next section
        self.clear()
        
        # Section 2: Chemical Equations
        section2 = Text("Chemical Equations", font_size=32, color=BLUE).to_edge(UP)
        self.play(Write(section2))
        
        # Create chemical equation
        equation = create_chemical_equation(['H2', 'O2'], ['H2O'])
        equation.move_to(ORIGIN)
        
        self.play(Create(equation))
        self.wait(2)
        
        # Clear for next section
        self.clear()
        
        # Section 3: Molecular Structures
        section3 = Text("Molecular Structures", font_size=32, color=BLUE).to_edge(UP)
        self.play(Write(section3))
        
        # Create methane molecule
        methane = create_molecular_structure(
            atoms=['C', 'H', 'H', 'H', 'H'],
            bonds=[(0, 1), (0, 2), (0, 3), (0, 4)],
            scale=0.8
        )
        methane.move_to(ORIGIN)
        
        methane_label = SafeMathTex(r'\ce{CH4}', font_size=24)
        methane_label.next_to(methane, DOWN, buff=0.3)
        
        self.play(Create(methane))
        self.play(Write(methane_label))
        self.wait(2)
        
        # Clear for next section
        self.clear()
        
        # Section 4: Benzene Ring
        section4 = Text("Benzene Ring (Hexagon)", font_size=32, color=BLUE).to_edge(UP)
        self.play(Write(section4))
        
        # Create benzene ring
        benzene = create_benzene_ring(center=ORIGIN, scale=1.2)
        
        benzene_label = SafeMathTex(r'\ce{C6H6}', font_size=24)
        benzene_label.next_to(benzene, DOWN, buff=0.3)
        
        self.play(Create(benzene))
        self.play(Write(benzene_label))
        self.wait(2)
        
        # Clear for next section
        self.clear()
        
        # Section 5: Lewis Structures
        section5 = Text("Lewis Structures", font_size=32, color=BLUE).to_edge(UP)
        self.play(Write(section5))
        
        # Create water molecule with lone pairs
        water = create_lewis_structure(
            atoms=['O', 'H', 'H'],
            lone_pairs=[2, 0, 0],  # Oxygen has 2 lone pairs
            scale=0.8
        )
        water.move_to(ORIGIN)
        
        water_label = SafeMathTex(r'\ce{H2O}', font_size=24)
        water_label.next_to(water, DOWN, buff=0.3)
        
        self.play(Create(water))
        self.play(Write(water_label))
        self.wait(2)
        
        # Clear for next section
        self.clear()
        
        # Section 6: Physics Expressions
        section6 = Text("Physics Expressions", font_size=32, color=BLUE).to_edge(UP)
        self.play(Write(section6))
        
        # Physics formulas with enhanced LaTeX
        physics_formulas = VGroup(
            SafeMathTex(r'i\hbar\frac{\partial}{\partial t}\psi = \hat{H}\psi', font_size=24),
            SafeMathTex(r'E = mc^2', font_size=24),
            SafeMathTex(r'F = ma', font_size=24),
            SafeMathTex(r'E_n = \hbar\omega(n + \frac{1}{2})', font_size=24)
        )
        physics_formulas.arrange(DOWN, buff=0.4)
        physics_formulas.move_to(ORIGIN)
        
        self.play(FadeIn(physics_formulas, shift=UP))
        self.wait(2)
        
        # Clear for next section
        self.clear()
        
        # Section 7: Greek Letters and Symbols
        section7 = Text("Greek Letters & Physics Symbols", font_size=32, color=BLUE).to_edge(UP)
        self.play(Write(section7))
        
        # Greek letters and physics symbols
        symbols = VGroup(
            SafeMathTex(r'\alpha, \beta, \gamma, \delta', font_size=24),
            SafeMathTex(r'\epsilon, \theta, \lambda, \mu', font_size=24),
            SafeMathTex(r'\nu, \pi, \rho, \sigma', font_size=24),
            SafeMathTex(r'\tau, \phi, \psi, \omega', font_size=24),
            SafeMathTex(r'\hbar, \Delta, \Gamma, \Omega', font_size=24)
        )
        symbols.arrange(DOWN, buff=0.3)
        symbols.move_to(ORIGIN)
        
        self.play(FadeIn(symbols, shift=UP))
        self.wait(2)
        
        # Clear for final section
        self.clear()
        
        # Section 8: Complex Chemical Reaction
        section8 = Text("Complex Chemical Reaction", font_size=32, color=BLUE).to_edge(UP)
        self.play(Write(section8))
        
        # Create a more complex reaction
        complex_equation = create_chemical_equation(
            ['C6H6', '3H2'],
            ['C6H12']
        )
        complex_equation.move_to(ORIGIN)
        
        # Add benzene ring above
        benzene_small = create_benzene_ring(center=ORIGIN + UP * 2, scale=0.6)
        
        self.play(Create(benzene_small))
        self.play(Create(complex_equation))
        self.wait(2)
        
        # Final summary
        self.clear()
        summary = Text("Enhanced Chemistry & Physics Support Complete!", font_size=36, color=GREEN)
        summary.move_to(ORIGIN)
        
        self.play(Write(summary))
        self.wait(3)


class MolecularStructuresDemo(Scene):
    """Demonstration of various molecular structures"""
    
    def construct(self):
        title = Text("Molecular Structures Gallery", font_size=36, color=BLUE).to_edge(UP)
        self.play(Write(title))
        
        # Create a grid of different molecules
        molecules = []
        
        # 1. Water (H2O)
        water = create_lewis_structure(['O', 'H', 'H'], lone_pairs=[2, 0, 0], scale=0.6)
        water.move_to(LEFT * 3 + UP * 1.5)
        water_label = SafeMathTex(r'\ce{H2O}', font_size=20)
        water_label.next_to(water, DOWN, buff=0.2)
        molecules.append(VGroup(water, water_label))
        
        # 2. Carbon Dioxide (CO2)
        co2 = create_molecular_structure(
            ['C', 'O', 'O'],
            [(0, 1, 'double'), (0, 2, 'double')],
            positions=[[0, 0, 0], [-1, 0, 0], [1, 0, 0]],
            scale=0.6
        )
        co2.move_to(RIGHT * 3 + UP * 1.5)
        co2_label = SafeMathTex(r'\ce{CO2}', font_size=20)
        co2_label.next_to(co2, DOWN, buff=0.2)
        molecules.append(VGroup(co2, co2_label))
        
        # 3. Methane (CH4)
        methane = create_molecular_structure(
            ['C', 'H', 'H', 'H', 'H'],
            [(0, 1), (0, 2), (0, 3), (0, 4)],
            scale=0.6
        )
        methane.move_to(LEFT * 3 + DOWN * 1.5)
        methane_label = SafeMathTex(r'\ce{CH4}', font_size=20)
        methane_label.next_to(methane, DOWN, buff=0.2)
        molecules.append(VGroup(methane, methane_label))
        
        # 4. Ammonia (NH3)
        nh3 = create_lewis_structure(['N', 'H', 'H', 'H'], lone_pairs=[1, 0, 0, 0], scale=0.6)
        nh3.move_to(RIGHT * 3 + DOWN * 1.5)
        nh3_label = SafeMathTex(r'\ce{NH3}', font_size=20)
        nh3_label.next_to(nh3, DOWN, buff=0.2)
        molecules.append(VGroup(nh3, nh3_label))
        
        # Animate all molecules appearing
        for molecule in molecules:
            self.play(Create(molecule), run_time=0.8)
        
        self.wait(2)
        
        # Add benzene ring in center
        benzene = create_benzene_ring(center=ORIGIN, scale=0.8)
        benzene_label = SafeMathTex(r'\ce{C6H6}', font_size=24)
        benzene_label.next_to(benzene, DOWN, buff=0.3)
        
        self.play(Create(benzene), Write(benzene_label))
        self.wait(3)


class PhysicsFormulasDemo(Scene):
    """Demonstration of physics formulas with enhanced LaTeX"""
    
    def construct(self):
        title = Text("Physics Formulas with Enhanced LaTeX", font_size=36, color=BLUE).to_edge(UP)
        self.play(Write(title))
        
        # Quantum mechanics section
        quantum_title = Text("Quantum Mechanics", font_size=28, color=RED).move_to(ORIGIN + UP * 2)
        self.play(Write(quantum_title))
        
        quantum_formulas = VGroup(
            SafeMathTex(r'i\hbar\frac{\partial}{\partial t}\psi = \hat{H}\psi', font_size=24),
            SafeMathTex(r'|\psi\rangle = \sum_n c_n|n\rangle', font_size=24),
            SafeMathTex(r'\Delta x \Delta p \geq \frac{\hbar}{2}', font_size=24)
        )
        quantum_formulas.arrange(DOWN, buff=0.3)
        quantum_formulas.move_to(ORIGIN)
        
        self.play(FadeIn(quantum_formulas, shift=UP))
        self.wait(2)
        
        # Clear for classical mechanics
        self.clear()
        title2 = Text("Classical Mechanics", font_size=28, color=RED).move_to(ORIGIN + UP * 2)
        self.play(Write(title2))
        
        classical_formulas = VGroup(
            SafeMathTex(r'F = ma = m\frac{d^2x}{dt^2}', font_size=24),
            SafeMathTex(r'E = \frac{1}{2}mv^2 + mgh', font_size=24),
            SafeMathTex(r'L = T - V = \frac{1}{2}m\dot{x}^2 - V(x)', font_size=24)
        )
        classical_formulas.arrange(DOWN, buff=0.3)
        classical_formulas.move_to(ORIGIN)
        
        self.play(FadeIn(classical_formulas, shift=UP))
        self.wait(2)
        
        # Clear for thermodynamics
        self.clear()
        title3 = Text("Thermodynamics", font_size=28, color=RED).move_to(ORIGIN + UP * 2)
        self.play(Write(title3))
        
        thermo_formulas = VGroup(
            SafeMathTex(r'\Delta S = \int \frac{dQ}{T}', font_size=24),
            SafeMathTex(r'PV = nRT', font_size=24),
            SafeMathTex(r'\Delta G = \Delta H - T\Delta S', font_size=24)
        )
        thermo_formulas.arrange(DOWN, buff=0.3)
        thermo_formulas.move_to(ORIGIN)
        
        self.play(FadeIn(thermo_formulas, shift=UP))
        self.wait(2)


if __name__ == "__main__":
    # Run the demos
    print("Chemistry and Physics LaTeX Enhancement Demo")
    print("Available scenes:")
    print("1. ChemistryPhysicsDemo - Comprehensive overview")
    print("2. MolecularStructuresDemo - Molecular structures gallery")
    print("3. PhysicsFormulasDemo - Physics formulas with enhanced LaTeX")
    print("\nTo run a specific scene:")
    print("manim -pql chemistry_physics_demo.py ChemistryPhysicsDemo")
    print("manim -pql chemistry_physics_demo.py MolecularStructuresDemo")
    print("manim -pql chemistry_physics_demo.py PhysicsFormulasDemo")
