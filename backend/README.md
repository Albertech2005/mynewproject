# Anonymous Feedback Backend

This is the backend API for the anonymous crypto project feedback system, built with FastAPI and Firebase Firestore.

Target runtime: Python 3.12 (3.12.10 recommended).

## Features

- ✅ Anonymous feedback submission
- ✅ Real-time feedback storage with Firebase Firestore
- ✅ Comprehensive feedback analysis
- ✅ Improved sentiment analysis (NLTK VADER with fallback) and keyword extraction
- ✅ Actionable recommendations generation
- ✅ Rate limiting and security (configurable)
- ✅ RESTful API endpoints

## Setup Instructions

### 1. Environment Setup

1. **Install dependencies (Python 3.12):**
```bash
cd backend
python -m venv .venv
. .venv/Scripts/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -c "import nltk; nltk.download('vader_lexicon')"  # optional preload
```

2. **Configure environment variables:**
```bash
copy .env.example .env
# Edit .env with Firebase credentials
# Optional: tune rate limit and CORS
# RATE_LIMIT_FEEDBACK=10/minute
# ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

### 2. Firebase Setup

1. **Create a Firebase project:**
   - Go to [Firebase Console](https://console.firebase.google.com/)
   - Create a new project
   - Enable Firestore Database

2. **Generate service account key:**
   - Go to Project Settings → Service Accounts
   - Click "Generate new private key"
   - Download the JSON file

3. **Configure environment variables:**
   - Copy the values from your service account JSON to `.env`

4. **Run Firebase setup:**
```bash
python firebase_setup.py
```

### 3. Run the Application

```bash
# Development mode
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Production mode
uvicorn main:app --host 0.0.0.0 --port 8000

# Health check
curl http://localhost:8000/api/health
```

## API Endpoints

### Submit Feedback
```http
POST /api/feedback
Content-Type: application/json

{
  "project": "Bitcoin",
  "category": "bug",
  "message": "Found a critical bug in the wallet...",
  "rating": 2,
  "suggestions": "Fix the wallet connection issue"
}
```

### Get Feedback
```http
GET /api/feedback?limit=10&skip=0
```

### Get Analysis
```http
GET /api/analysis
```

### Health Check
```http
GET /api/health
```

## Database Schema

### Feedback Collection
```json
{
  "id": "unique_id",
  "project": "project_name",
  "category": "bug|feature|improvement|general|security",
  "message": "feedback_message",
  "rating": 1-5,
  "suggestions": "additional_suggestions",
  "timestamp": "2024-01-01T00:00:00Z",
  "sentiment": "positive|negative|neutral",
  "keywords": ["keyword1", "keyword2"]
}
```

## Frontend Integration

The API is designed to work with the existing frontend files:
- `newproject.html/feedback-form.html` - Submit feedback
- `SENT.html/sent.html` - View feedback and analysis

## Security Features

- ✅ Rate limiting (default 10 requests/minute for feedback submission, configurable via RATE_LIMIT_FEEDBACK)
- ✅ CORS configuration
- ✅ Input validation
- ✅ No personal data collection (anonymous)
- ✅ Firebase security rules

## Development

### Adding New Features

1. **New endpoints:** Add to `main.py`
2. **Database updates:** Modify Firebase schema in `firebase_setup.py`
3. **Analysis improvements:** Update helper functions in `main.py`

### Testing

```bash
# Test endpoints
curl -X GET http://localhost:8000/api/health
curl -X POST http://localhost:8000/api/feedback -H "Content-Type: application/json" -d '{"project":"Test","category":"general","message":"This feature is amazing but slow to load"}'
curl -X GET http://localhost:8000/api/analysis
```

## Troubleshooting

### Common Issues

1. **Firebase authentication error:**
   - Check service account credentials
   - Ensure `.env` file is properly configured

2. **CORS issues:**
   - Update CORS origins in `main.py`
   - Ensure frontend URLs are allowed

3. **Rate limiting:**
   - Adjust limits in endpoint decorators
   - Check IP address handling

## Production Deployment

1. **Environment variables:**
   - Set all required environment variables
   - Use production Firebase project

2. **Security:**
   - Update CORS origins to specific domains
   - Implement proper authentication if needed
   - Set up monitoring and logging

3. **Scaling:**
   - Use Firebase scaling features
   - Consider Cloud Functions for processing
   - Set up proper error handling

## Support

For issues or questions:
1. Check the logs for error messages
2. Verify Firebase credentials
3. Ensure all environment variables are set
4. Check network connectivity
