import os
from google.cloud import storage
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def upload_to_gcs():
    """Upload model and metadata files to Google Cloud Storage."""
    
    # Get configuration from environment
    bucket_name = os.getenv("GCS_BUCKET_NAME")
    model_blob_name = os.getenv("GCS_MODEL_BLOB_NAME", "model.json")
    encoder_blob_name = os.getenv("GCS_ENCODER_BLOB_NAME", "encoder_meta.json")
    
    if not bucket_name:
        raise ValueError("GCS_BUCKET_NAME environment variable not set")
    
    # Local file paths
    model_file = "data/model.json"
    encoder_file = "data/encoder_meta.json"
    
    # Check if files exist
    if not os.path.exists(model_file):
        raise FileNotFoundError(f"Model file not found: {model_file}")
    
    if not os.path.exists(encoder_file):
        raise FileNotFoundError(f"Encoder file not found: {encoder_file}")
    
    # Initialize GCS client
    client = storage.Client()
    bucket = client.bucket(bucket_name)
    
    print(f"Uploading to bucket: {bucket_name}")
    
    # Upload model file
    print(f"Uploading {model_file} to {model_blob_name}...")
    model_blob = bucket.blob(model_blob_name)
    model_blob.upload_from_filename(model_file)
    print("✅ Model uploaded successfully!")
    
    # Upload encoder metadata file
    print(f"Uploading {encoder_file} to {encoder_blob_name}...")
    encoder_blob = bucket.blob(encoder_blob_name)
    encoder_blob.upload_from_filename(encoder_file)
    print("✅ Encoder metadata uploaded successfully!")
    
    print("\n🎉 All files uploaded to Google Cloud Storage!")
    print(f"Bucket: {bucket_name}")
    print(f"Model: {model_blob_name}")
    print(f"Metadata: {encoder_blob_name}")


if __name__ == "__main__":
    try:
        upload_to_gcs()
    except Exception as e:
        print(f"❌ Upload failed: {e}")
        exit(1)