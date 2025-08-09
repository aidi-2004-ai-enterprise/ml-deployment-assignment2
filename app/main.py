"""
app/main.py

FastAPI application for penguin species prediction with Google Cloud Storage integration.
"""

import json
import logging
import os
import time
from typing import Dict, Optional, List
import tempfile

import xgboost as xgb
from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse
from google.cloud import storage
from dotenv import load_dotenv

from .models import (
    PenguinFeatures, 
    PredictionResponse, 
    HealthResponse, 
    ErrorResponse
)

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("penguin-api")

# FastAPI app
app = FastAPI(
    title="Penguin Species Predictor",
    description="ML API for predicting penguin species using XGBoost",
    version="1.0.0"
)

# Global variables for model and metadata
model: Optional[xgb.XGBClassifier] = None
metadata: Optional[Dict] = None


class ModelLoader:
    """Handles loading model and metadata from Google Cloud Storage."""
    
    def __init__(self):
        self.bucket_name = os.getenv("GCS_BUCKET_NAME")
        self.model_blob_name = os.getenv("GCS_MODEL_BLOB_NAME", "model.json")
        self.encoder_blob_name = os.getenv("GCS_ENCODER_BLOB_NAME", "encoder_meta.json")
        
        if not self.bucket_name:
            raise ValueError("GCS_BUCKET_NAME environment variable not set")
            
        # Initialize GCS client
        try:
            self.client = storage.Client()
            self.bucket = self.client.bucket(self.bucket_name)
            logger.info(f"Connected to GCS bucket: {self.bucket_name}")
        except Exception as e:
            logger.error(f"Failed to connect to GCS: {e}")
            raise
    
    def load_model_from_gcs(self) -> xgb.XGBClassifier:
        """Load XGBoost model from Google Cloud Storage."""
        try:
            blob = self.bucket.blob(self.model_blob_name)
            
            # Download to temporary file - Windows safe version
            import time
            tmp_file = tempfile.NamedTemporaryFile(suffix='.json', delete=False)
            tmp_file_path = tmp_file.name
            tmp_file.close()  # Close file handle before downloading
            
            blob.download_to_filename(tmp_file_path)
            
            # Load model
            model = xgb.XGBClassifier()
            model.load_model(tmp_file_path)
            
            # Clean up temp file with retry for Windows
            try:
                os.unlink(tmp_file_path)
            except OSError:
                # Windows file locking - try again after a brief delay
                time.sleep(0.1)
                try:
                    os.unlink(tmp_file_path)
                except OSError:
                    # If still fails, log warning but continue
                    logger.warning(f"Could not delete temp file: {tmp_file_path}")
                
            logger.info(f"Model loaded from GCS: {self.model_blob_name}")
            return model
            
        except Exception as e:
            logger.error(f"Failed to load model from GCS: {e}")
            raise
    
    def load_metadata_from_gcs(self) -> Dict:
        """Load encoder metadata from Google Cloud Storage."""
        try:
            blob = self.bucket.blob(self.encoder_blob_name)
            
            # Download as string and parse JSON
            metadata_str = blob.download_as_text()
            metadata = json.loads(metadata_str)
            
            logger.info(f"Metadata loaded from GCS: {self.encoder_blob_name}")
            return metadata
            
        except Exception as e:
            logger.error(f"Failed to load metadata from GCS: {e}")
            raise


def one_hot_encode_features(input_data: Dict, feature_columns: List[str]) -> List[float]:
    """
    One-hot encode features manually without pandas.
    """
    feature_vector = []
    
    for feature in feature_columns:
        if feature == "bill_length_mm":
            feature_vector.append(float(input_data["bill_length_mm"]))
        elif feature == "bill_depth_mm":
            feature_vector.append(float(input_data["bill_depth_mm"]))
        elif feature == "flipper_length_mm":
            feature_vector.append(float(input_data["flipper_length_mm"]))
        elif feature == "body_mass_g":
            feature_vector.append(float(input_data["body_mass_g"]))
        elif feature == "year":
            feature_vector.append(float(input_data["year"]))
        elif feature == "sex_Female":  # ← Change from sex_female to sex_Female
            feature_vector.append(1.0 if input_data["sex"] == "female" else 0.0)
        elif feature == "sex_Male":   # ← Change from sex_male to sex_Male
            feature_vector.append(1.0 if input_data["sex"] == "male" else 0.0)
        elif feature == "island_Biscoe":
            feature_vector.append(1.0 if input_data["island"] == "Biscoe" else 0.0)
        elif feature == "island_Dream":
            feature_vector.append(1.0 if input_data["island"] == "Dream" else 0.0)
        elif feature == "island_Torgersen":
            feature_vector.append(1.0 if input_data["island"] == "Torgersen" else 0.0)
        else:
            # Unknown feature, default to 0
            feature_vector.append(0.0)
    
    return feature_vector


