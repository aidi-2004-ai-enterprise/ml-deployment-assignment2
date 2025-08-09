"""
Test script to verify Google Cloud Storage connection and model loading.
Configured for: penguin-ml-deployment project
"""

import os
import json
from dotenv import load_dotenv
from google.cloud import storage

# Load environment variables
load_dotenv()

def test_gcs_connection():
    """Test Google Cloud Storage connection and model access."""
    
    print("🧪 Testing Google Cloud Storage Connection")
    print("=" * 50)
    
    # Expected configuration
    expected_bucket = "penguin-ml-deployment-models"
    expected_key_path = r"C:\Users\manju\OneDrive\Desktop\ml-deployment-assignment2\sa-key.json"
    
    # Check environment variables
    bucket_name = os.getenv("GCS_BUCKET_NAME")
    model_blob = os.getenv("GCS_MODEL_BLOB_NAME", "model.json")
    encoder_blob = os.getenv("GCS_ENCODER_BLOB_NAME", "encoder_meta.json")
    sa_key_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    
    print(f"📁 Bucket Name: {bucket_name}")
    print(f"🤖 Model File: {model_blob}")
    print(f"📊 Encoder File: {encoder_blob}")
    print(f"🔑 Service Account Key: {sa_key_path}")
    print()
    
    # Check if environment variables are set correctly
    if bucket_name != expected_bucket:
        print(f"❌ Expected bucket: {expected_bucket}")
        print(f"❌ Got bucket: {bucket_name}")
        return False
    
    if not sa_key_path or not os.path.exists(sa_key_path):
        print("❌ GOOGLE_APPLICATION_CREDENTIALS not set or file doesn't exist!")
        print(f"Expected path: {expected_key_path}")
        return False
    
    try:
        # Initialize GCS client
        print("🔌 Connecting to Google Cloud Storage...")
        client = storage.Client()
        bucket = client.bucket(bucket_name)
        
        # Test bucket access
        print("🪣 Testing bucket access...")
        try:
            bucket.reload()
            print(f"✅ Bucket '{bucket_name}' accessible!")
        except Exception as e:
            print(f"❌ Bucket access failed: {e}")
            return False
        
        # Test model file
        print(f"📄 Testing model file access ({model_blob})...")
        try:
            model_blob_obj = bucket.blob(model_blob)
            if model_blob_obj.exists():
                size = model_blob_obj.size
                print(f"✅ Model file found! Size: {size} bytes")
            else:
                print(f"❌ Model file '{model_blob}' not found!")
                return False
        except Exception as e:
            print(f"❌ Model file access failed: {e}")
            return False
        
        # Test encoder file
        print(f"📄 Testing encoder file access ({encoder_blob})...")
        try:
            encoder_blob_obj = bucket.blob(encoder_blob)
            if encoder_blob_obj.exists():
                size = encoder_blob_obj.size
                print(f"✅ Encoder file found! Size: {size} bytes")
                
                # Try to read encoder metadata
                metadata_str = encoder_blob_obj.download_as_text()
                metadata = json.loads(metadata_str)
                print(f"📊 Encoder metadata preview:")
                print(f"   - Feature columns: {len(metadata.get('feature_columns', []))}")
                print(f"   - Species classes: {metadata.get('le_classes', [])}")
                
            else:
                print(f"❌ Encoder file '{encoder_blob}' not found!")
                return False
        except Exception as e:
            print(f"❌ Encoder file access failed: {e}")
            return False
        
        print()
        print("🎉 All GCS tests passed! Your setup is ready!")
        return True
        
    except Exception as e:
        print(f"❌ GCS connection failed: {e}")
        return False

def test_model_loading():
    """Test actual model loading like the app does."""
    
    print("\n🤖 Testing Model Loading")
    print("=" * 30)
    
    try:
        # Import your model loader
        from app.main import ModelLoader
        
        print("📚 Loading model and metadata...")
        loader = ModelLoader()
        
        # Load model
        model = loader.load_model_from_gcs()
        print("✅ Model loaded successfully!")
        
        # Load metadata  
        metadata = loader.load_metadata_from_gcs()
        print("✅ Metadata loaded successfully!")
        
        print(f"📊 Model info:")
        print(f"   - Model type: {type(model).__name__}")
        print(f"   - Feature columns: {len(metadata.get('feature_columns', []))}")
        print(f"   - Species classes: {metadata.get('le_classes', [])}")
        
        return True
        
    except Exception as e:
        print(f"❌ Model loading failed: {e}")
        return False

if __name__ == "__main__":
    print("🐧 Penguin API - GCS Connection Test")
    print("=" * 40)
    
    # Test 1: GCS Connection
    gcs_success = test_gcs_connection()
    
    # Test 2: Model Loading (only if GCS works)
    if gcs_success:
        model_success = test_model_loading()
        
        if model_success:
            print("\n🎉 ALL TESTS PASSED! Your app is ready to run!")
        else:
            print("\n⚠️  GCS works but model loading failed. Check your app code.")
    else:
        print("\n❌ GCS connection failed. Fix the issues above first.")
    
    print("\n🚀 Next steps:")
    print("1. If tests pass: Run your FastAPI app")
    print("2. If tests fail: Check your .env file and service account permissions")
    print("3. Test the Docker container with the same configuration")