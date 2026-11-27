#!/usr/bin/env python3

# Test script to isolate the kodisc_renderer issue

try:
    print("Testing kodisc_renderer import...")
    from backend.kodisc_renderer import KodiscRenderer
    print("✅ KodiscRenderer imported successfully")
except Exception as e:
    print(f"❌ Import failed: {e}")
    print(f"Error type: {type(e).__name__}")
    
    # Try to identify the specific issue
    import traceback
    traceback.print_exc()