def load_model_and_metadata() -> None:
    """Load model and metadata at startup."""
    global model, metadata  # ← This is CRITICAL!
    
    try:
        loader = ModelLoader()
        
        # Load model and assign to global variable
        model = loader.load_model_from_gcs()
        
        # Load metadata and assign to global variable
        metadata = loader.load_metadata_from_gcs()
        
        logger.info("Model and metadata loaded successfully")
        logger.info(f"Feature columns: {metadata.get('feature_columns', [])}")
        logger.info(f"Species classes: {metadata.get('le_classes', [])}")
        
    except Exception as e:
        logger.error(f"Failed to load model/metadata: {e}")
        # Set globals to None on failure
        model = None
        metadata = None
        

@app.on_event("startup")
async def startup_event():
    """Load model and metadata at application startup."""
    load_model_and_metadata()


@app.get("/", response_model=Dict[str, str])
def root() -> Dict[str, str]:
    """Root endpoint with basic information."""
    return {
        "message": "Penguin Species Predictor API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Health check endpoint."""
    # DEBUG: Log what we see
    logger.info(f"🔍 Health check - model type: {type(model)}")
    logger.info(f"🔍 Health check - model is None: {model is None}")
    logger.info(f"🔍 Health check - metadata type: {type(metadata)}")
    logger.info(f"🔍 Health check - metadata is None: {metadata is None}")
    
    model_ready = (model is not None) and (metadata is not None)
    status_msg = "healthy" if model_ready else "model not loaded"
    
    return HealthResponse(
        model_loaded=model_ready,
        status=status_msg
    )


@app.post("/predict", response_model=PredictionResponse)
def predict(features: PenguinFeatures) -> PredictionResponse:
    """Predict penguin species from input features."""
    
    # Check if model is loaded
    if model is None or metadata is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model not loaded. Please check /health endpoint."
        )
    
    try:
        # Convert input to dictionary
        input_data = {
            "bill_length_mm": features.bill_length_mm,
            "bill_depth_mm": features.bill_depth_mm,
            "flipper_length_mm": features.flipper_length_mm,
            "body_mass_g": features.body_mass_g,
            "year": features.year,
            "sex": features.sex.value,
            "island": features.island.value
        }
        
        # One-hot encode features manually
        feature_columns = metadata["feature_columns"]
        feature_vector = one_hot_encode_features(input_data, feature_columns)
        
        # Convert to 2D array for XGBoost (single prediction)
        X = [feature_vector]
        
        # Make prediction
        prediction_idx = int(model.predict(X)[0])
        prediction_proba = model.predict_proba(X)[0]
        
        # Get species name and confidence
        species = metadata["le_classes"][prediction_idx]
        confidence = float(prediction_proba[prediction_idx])
        
        logger.info(f"Prediction: {species} (confidence: {confidence:.3f})")
        
        return PredictionResponse(
            species=species,
            probability=confidence
        )
        
    except KeyError as e:
        logger.error(f"Missing metadata key: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Model metadata error: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Prediction failed. Please check input data."
        )


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    """Custom exception handler for HTTP exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            detail=exc.detail,
            error_type="HTTPException"
        ).dict()
    )


@app.exception_handler(ValueError)
async def value_error_handler(request, exc: ValueError):
    """Custom exception handler for ValueError."""
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=ErrorResponse(
            detail=str(exc),
            error_type="ValueError"
        ).dict()
    )
# Add this debug endpoint to your app/main.py

@app.get("/debug")
def debug_model_status():
    """Debug endpoint to check model status."""
    global model, metadata
    
    return {
        "model_is_none": model is None,
        "metadata_is_none": metadata is None,
        "model_type": str(type(model)) if model is not None else "None",
        "metadata_keys": list(metadata.keys()) if metadata is not None else "None",
        "model_ready": (model is not None) and (metadata is not None)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)