# Test Suite Documentation

This directory contains a streamlined, comprehensive test suite for the AI-Powered Ad Copy Generator.

## 🎯 **Single Test File Approach**

We've consolidated all critical functionality into **one comprehensive test file** that covers everything in under 2 minutes:

### Test Files

1. **`test_ci_cd_simple.py`** - **MAIN TEST FILE** - Covers all essential functionality
   - Server health and endpoints
   - Performance tracking
   - Export functionality (all formats)
   - Ad generation with character limits
   - URL validation
   - Vector database operations

## 🧪 Running Tests

### Quick CI/CD Test (Recommended)
```bash
# Make sure your application is running
uv run python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

# In another terminal, run the comprehensive test
python3 tests/test_ci_cd_simple.py
```

### What Gets Tested
- ✅ Server health and endpoints
- ✅ Performance tracking and stats
- ✅ Export functionality (Excel RSA, Facebook, LinkedIn, CSV)
- ✅ Ad generation with character limit validation
- ✅ URL validation and error handling
- ✅ Vector database operations

## 🔍 What the Tests Check

### Cross-Contamination Detection
- **URL Isolation**: Ensures content from one URL doesn't leak into responses for another URL
- **Search Query Specificity**: Verifies that search queries include URL context
- **Source URL Filtering**: Tests that vector search filters by source URL
- **Consecutive Requests**: Ensures isolation is maintained across multiple requests

### RAG System Tests
- **Search with Filter**: Tests the `search_with_filter` method
- **Fallback Logic**: Verifies system falls back to fresh content when search fails
- **Metadata Consistency**: Checks that RAG usage is properly tracked
- **Performance**: Tests system reliability under load

### Content Validation
- **Forbidden Keywords**: Checks that inappropriate keywords don't appear
- **Expected Keywords**: Verifies that appropriate keywords are present
- **Response Structure**: Ensures proper JSON structure and metadata

## 🚨 Critical Scenarios Tested

### 1. Starbucks vs Olive Garden Isolation
```python
# Test that Starbucks content doesn't contain Olive Garden keywords
forbidden_keywords = [
    'olive garden', 'pasta', 'breadsticks', 'italian', 'fettuccine',
    'alfredo', 'chicken parmigiana', 'shrimp scampi'
]
```

### 2. Consecutive Requests
```python
# Test multiple URLs in sequence to ensure isolation
urls = ['starbucks.com', 'olivegarden.com', 'mcdonalds.com']
# Each response should only contain content from its respective URL
```

### 3. RAG Functionality
```python
# Test that RAG is working with proper filtering
search_query = f"Content from {url} about {product} for {audience} audience with {goal} goal"
# Should only return content from the specified URL
```

## 📊 Test Results Interpretation

### ✅ PASSED
- No cross-contamination detected
- RAG system working correctly
- Proper URL isolation maintained
- All functionality working as expected

### ❌ FAILED
- Cross-contamination detected
- RAG system not working properly
- URL isolation broken
- Need to review and fix issues

## 🔧 Troubleshooting

### Application Not Running
```bash
# Start the application first
python3 run.py

# Then run tests in another terminal
python3 tests/run_cross_contamination_tests.py
```

### Test Failures
1. **Cross-contamination detected**: Check the RAG implementation in `main.py` and `vectordb.py`
2. **RAG not working**: Verify the `search_with_filter` method is implemented
3. **Metadata missing**: Check that all required metadata fields are included

### Common Issues
- **Port 8000 in use**: Kill existing processes with `lsof -ti:8000 | xargs kill -9`
- **Dependencies missing**: Run `pip install -r requirements.txt`
- **Environment variables**: Ensure `.env` file is properly configured

## 🎯 Test Coverage

### Unit Tests
- ✅ RAG isolation logic
- ✅ URL filtering functionality
- ✅ Search query construction
- ✅ Metadata handling
- ✅ Error handling

### Integration Tests
- ✅ Real API calls
- ✅ Cross-contamination detection
- ✅ Consecutive request isolation
- ✅ Performance testing
- ✅ Error handling

### Smoke Tests
- ✅ Quick functionality check
- ✅ Basic cross-contamination detection
- ✅ Application health check

## 📈 Continuous Monitoring

These tests should be run:
- **Before deployment** to catch regressions
- **After code changes** to ensure no cross-contamination
- **Regularly** to monitor system health
- **When adding new URLs** to verify isolation

## 🚀 Automated Testing

You can integrate these tests into your CI/CD pipeline:

```bash
# In your CI/CD script
python3 tests/run_cross_contamination_tests.py
if [ $? -eq 0 ]; then
    echo "✅ Cross-contamination tests passed"
else
    echo "❌ Cross-contamination detected - deployment blocked"
    exit 1
fi
```

This ensures that the critical cross-contamination issue we fixed will never happen again! 