# Code Generation Fix Verification Checklist

## Pre-Deployment Checklist

### ✅ Code Changes
- [x] Updated `generate.py` with enhanced system prompt
- [x] Improved `code_project_service.py` template
- [x] Added validation method to CodeProjectService
- [x] Removed problematic font imports from layout.tsx
- [x] Added auto-fix for missing globals.css import
- [x] Added auto-fix for missing 'use client' directive
- [x] Created comprehensive test suite

### ✅ System Prompt Improvements
- [x] Enforce file annotation format: ```lang file="path"
- [x] Require ALL necessary files (page, layout, globals.css, configs)
- [x] Mandate 'use client' for interactive components
- [x] Provide complete working examples
- [x] Add explicit prohibitions (NEVER use pages/, etc.)
- [x] Include validation rules

### ✅ Template Fixes
- [x] Remove Inter font import (causes undefined errors)
- [x] Simplify layout.tsx to minimal working version
- [x] Ensure globals.css has Tailwind directives
- [x] Include all required config files
- [x] Add proper .gitignore

### ✅ Validation System
- [x] Check for required files
- [x] Validate layout imports globals.css
- [x] Validate page has 'use client' if using hooks
- [x] Validate package.json has required dependencies
- [x] Return detailed error messages

### ✅ Auto-Fix System
- [x] Auto-add missing app/page.tsx
- [x] Auto-add 'use client' to interactive components
- [x] Auto-add globals.css import to layout
- [x] Auto-complete project structure with template files

## Testing Checklist

### Unit Tests
- [ ] Run `pytest backend/new_backend/tests/test_code_generation_fixes.py`
- [ ] Verify all tests pass
- [ ] Check test coverage > 80%

### Integration Tests
- [ ] Test simple counter app generation
- [ ] Test todo list app generation
- [ ] Test dashboard with multiple components
- [ ] Test app with custom hooks
- [ ] Test app with API routes

### Manual Testing
- [ ] Generate code via API endpoint
- [ ] Verify all required files present
- [ ] Check no undefined function errors
- [ ] Confirm 'use client' directive present
- [ ] Validate imports are correct
- [ ] Test in browser (if possible)

## Deployment Checklist

### Pre-Deployment
- [ ] Review all code changes
- [ ] Run full test suite
- [ ] Check for any breaking changes
- [ ] Update documentation
- [ ] Create backup of current version

### Deployment
- [ ] Deploy to staging environment
- [ ] Run smoke tests
- [ ] Monitor error logs
- [ ] Test with real user prompts
- [ ] Verify no regressions

### Post-Deployment
- [ ] Monitor error rates
- [ ] Check user feedback
- [ ] Track completion rates
- [ ] Analyze failed generations
- [ ] Document any issues

## Verification Steps

### Step 1: Basic Generation
```bash
# Send request to /api/generate
{
  "prompt": "Create a Next.js counter app",
  "code_mode": true
}

# Expected response should include:
# - app/page.tsx with 'use client'
# - app/layout.tsx with globals.css import
# - app/globals.css with Tailwind
# - All config files
```

### Step 2: Interactive Component
```bash
# Send request
{
  "prompt": "Create a todo list with add/delete",
  "code_mode": true
}

# Verify:
# - 'use client' directive present
# - useState imported from 'react'
# - No undefined function errors
```

### Step 3: Complex App
```bash
# Send request
{
  "prompt": "Create a dashboard with charts and data tables",
  "code_mode": true
}

# Verify:
# - Multiple components
# - Proper file structure
# - All imports valid
# - No missing dependencies
```

## Common Issues to Check

### Issue 1: Missing 'use client'
**Symptom:** `Error: useState is not defined`
**Fix:** Validation should catch and auto-add directive
**Verify:** Check app/page.tsx starts with `'use client'`

### Issue 2: Undefined Imports
**Symptom:** `useWallpaper is not a function`
**Fix:** System prompt enforces standard React hooks only
**Verify:** All imports are from 'react' or 'next'

### Issue 3: Missing Files
**Symptom:** `Cannot find module './globals.css'`
**Fix:** Template includes all required files
**Verify:** Check all files in required_files list exist

### Issue 4: Invalid Config
**Symptom:** `next.config.js is invalid`
**Fix:** Template provides valid config
**Verify:** Config files are valid JavaScript/JSON

## Success Criteria

### Must Have
- ✅ 100% of generations include all required files
- ✅ 0% undefined function errors
- ✅ 100% of interactive components have 'use client'
- ✅ 100% of layouts import globals.css
- ✅ All generated code passes validation

### Should Have
- ✅ 95%+ user satisfaction
- ✅ < 5% error rate
- ✅ < 2 second generation time
- ✅ Proper TypeScript types
- ✅ Responsive Tailwind styling

### Nice to Have
- ✅ Automatic dependency detection
- ✅ Code formatting
- ✅ ESLint compliance
- ✅ Accessibility features
- ✅ Performance optimizations

## Rollback Plan

### If Issues Occur
1. **Immediate:** Revert to previous version
2. **Short-term:** Fix critical bugs
3. **Long-term:** Improve validation and testing

### Rollback Steps
```bash
# 1. Restore previous version
git checkout <previous-commit>

# 2. Redeploy
./deploy.sh

# 3. Verify rollback successful
curl /api/generate -d '{"prompt":"test","code_mode":true}'

# 4. Monitor error logs
tail -f logs/error.log
```

## Documentation Updates

### Files to Update
- [ ] README.md - Add code generation section
- [ ] API_DOCS.md - Document code_mode parameter
- [ ] TROUBLESHOOTING.md - Add common issues
- [ ] CHANGELOG.md - Document changes

### User-Facing Docs
- [ ] How to use code generation
- [ ] Supported frameworks
- [ ] Common patterns
- [ ] Troubleshooting guide

## Monitoring

### Metrics to Track
- **Generation Success Rate:** % of successful generations
- **Error Rate:** % of generations with errors
- **Validation Pass Rate:** % passing automated validation
- **User Satisfaction:** Feedback scores
- **Response Time:** Average generation time

### Alerts to Set Up
- ⚠️ Error rate > 5%
- ⚠️ Validation failures > 10%
- ⚠️ Response time > 5 seconds
- ⚠️ User complaints > 3 per day

## Sign-Off

### Development Team
- [ ] Code reviewed by: _______________
- [ ] Tests verified by: _______________
- [ ] Documentation updated by: _______________

### QA Team
- [ ] Manual testing completed by: _______________
- [ ] Integration tests passed by: _______________
- [ ] Performance verified by: _______________

### Product Team
- [ ] Feature approved by: _______________
- [ ] User experience validated by: _______________
- [ ] Ready for deployment: _______________

---

**Date:** _____________
**Version:** _____________
**Deployed By:** _____________
