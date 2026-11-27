#!/usr/bin/env python3
import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

print(f"Project root: {project_root}")
print(f"Python path: {sys.path[:3]}")

# Test Flask app context
try:
    from backend.new_backend.app import create_app
    app = create_app()
    
    with app.app_context():
        print("Flask app context created successfully")
        
        # Test import
        from backend.kodisc_renderer import KodiscRenderer
        print("KodiscRenderer imported successfully")
        
        # Test instantiation
        renderer = KodiscRenderer()
        print("KodiscRenderer instantiated successfully")
        
        # Test mux_audio method
        has_mux_audio = hasattr(renderer, 'mux_audio')
        print(f"Has mux_audio method: {has_mux_audio}")
        
        if has_mux_audio:
            print("SUCCESS: mux_audio method is available")
        else:
            print("ERROR: mux_audio method is missing")
            print(f"Available methods: {[m for m in dir(renderer) if not m.startswith('_')]}")
            
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()