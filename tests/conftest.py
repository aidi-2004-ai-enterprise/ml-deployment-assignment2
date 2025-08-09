"""
tests/conftest.py

Pytest fixtures for testing the penguin API.
"""

import pytest
import json
import tempfile
import os
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient


@pytest.fixture
def mock_model():
    """Mock XGBoost model for testing."""
    model = Mock()
    model.predict.return_value = [0]  # Predict Adelie (index 0)
    model.predict_proba.return_value = [[0.8, 0.15, 0.05]]  # High confidence for Adelie
    return model


@pytest.fixture
def mock_metadata():
    """Mock metadata for testing."""
    return {
        "le_classes": ["Adelie", "Chinstrap", "Gentoo"],
        "feature_columns": [
            "bill_length_mm",
            "bill_depth_mm", 
            "flipper_length_mm",
            "body_mass_g",
            "year",
            "sex_female",
            "sex_male",
            "island_Biscoe",
            "island_Dream",
            "island_Torgersen"
        ]
    }


@pytest.fixture
def valid_penguin_data():
    """Valid penguin input data for testing."""
    return {
        "bill_length_mm": 39.1,
        "bill_depth_mm": 18.7,
        "flipper_length_mm": 181.0,
        "body_mass_g": 3750.0,
        "year": 2007,
        "sex": "male",
        "island": "Torgersen"
    }


@pytest.fixture
def client():
    """Test client with mocked dependencies."""
    # Mock environment variables
    with patch.dict(os.environ, {
        'GCS_BUCKET_NAME': 'test-bucket',
        'GCS_MODEL_BLOB_NAME': 'test-model.json',
        'GCS_ENCODER_BLOB_NAME': 'test-encoder.json'
    }):
        
        # Mock the GCS client and model loading
        with patch('app.main.storage.Client'), \
             patch('app.main.load_model_and_metadata'):
            
            from app.main import app
            return TestClient(app)


@pytest.fixture
def client_with_loaded_model(mock_model, mock_metadata):
    """Test client with properly loaded model and metadata."""
    with patch.dict(os.environ, {
        'GCS_BUCKET_NAME': 'test-bucket',
        'GCS_MODEL_BLOB_NAME': 'test-model.json', 
        'GCS_ENCODER_BLOB_NAME': 'test-encoder.json'
    }):
        
        with patch('app.main.storage.Client'), \
             patch('app.main.load_model_and_metadata'):
            
            from app.main import app
            
            # Set global variables
            app.state.model = mock_model
            app.state.metadata = mock_metadata
            
            # Patch the global variables directly
            with patch('app.main.model', mock_model), \
                 patch('app.main.metadata', mock_metadata):
                
                return TestClient(app)


@pytest.fixture  
def temp_model_file():
    """Create a temporary model file for testing."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        # Write dummy XGBoost model data
        model_data = {
            "learner": {
                "feature_names": ["bill_length_mm", "bill_depth_mm"],
                "objective": {"name": "multi:softprob"}
            }
        }
        json.dump(model_data, f)
        temp_file = f.name
    
    yield temp_file
    
    # Cleanup
    if os.path.exists(temp_file):
        os.unlink(temp_file)


@pytest.fixture
def temp_metadata_file():
    """Create a temporary metadata file for testing."""
    metadata = {
        "le_classes": ["Adelie", "Chinstrap", "Gentoo"],
        "feature_columns": [
            "bill_length_mm", "bill_depth_mm", "flipper_length_mm",
            "body_mass_g", "year", "sex_female", "sex_male", 
            "island_Biscoe", "island_Dream", "island_Torgersen"
        ]
    }
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(metadata, f)
        temp_file = f.name
    
    yield temp_file
    
    # Cleanup  
    if os.path.exists(temp_file):
        os.unlink(temp_file)