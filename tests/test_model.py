"""
tests/test_model.py

Test cases for model loading and prediction functionality.
"""

import pytest
import pandas as pd
import numpy as np
from unittest.mock import Mock, patch, mock_open
import tempfile
import os
import json


class TestModelLoading:
    """Test model loading functionality."""
    
    @patch('app.main.storage.Client')
    def test_model_loader_initialization(self, mock_storage_client):
        """Test ModelLoader initialization."""
        with patch.dict(os.environ, {'GCS_BUCKET_NAME': 'test-bucket'}):
            from app.main import ModelLoader
            
            loader = ModelLoader()
            assert loader.bucket_name == 'test-bucket'
            assert loader.model_blob_name == 'model.json'
            assert loader.encoder_blob_name == 'encoder_meta.json'
    
    def test_model_loader_missing_bucket_name(self):
        """Test ModelLoader fails when bucket name is missing."""
        with patch.dict(os.environ, {}, clear=True):
            from app.main import ModelLoader
            
            with pytest.raises(ValueError, match="GCS_BUCKET_NAME"):
                ModelLoader()
    
    @patch('app.main.storage.Client')
    @patch('app.main.xgb.XGBClassifier')
    @patch('tempfile.NamedTemporaryFile')
    def test_load_model_from_gcs_success(self, mock_temp_file, mock_xgb, mock_storage_client):
        """Test successful model loading from GCS."""
        with patch.dict(os.environ, {'GCS_BUCKET_NAME': 'test-bucket'}):
            # Setup mocks
            mock_temp_file.return_value.__enter__.return_value.name = '/tmp/test.json'
            mock_blob = Mock()
            mock_bucket = Mock()
            mock_bucket.blob.return_value = mock_blob
            mock_storage_client.return_value.bucket.return_value = mock_bucket
            
            mock_model = Mock()
            mock_xgb.return_value = mock_model
            
            from app.main import ModelLoader
            loader = ModelLoader()
            
            with patch('os.unlink'):
                result = loader.load_model_from_gcs()
            
            # Verify calls
            mock_blob.download_to_filename.assert_called_once()
            mock_model.load_model.assert_called_once()
            assert result == mock_model
    
    @patch('app.main.storage.Client')
    def test_load_metadata_from_gcs_success(self, mock_storage_client):
        """Test successful metadata loading from GCS."""
        with patch.dict(os.environ, {'GCS_BUCKET_NAME': 'test-bucket'}):
            # Setup mocks
            test_metadata = {
                "le_classes": ["Adelie", "Chinstrap", "Gentoo"],
                "feature_columns": ["bill_length_mm", "bill_depth_mm"]
            }
            
            mock_blob = Mock()
            mock_blob.download_as_text.return_value = json.dumps(test_metadata)
            mock_bucket = Mock()
            mock_bucket.blob.return_value = mock_blob
            mock_storage_client.return_value.bucket.return_value = mock_bucket
            
            from app.main import ModelLoader
            loader = ModelLoader()
            
            result = loader.load_metadata_from_gcs()
            
            assert result == test_metadata
            mock_blob.download_as_text.assert_called_once()


