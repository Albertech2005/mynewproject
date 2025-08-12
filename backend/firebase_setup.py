"""
Firebase Setup Script
This script helps set up the Firebase Firestore database structure
"""

import firebase_admin
from firebase_admin import credentials, firestore
import os
from dotenv import load_dotenv

load_dotenv()

def setup_firebase():
    """Initialize Firebase and create initial database structure"""
    try:
        # Initialize Firebase
        cred = credentials.Certificate({
            "type": "service_account",
            "project_id": os.getenv("FIREBASE_PROJECT_ID"),
            "private_key_id": os.getenv("FIREBASE_PRIVATE_KEY_ID"),
            "private_key": os.getenv("FIREBASE_PRIVATE_KEY").replace('\\n', '\n'),
            "client_email": os.getenv("FIREBASE_CLIENT_EMAIL"),
            "client_id": os.getenv("FIREBASE_CLIENT_ID"),
            "auth_uri": os.getenv("FIREBASE_AUTH_URI"),
            "token_uri": os.getenv("FIREBASE_TOKEN_URI"),
            "auth_provider_x509_cert_url": os.getenv("FIREBASE_AUTH_PROVIDER_X509_CERT_URL"),
            "client_x509_cert_url": os.getenv("FIREBASE_CLIENT_X509_CERT_URL")
        })
        
        if not firebase_admin._apps:
            firebase_admin.initialize_app(cred)
        
        db = firestore.client()
        
        # Create initial collection structure
        print("Setting up Firebase Firestore...")
        
        # Create a test document to establish collection structure
        test_doc = {
            "id": "test_setup",
            "project": "Test Project",
            "category": "general",
            "message": "This is a test setup document",
            "rating": 5,
            "suggestions": "None",
            "timestamp": firestore.SERVER_TIMESTAMP,
            "sentiment": "positive",
            "keywords": ["test"]
        }
        
        # Add test document (will be deleted later)
        db.collection("feedback").document("setup_test").set(test_doc)
        print("✅ Firebase setup completed successfully!")
        
        # List all collections
        collections = db.collections()
        print("📊 Available collections:")
        for collection in collections:
            print(f"  - {collection.id}")
            
        return True
        
    except Exception as e:
        print(f"❌ Error setting up Firebase: {str(e)}")
        return False

if __name__ == "__main__":
    setup_firebase()
