# Scene Fallback Debug Fixes

## Problem Analysis

Scenes were falling back to `SafeScene` or simplified versions due to several critical bugs in error handling and validation logic.

## Root Causes Identified

### 1. **Renderer Retry Logic Bug** (CRITICAL)
**Location**: `backend/kodisc_renderer.py` - `_render_with_manim()`

**Problem**: When LaTeX or 3D errors were detected on the first attempt, the code would:
- Modify the command to use fallbacks (SafeTex or cairo renderer)
- Use `continue` which skipped the actual retry
- The modified command was never executed

**Fix**: 
- Changed retry logic to properly retry with modified commands
- Increased max_attempts to 3 to allow for LaTeX/3D fallbacks + additional retry
- Added proper error message capture and logging
- Fixed the continue logic to actually retry with new commands

### 2. **Poor Error Logging**
**Location**: Both `kodisc_renderer.py` and `generate.py`

**Problem**: 
- Errors weren't being properly captured or logged
- `last_error` wasn't being set consistently
- Error details were lost between retry attempts

**Fix**:
- Added comprehensive error logging at each step
- Capture full error messages (stderr + stdout)
- Extract relevant error lines for better debugging
- Propagate errors from renderer to generate route
- Added traceback logging for exceptions

### 3. **Overly Aggressive Validation**
**Location**: `backend/new_backend/routes/generate.py` - `_validate_scene_code_basic()`

**Problem**:
- Validation was treating warnings as hard errors
- Scenes with minor issues were being dropped entirely
- Strict validation mode was too strict

**Fix**:
- Distinguish between hard errors (syntax, missing class) and warnings
- Only skip scenes in strict mode if there are actual hard errors
- Allow scenes with warnings to proceed (renderer will catch real issues)
- Better error categorization

### 4. **Error Message Sanitization in Fallbacks**
**Location**: `backend/new_backend/routes/generate.py` - SafeScene fallback

**Problem**:
- Error messages in SafeScene fallback weren't properly sanitized
- Could cause syntax errors in the fallback code itself
- Single quotes in error messages broke the fallback

**Fix**:
- Properly escape all special characters in error messages
- Use double quotes consistently
- Sanitize before inserting into code string

## Changes Made

### `backend/kodisc_renderer.py`

1. **Fixed `_render_with_manim()` retry logic**:
   - Increased max_attempts to 3
   - Fixed LaTeX/3D fallback retry logic
   - Added comprehensive error logging
   - Better error message extraction

2. **Improved `render_scene()`**:
   - Added debug logging for code length
   - Better error propagation
   - Traceback logging for exceptions

### `backend/new_backend/routes/generate.py`

1. **Enhanced retry mechanism**:
   - Better error detail capture and logging
   - Track errors across retry attempts
   - More informative error messages

2. **Fixed validation logic**:
   - Distinguish hard errors from warnings
   - Only skip scenes with actual hard errors in strict mode
   - Allow warnings to proceed

3. **Fixed SafeScene fallback**:
   - Proper error message sanitization
   - Consistent quote usage
   - Better exception handling

## Expected Improvements

1. **Fewer Unnecessary Fallbacks**: Scenes with minor warnings will no longer fall back unnecessarily
2. **Better Error Visibility**: All errors are now properly logged and visible for debugging
3. **Proper Retry Logic**: LaTeX and 3D errors now properly trigger fallbacks and retries
4. **More Robust Fallbacks**: Fallback code itself is more robust and won't fail due to error message issues

## Debugging Tips

When scenes are still falling back, check:

1. **Renderer logs**: Look for `[video] Scene X render error details:` messages
2. **Validation warnings**: Check if scenes have hard errors vs warnings
3. **Manim output**: Check `renderer.last_error` for actual Manim errors
4. **Error propagation**: Verify errors are being captured at each retry attempt

## Testing

To test the fixes:

1. Generate a video with complex scenes
2. Check logs for error messages - they should be detailed now
3. Verify scenes with warnings still render (not just hard errors)
4. Check that LaTeX/3D errors trigger proper fallbacks

## Next Steps

If scenes are still falling back:

1. Check the actual Manim error messages in logs
2. Verify Manim installation and dependencies
3. Check if specific code patterns are causing issues
4. Review validation warnings to see if they're legitimate