class TestModelPrediction:
    """Test model prediction functionality."""
    
    def test_prediction_with_known_data(self, mock_model, mock_metadata):
        """Test model prediction with known penguin data."""
        # Setup test data
        input_data = {
            "bill_length_mm": 39.1,
            "bill_depth_mm": 18.7,
            "flipper_length_mm": 181.0,
            "body_mass_g": 3750.0,
            "year": 2007,
            "sex": "male",
            "island": "Torgersen"
        }
        
        # Create DataFrame like the API does
        df = pd.DataFrame([input_data])
        df_encoded = pd.get_dummies(df, columns=["sex", "island"])
        feature_columns = mock_metadata["feature_columns"]
        df_aligned = df_encoded.reindex(columns=feature_columns, fill_value=0)
        
        # Test prediction
        prediction_idx = mock_model.predict(df_aligned)[0]
        prediction_proba = mock_model.predict_proba(df_aligned)[0]
        
        assert prediction_idx == 0  # Should predict Adelie
        assert len(prediction_proba) == 3  # Three species probabilities
        assert prediction_proba[0] == 0.8  # High confidence for Adelie
    
    def test_feature_alignment(self, mock_metadata):
        """Test that input features are properly aligned with training features."""
        # Test data with different column order
        input_data = {
            "island": "Torgersen",
            "sex": "male", 
            "bill_length_mm": 39.1,
            "year": 2007,
            "body_mass_g": 3750.0,
            "flipper_length_mm": 181.0,
            "bill_depth_mm": 18.7
        }
        
        df = pd.DataFrame([input_data])
        df_encoded = pd.get_dummies(df, columns=["sex", "island"])
        
        # Align with expected features
        feature_columns = mock_metadata["feature_columns"]
        df_aligned = df_encoded.reindex(columns=feature_columns, fill_value=0)
        
        # Check that all expected columns are present
        assert list(df_aligned.columns) == feature_columns
        assert df_aligned.shape[1] == len(feature_columns)
        
        # Check that categorical encoding worked correctly
        assert df_aligned["sex_male"].iloc[0] == 1
        assert df_aligned["sex_female"].iloc[0] == 0
        assert df_aligned["island_Torgersen"].iloc[0] == 1
        assert df_aligned["island_Biscoe"].iloc[0] == 0
        assert df_aligned["island_Dream"].iloc[0] == 0
    
    def test_prediction_edge_cases(self, mock_model, mock_metadata):
        """Test model predictions with edge case values."""
        edge_cases = [
            # Minimum realistic values
            {
                "bill_length_mm": 30.0,
                "bill_depth_mm": 13.0,
                "flipper_length_mm": 170.0,
                "body_mass_g": 2500.0,
                "year": 2007,
                "sex": "female",
                "island": "Dream"
            },
            # Maximum realistic values  
            {
                "bill_length_mm": 60.0,
                "bill_depth_mm": 22.0,
                "flipper_length_mm": 235.0,
                "body_mass_g": 6500.0,
                "year": 2010,
                "sex": "male",
                "island": "Biscoe"
            }
        ]
        
        for test_case in edge_cases:
            df = pd.DataFrame([test_case])
            df_encoded = pd.get_dummies(df, columns=["sex", "island"])
            feature_columns = mock_metadata["feature_columns"]
            df_aligned = df_encoded.reindex(columns=feature_columns, fill_value=0)
            
            # Should not raise exceptions
            prediction = mock_model.predict(df_aligned)
            probabilities = mock_model.predict_proba(df_aligned)
            
            assert len(prediction) == 1
            assert probabilities.shape == (1, 3)
    
    def test_categorical_encoding_all_combinations(self, mock_metadata):
        """Test categorical encoding for all valid combinations."""
        sexes = ["male", "female"]
        islands = ["Torgersen", "Biscoe", "Dream"]
        
        for sex in sexes:
            for island in islands:
                test_data = {
                    "bill_length_mm": 40.0,
                    "bill_depth_mm": 18.0,
                    "flipper_length_mm": 190.0,
                    "body_mass_g": 4000.0,
                    "year": 2008,
                    "sex": sex,
                    "island": island
                }
                
                df = pd.DataFrame([test_data])
                df_encoded = pd.get_dummies(df, columns=["sex", "island"])
                feature_columns = mock_metadata["feature_columns"]
                df_aligned = df_encoded.reindex(columns=feature_columns, fill_value=0)
                
                # Check that exactly one sex and one island are encoded as 1
                sex_columns = [col for col in feature_columns if col.startswith("sex_")]
                island_columns = [col for col in feature_columns if col.startswith("island_")]
                
                assert df_aligned[sex_columns].sum().sum() == 1
                assert df_aligned[island_columns].sum().sum() == 1
    
    def test_species_class_mapping(self, mock_metadata):
        """Test that species class indices map correctly to names."""
        le_classes = mock_metadata["le_classes"]
        
        # Test all possible prediction indices
        for i, expected_species in enumerate(le_classes):
            assert expected_species in ["Adelie", "Chinstrap", "Gentoo"]
        
        # Ensure we have exactly 3 classes
        assert len(le_classes) == 3
        assert len(set(le_classes)) == 3  # All unique


class TestDataValidation:
    """Test data validation and preprocessing."""
    
    def test_missing_categorical_features(self, mock_metadata):
        """Test handling when categorical features are missing after encoding."""
        # Data that might not generate all expected categorical columns
        test_data = {
            "bill_length_mm": 40.0,
            "bill_depth_mm": 18.0,
            "flipper_length_mm": 190.0,
            "body_mass_g": 4000.0,
            "year": 2008,
            "sex": "male",  # Only male, no female
            "island": "Torgersen"  # Only Torgersen
        }
        
        df = pd.DataFrame([test_data])
        df_encoded = pd.get_dummies(df, columns=["sex", "island"])
        
        # Before alignment, some columns might be missing
        feature_columns = mock_metadata["feature_columns"]
        missing_cols = set(feature_columns) - set(df_encoded.columns)
        
        # After alignment, all columns should be present with appropriate fill values
        df_aligned = df_encoded.reindex(columns=feature_columns, fill_value=0)
        
        assert df_aligned.shape[1] == len(feature_columns)
        
        # Missing categorical columns should be filled with 0
        for col in missing_cols:
            if col.startswith(("sex_", "island_")):
                assert df_aligned[col].iloc[0] == 0