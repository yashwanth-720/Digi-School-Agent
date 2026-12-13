# 🚀 Quick Setup Guide

## Prerequisites
- Python 3.11+
- pip (Python package manager)
- VS Code with Live Server extension (for frontend)
- Google AI Studio API Key

---

## Step-by-Step Setup

### 1. Backend Setup (5 minutes)

#### A. Navigate to Backend Directory
```bash
cd backend
```

#### B. Install Dependencies
```bash
pip install -r requirements.txt
```

**Expected Output**: All packages installed successfully

#### C. Configure Environment
```bash
# Copy template
cp .env.template .env

# Edit .env file and update:
# - GOOGLE_API_KEY=your_actual_api_key
# - ALLOWED_ORIGINS=http://localhost:5500,http://127.0.0.1:5500
```

**Get API Key**: Visit https://aistudio.google.com/

#### D. Start Backend Server
```bash
python main.py
```

**Expected Output**:
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8080
```

**Verify**: Open http://localhost:8080/health in browser
Should see: `{"status": "healthy", "timestamp": ...}`

---

### 2. Frontend Setup (2 minutes)

#### A. Update API Configuration
Open `frontend/services/apiService.js` or use `enhancedApiService.js`

```javascript
const API_CONFIG = {
    baseURL: "http://localhost:8080",  // Match your backend URL
    // ...
};
```

#### B. Start Frontend
1. Open VS Code
2. Right-click on `frontend/index.html`
3. Select "Open with Live Server"

**Expected**: Browser opens at http://127.0.0.1:5500/frontend/index.html

---

## 🧪 Testing the Setup

### 1. Health Check
```bash
curl http://localhost:8080/health
```

**Expected Response**:
```json
{
  "status": "healthy",
  "timestamp": 1234567890.123
}
```

### 2. Create Test Content
```bash
curl -X POST http://localhost:8080/schools/ \
  -H "Content-Type: application/json" \
  -d '{
    "teacher_id": "T001",
    "class_name": "10A",
    "subject": "Math",
    "content_type": "homework",
    "title": "Test Assignment",
    "description": "This is a test"
  }'
```

### 3. Get All Content
```bash
curl http://localhost:8080/schools/
```

### 4. Test Analytics
```bash
curl http://localhost:8080/schools/analytics/dashboard
```

---

## 🎯 Quick Feature Tour

### 1. Bulk Upload
```bash
curl -X POST http://localhost:8080/schools/bulk \
  -H "Content-Type: application/json" \
  -d '{
    "contents": [
      {
        "teacher_id": "T001",
        "class_name": "10A",
        "subject": "Math",
        "content_type": "homework",
        "title": "Assignment 1",
        "priority": "high"
      },
      {
        "teacher_id": "T002",
        "class_name": "10B",
        "subject": "Science",
        "content_type": "notes",
        "title": "Chapter 1 Notes",
        "tags": ["physics", "motion"]
      }
    ]
  }'
```

### 2. Advanced Search
```bash
curl -X POST http://localhost:8080/schools/search \
  -H "Content-Type: application/json" \
  -d '{
    "class_name": "10A",
    "content_type": "homework",
    "priority": "high"
  }'
```

### 3. Export Data
```bash
# JSON format
curl http://localhost:8080/schools/export/json > data.json

# CSV format
curl http://localhost:8080/schools/export/csv > data.csv
```

---

## 🔧 Troubleshooting

### Issue: Port 8080 already in use
**Solution**: Change port in `.env`
```bash
PORT=8081
```
Then update frontend API config to match.

### Issue: CORS errors
**Solution**: Check `ALLOWED_ORIGINS` in `.env`
```bash
ALLOWED_ORIGINS=http://localhost:5500,http://127.0.0.1:5500
```

### Issue: API key not working
**Solution**: 
1. Verify key is correct in `.env`
2. Check if key has proper permissions
3. Try regenerating key at https://aistudio.google.com/

### Issue: Database errors
**Solution**: Delete `digischool.db` and restart server
```bash
rm digischool.db
python main.py
```

### Issue: Module not found
**Solution**: Reinstall dependencies
```bash
pip install -r requirements.txt --force-reinstall
```

---

## 📊 Performance Verification

### 1. Check Response Time
```bash
curl -w "\nTime: %{time_total}s\n" http://localhost:8080/schools/
```

**Expected**: < 0.1s (100ms)

### 2. Check Compression
```bash
curl -H "Accept-Encoding: gzip" -I http://localhost:8080/schools/
```

**Expected**: `Content-Encoding: gzip` in headers

### 3. Check Rate Limiting
```bash
# Send 101 requests quickly
for i in {1..101}; do
  curl http://localhost:8080/schools/ &
