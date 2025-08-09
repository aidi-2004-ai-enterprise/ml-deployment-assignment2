"""
tests/test_api.py

Test cases for API endpoints.
"""

import pytest
from fastapi import status


class TestAPIEndpoints:
    """Test API endpoint functionality."""
    
    def test_root_endpoint(self, client):
        """Test root endpoint returns correct information."""
        response = client.get("/")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "message" in data
        assert "version" in data
        assert data["message"] == "Penguin Species Predictor API"
        assert data["version"] == "1.0.0"
    
    def test_health_endpoint_without_model(self, client):
        """Test health endpoint when model is not loaded."""
        response = client.get("/health")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "model_loaded" in data
        assert "status" in data
        assert data["model_loaded"] is False
    
    def test_health_endpoint_with_model(self, client_with_loaded_model):
        """Test health endpoint when model is loaded."""
        response = client_with_loaded_model.get("/health")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["model_loaded"] is True
        assert data["status"] == "healthy"
    
    def test_predict_endpoint_valid_input(self, client_with_loaded_model, valid_penguin_data):
        """Test prediction endpoint with valid penguin data."""
        response = client_with_loaded_model.post("/predict", json=valid_penguin_data)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        # Check response structure
        assert "species" in data
        assert "probability" in data
        
        # Check data types and ranges
        assert isinstance(data["species"], str)
        assert isinstance(data["probability"], float)
        assert 0.0 <= data["probability"] <= 1.0
        
        # Check that species is one of the expected classes
        assert data["species"] in ["Adelie", "Chinstrap", "Gentoo"]
    
    def test_predict_endpoint_without_model(self, client, valid_penguin_data):
        """Test prediction endpoint when model is not loaded."""
        response = client.post("/predict", json=valid_penguin_data)
        
        assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
        data = response.json()
        assert "detail" in data
        assert "model not loaded" in data["detail"].lower()
    
    def test_predict_endpoint_missing_fields(self, client_with_loaded_model):
        """Test prediction endpoint with missing required fields."""
        incomplete_data = {
            "bill_length_mm": 39.1,
            "bill_depth_mm": 18.7
            # Missing other required fields
        }
        
        response = client_with_loaded_model.post("/predict", json=incomplete_data)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert "detail" in data
        
        # Check that validation errors are reported
        errors = data["detail"]
        assert isinstance(errors, list)
        assert len(errors) > 0
    
    def test_predict_endpoint_invalid_data_types(self, client_with_loaded_model):
        """Test prediction endpoint with invalid data types."""
        invalid_data = {
            "bill_length_mm": "not_a_number",  # Should be float
            "bill_depth_mm": 18.7,
            "flipper_length_mm": 181.0,
            "body_mass_g": 3750.0,
            "year": 2007,
            "sex": "male",
            "island": "Torgersen"
        }
        
        response = client_with_loaded_model.post("/predict", json=invalid_data)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert "detail" in data
    
    def test_predict_endpoint_invalid_enum_values(self, client_with_loaded_model):
        """Test prediction endpoint with invalid enum values."""
        invalid_data = {
            "bill_length_mm": 39.1,
            "bill_depth_mm": 18.7,
            "flipper_length_mm": 181.0,
            "body_mass_g": 3750.0,
            "year": 2007,
            "sex": "unknown_sex",  # Invalid sex value
            "island": "Torgersen"
        }
        
        response = client_with_loaded_model.post("/predict", json=invalid_data)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert "detail" in data
    
    def test_predict_endpoint_out_of_range_values(self, client_with_loaded_model):
        """Test prediction endpoint with out-of-range values."""
        # Test negative values (should fail validation)
        invalid_data = {
            "bill_length_mm": -10.0,  # Negative value
            "bill_depth_mm": 18.7,
            "flipper_length_mm": 181.0,
            "body_mass_g": 3750.0,
            "year": 2007,
            "sex": "male",
            "island": "Torgersen"
        }
        
        response = client_with_loaded_model.post("/predict", json=invalid_data)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert "detail" in data
    
    def test_predict_endpoint_boundary_year_values(self, client_with_loaded_model):
        """Test prediction endpoint with boundary year values."""
        # Test invalid year (outside 2007-2010 range)
        invalid_data = {
            "bill_length_mm": 39.1,
            "bill_depth_mm": 18.7,
            "flipper_length_mm": 181.0,
            "body_mass_g": 3750.0,
            "year": 2020,  # Outside valid range
            "sex": "male",
            "island": "Torgersen"
        }
        
        response = client_with_loaded_model.post("/predict", json=invalid_data)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        
        # Test valid boundary years
        for year in [2007, 2010]:  # Valid boundary values
            valid_data = {
                "bill_length_mm": 39.1,
                "bill_depth_mm": 18.7,
                "flipper_length_mm": 181.0,
                "body_mass_g": 3750.0,
                "year": year,
                "sex": "male",
                "island": "Torgersen"
            }
            
            response = client_with_loaded_model.post("/predict", json=valid_data)
            assert response.status_code == status.HTTP_200_OK


class TestErrorHandling:
    """Test error handling and edge cases."""
    
    def test_invalid_json_request(self, client_with_loaded_model):
        """Test handling of invalid JSON in request."""
        response = client_with_loaded_model.post(
            "/predict",
            data="invalid json",
            headers={"content-type": "application/json"}
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_empty_request_body(self, client_with_loaded_model):
        """Test handling of empty request body."""
        response = client_with_loaded_model.post("/predict", json={})
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert "detail" in data
    
    def test_nonexistent_endpoint(self, client):
        """Test handling of requests to nonexistent endpoints."""
        response = client.get("/nonexistent")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND