from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
import firebase_admin
from firebase_admin import credentials, firestore
import os
from dotenv import load_dotenv
import logging
from pathlib import Path

# Load environment variables
load_dotenv()

# Initialize logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Anonymous Feedback API",
    description="Backend API for anonymous crypto project feedback system",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Firebase
def initialize_firebase() -> bool:
    """Initialize Firebase Admin SDK, trying env first then local JSON fallback.
    Returns True if initialization succeeded, False otherwise.
    """
    # If already initialized, return
    try:
        firebase_admin.get_app()
        return True
    except ValueError:
        pass

    # Try environment variables configuration
    try:
        private_key = os.getenv("FIREBASE_PRIVATE_KEY")
        if private_key:
            cred = credentials.Certificate({
                "type": "service_account",
                "project_id": os.getenv("FIREBASE_PROJECT_ID"),
                "private_key_id": os.getenv("FIREBASE_PRIVATE_KEY_ID"),
                "private_key": private_key.replace('\\n', '\n'),
                "client_email": os.getenv("FIREBASE_CLIENT_EMAIL"),
                "client_id": os.getenv("FIREBASE_CLIENT_ID"),
                "auth_uri": os.getenv("FIREBASE_AUTH_URI"),
                "token_uri": os.getenv("FIREBASE_TOKEN_URI"),
                "auth_provider_x509_cert_url": os.getenv("FIREBASE_AUTH_PROVIDER_X509_CERT_URL"),
                "client_x509_cert_url": os.getenv("FIREBASE_CLIENT_X509_CERT_URL"),
            })
            firebase_admin.initialize_app(cred)
            logger.info("Firebase initialized using environment variables")
            return True
    except Exception as e:
        logger.warning(f"Firebase env initialization failed: {e}")

    # Try local service account JSON file in the same directory
    try:
        sa_path = Path(__file__).with_name("feedback-web-d69bb-firebase-adminsdk-fbsvc-9243a09ef1.json")
        if sa_path.exists():
            cred = credentials.Certificate(str(sa_path))
            firebase_admin.initialize_app(cred)
            logger.info(f"Firebase initialized using service account file: {sa_path.name}")
            return True
        else:
            logger.warning("Service account JSON file not found for Firebase initialization")
    except Exception as e:
        logger.warning(f"Firebase file initialization failed: {e}")

    logger.warning("Firebase not initialized; database operations will fail until configured")
    return False

# Initialize Firebase
FIREBASE_READY = initialize_firebase()

db = firestore.client() if FIREBASE_READY else None

# Pydantic models
class FeedbackRequest(BaseModel):
    project: str = Field(..., min_length=1, max_length=100)
    category: str = Field(..., min_length=1, max_length=50)
    message: str = Field(..., min_length=10, max_length=2000)
    rating: Optional[int] = Field(None, ge=1, le=5)
    suggestions: Optional[str] = Field(None, max_length=1000)

class FeedbackResponse(BaseModel):
    id: str
    project: str
    category: str
    message: str
    rating: Optional[int]
    suggestions: Optional[str]
    timestamp: datetime
    sentiment: str
    keywords: List[str]

class AnalysisResponse(BaseModel):
    total_feedback: int
    average_rating: Optional[float]
    category_distribution: dict
    project_distribution: dict
    sentiment_distribution: dict
    top_keywords: List[str]
    recommendations: List[str]

# Helper functions
def analyze_sentiment(text: str) -> str:
    """Simple sentiment analysis based on keywords"""
    positive_words = ['good', 'great', 'excellent', 'amazing', 'love', 'perfect', 'awesome', 'fantastic']
    negative_words = ['bad', 'terrible', 'awful', 'hate', 'horrible', 'disappointing', 'frustrating', 'broken']
    
    text_lower = text.lower()
    positive_count = sum(1 for word in positive_words if word in text_lower)
    negative_count = sum(1 for word in negative_words if word in text_lower)
    
    if positive_count > negative_count:
        return "positive"
    elif negative_count > positive_count:
        return "negative"
    else:
        return "neutral"

def extract_keywords(text: str) -> List[str]:
    """Extract important keywords from feedback"""
    important_words = ['bug', 'feature', 'improvement', 'slow', 'fast', 'confusing', 'clear', 'helpful', 'useless']
    text_lower = text.lower()
    return [word for word in important_words if word in text_lower]

def generate_recommendations(feedback_data: List[dict]) -> List[str]:
    """Generate actionable recommendations based on feedback analysis"""
    recommendations = []
    
    if not feedback_data:
        return ["No feedback data available for analysis"]
    
    # Analyze categories
    categories = {}
    sentiments = {}
    projects = {}
    
    for feedback in feedback_data:
        category = feedback.get('category', 'general')
        sentiment = feedback.get('sentiment', 'neutral')
        project = feedback.get('project', 'unknown')
        
        categories[category] = categories.get(category, 0) + 1
        sentiments[sentiment] = sentiments.get(sentiment, 0) + 1
        projects[project] = projects.get(project, 0) + 1
    
    # Generate recommendations based on analysis
    if categories.get('bug', 0) > 5:
        recommendations.append("High priority: Address bug reports - multiple users reporting issues")
    
    if sentiments.get('negative', 0) > len(feedback_data) * 0.3:
        recommendations.append("Urgent: Address negative feedback - user satisfaction declining")
    
    top_project = max(projects.items(), key=lambda x: x[1])[0] if projects else None
    if top_project:
        recommendations.append(f"Focus area: {top_project} has the most feedback - prioritize improvements")
    
    if categories.get('feature', 0) > 3:
        recommendations.append("Consider implementing requested features - high user demand")
    
    return recommendations