done
wait
```

**Expected**: Some requests return 429 (Too Many Requests)

---

## 🎨 Using New Features

### Priority System
```python
# Create high-priority content
{
  "title": "Urgent Assignment",
  "priority": "urgent",  # low, medium, high, urgent
  ...
}
```

### Tags
```python
# Add tags for better organization
{
  "title": "Physics Notes",
  "tags": ["physics", "mechanics", "chapter1"],
  ...
}
```

### Status Management
```python
# Save as draft
{
  "title": "Draft Assignment",
  "status": "draft",  # draft, published, archived
  ...
}
```

### Due Dates
```python
# Set deadline
{
  "title": "Assignment",
  "due_date": "2024-12-31",
  ...
}
```

---

## 📱 Frontend Features

### Using Enhanced API Service
```javascript
import ApiService from './services/enhancedApiService.js';

// Automatic retry and error handling
const data = await ApiService.get('/schools/');

// Batch requests
const results = await ApiService.batch([
  { method: 'GET', endpoint: '/schools/' },
  { method: 'GET', endpoint: '/schools/analytics/dashboard' }
]);

// Health check
const health = await ApiService.healthCheck();
```

---

## 🔐 Security Best Practices

1. **Never commit `.env` file**
   - Add to `.gitignore`
   - Use `.env.template` for sharing

2. **Use strong API keys**
   - Rotate regularly
   - Don't share publicly

3. **Configure CORS properly**
   - Don't use `*` in production
   - Specify exact origins

4. **Enable HTTPS in production**
   - Use SSL certificates
   - Force HTTPS redirect

---

## 📈 Monitoring

### View Logs
```bash
# Backend logs
tail -f backend.log

# Access logs
tail -f access.log
```

### Monitor Performance
```bash
# Check process time in response headers
curl -I http://localhost:8080/schools/
# Look for: X-Process-Time: 0.05
```

---

## 🎓 Next Steps

1. **Explore Analytics Dashboard**
   - Visit `/schools/analytics/dashboard`
   - View insights and metrics

2. **Try Bulk Operations**
   - Upload multiple items at once
   - Measure performance improvement

3. **Test Advanced Search**
   - Use multiple filters
   - Compare with basic search

4. **Set Up Notifications**
   - Configure email/SMS (optional)
   - Test notification system

5. **Export Your Data**
   - Try JSON and CSV formats
   - Use for reporting

---

## 📚 Additional Resources

- **Full Documentation**: See `IMPROVEMENTS.md`
- **API Reference**: Visit `/docs` when server is running
- **Optimization Details**: See `OPTIMIZATION_SUMMARY.md`
- **Configuration**: Check `.env.template`

---

## 🆘 Getting Help

### Common Commands
```bash
# Restart backend
python main.py

# Check Python version
python --version

# List installed packages
pip list

# Update package
pip install --upgrade package_name
```

### Support Channels
- Documentation: Read all .md files
- Logs: Check console output
- Health: Visit /health endpoint

---

## ✅ Setup Checklist

- [ ] Python 3.11+ installed
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] `.env` file configured with API key
- [ ] Backend running on port 8080
- [ ] Health check returns "healthy"
- [ ] Frontend accessible via Live Server
- [ ] Can create and retrieve content
- [ ] Analytics dashboard working

---

**Setup Time**: ~7 minutes
**Difficulty**: Easy
**Status**: Ready to use! 🎉