# API endpoints
@app.post("/api/feedback", response_model=dict)
async def submit_feedback(feedback: FeedbackRequest):
    """Submit anonymous feedback"""
    if db is None:
        logger.error("Database not configured")
        raise HTTPException(status_code=503, detail="Database not configured")
    try:
        # Generate unique ID
        feedback_id = f"{datetime.now().isoformat()}_{hash(feedback.message) % 10000}"
        
        # Analyze sentiment and extract keywords
        sentiment = analyze_sentiment(feedback.message)
        keywords = extract_keywords(feedback.message)
        
        # Create feedback document
        feedback_doc = {
            "id": feedback_id,
            "project": feedback.project,
            "category": feedback.category,
            "message": feedback.message,
            "rating": feedback.rating,
            "suggestions": feedback.suggestions,
            "timestamp": datetime.now(),
            "sentiment": sentiment,
            "keywords": keywords
        }
        
        # Store in Firestore
        db.collection("feedback").document(feedback_id).set(feedback_doc)
        
        logger.info(f"Feedback submitted: {feedback_id}")
        return {"success": True, "id": feedback_id}
        
    except Exception as e:
        logger.error(f"Error submitting feedback: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to submit feedback")

@app.get("/api/feedback", response_model=List[FeedbackResponse])
async def get_feedback(limit: int = 50, skip: int = 0):
    """Get feedback with pagination"""
    if db is None:
        logger.error("Database not configured")
        raise HTTPException(status_code=503, detail="Database not configured")
    try:
        feedback_ref = db.collection("feedback").order_by("timestamp", direction=firestore.Query.DESCENDING)
        
        if skip > 0:
            feedback_ref = feedback_ref.offset(skip)
        
        feedback_docs = feedback_ref.limit(limit).stream()
        
        feedback_list = []
        for doc in feedback_docs:
            data = doc.to_dict()
            feedback_list.append(FeedbackResponse(**data))
        
        return feedback_list
        
    except Exception as e:
        logger.error(f"Error retrieving feedback: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve feedback")

@app.get("/api/analysis", response_model=AnalysisResponse)
async def get_analysis():
    """Get comprehensive feedback analysis"""
    if db is None:
        logger.error("Database not configured")
        raise HTTPException(status_code=503, detail="Database not configured")
    try:
        # Get all feedback
        feedback_docs = db.collection("feedback").stream()
        feedback_data = [doc.to_dict() for doc in feedback_docs]
        
        if not feedback_data:
            return AnalysisResponse(
                total_feedback=0,
                average_rating=None,
                category_distribution={},
                project_distribution={},
                sentiment_distribution={},
                top_keywords=[],
                recommendations=["No feedback data available for analysis"]
            )
        
        # Calculate statistics
        total_feedback = len(feedback_data)
        
        # Calculate average rating
        ratings = [f.get('rating') for f in feedback_data if f.get('rating')]
        average_rating = sum(ratings) / len(ratings) if ratings else None
        
        # Category distribution
        category_distribution = {}
        for feedback in feedback_data:
            category = feedback.get('category', 'general')
            category_distribution[category] = category_distribution.get(category, 0) + 1
        
        # Project distribution
        project_distribution = {}
        for feedback in feedback_data:
            project = feedback.get('project', 'unknown')
            project_distribution[project] = project_distribution.get(project, 0) + 1
        
        # Sentiment distribution
        sentiment_distribution = {}
        for feedback in feedback_data:
            sentiment = feedback.get('sentiment', 'neutral')
            sentiment_distribution[sentiment] = sentiment_distribution.get(sentiment, 0) + 1
        
        # Top keywords
        all_keywords = []
        for feedback in feedback_data:
            keywords = feedback.get('keywords', [])
            all_keywords.extend(keywords)
        
        top_keywords = list(set(all_keywords))[:10]
        
        # Generate recommendations
        recommendations = generate_recommendations(feedback_data)
        
        return AnalysisResponse(
            total_feedback=total_feedback,
            average_rating=average_rating,
            category_distribution=category_distribution,
            project_distribution=project_distribution,
            sentiment_distribution=sentiment_distribution,
            top_keywords=top_keywords,
            recommendations=recommendations
        )
        
    except Exception as e:
        logger.error(f"Error generating analysis: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to generate analysis")

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now()}

# Root endpoint
@app.get("/")
async def root():
    return {"message": "Anonymous Feedback API is running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
